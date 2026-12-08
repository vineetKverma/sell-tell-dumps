"""Automated end-to-end audio streaming smoke test for Sell 'n Tell voice notes.

Streams real 16kHz PCM audio files (synthesized via Windows SAPI or loaded from
scripts/audio_cache) to the Sell 'n Tell WebSocket endpoint, emulates human speech
pauses to trigger Server VAD, and validates the entire 10-gate audio/ADK pipeline:
  1. WebSocket handshake & live_ready signal
  2. Upstream PCM audio delivery (16kHz 16-bit mono chunks)
  3. Real-time Gemini Live input transcription (inputTranscription)
  4. Tool call generation (stage_visit_notes)
  5. Backend tool execution & staging validation
  6. Conversational summary readback via 24kHz native audio (inlineData)
  7. Turn completion and user confirmation
  8. Commit tool invocation (commit_visit_notes)
  9. In-process dictation workflow commit gate
 10. Post-commit closing statement delivery

Usage:
  # Against deployed environment (default):
  uv run python scripts/ws_audio_smoke_test.py
  uv run python scripts/ws_audio_smoke_test.py --scenario correction

  # Against local server:
  uv run python scripts/ws_audio_smoke_test.py --local
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import contextlib
import functools
import json
import logging
import os
from pathlib import Path
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import wave

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

print = functools.partial(print, flush=True)

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import websockets

from _deployed import (
    check_server_health,
    create_ssl_context,
    fetch_server_vad_silence_ms,
    get_sso_identity_token,
    handle_websocket_handshake_error,
    load_env_file,
    normalize_endpoints,
    setup_dns_override,
    validate_token_security,
)

# Load environment configuration from .env file if present
load_env_file()

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("audio_smoke_test")

SAMPLE_RATE = 16000
BYTES_PER_SAMPLE = 2
CHUNK_DURATION_S = 0.02
CHUNK_SIZE_BYTES = int(SAMPLE_RATE * BYTES_PER_SAMPLE * CHUNK_DURATION_S)

AUDIO_CACHE_DIR = Path(__file__).parent / "audio_cache"

DEFAULT_CAMPAIGN_TYPE = "standard_sales"

SCENARIOS: dict[str, list[dict]] = {
    "clean_save": [
        {
            "name": "dictation",
            "text": (
                "I met with the customer on site today. We discussed pricing and "
                "they said it was too expensive for their budget right now. End of notes."
            ),
            "cache_file": "dictation_pricing.wav",
        },
        {
            "name": "confirmation",
            "text": "Save it.",
            "cache_file": "confirm_save.wav",
        },
    ],
    "correction": [
        {
            "name": "dictation",
            "text": (
                "I met with the customer on site today. We discussed pricing and "
                "they said it was too expensive for their budget right now. End of notes."
            ),
            "cache_file": "dictation_pricing.wav",
        },
        {
            "name": "correction",
            "text": "Actually change that to a meeting.",
            "cache_file": "correct_meeting.wav",
        },
        {
            "name": "confirmation",
            "text": "Save it.",
            "cache_file": "confirm_save.wav",
        },
    ],
}

PLANNED_TOPICS: dict[str, str] = {
    "clean_save": "Pricing discussion",
    "correction": "Pricing discussion",
}


def synthesize_or_load_wav(text: str, cache_filename: str) -> Path:
    """Ensure a 16kHz 16-bit mono WAV file exists for the given text."""
    AUDIO_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    wav_path = AUDIO_CACHE_DIR / cache_filename
    if wav_path.exists():
        return wav_path

    if sys.platform == "win32":
        resolved_path = wav_path.resolve()
        escaped_text = text.replace("'", "''")
        ps_code = f"""
        Add-Type -AssemblyName System.Speech
        $synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
        $format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
        $synth.SetOutputToWaveFile('{resolved_path}', $format)
        $synth.Speak('{escaped_text}')
        $synth.Dispose()
        """
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_code],
            capture_output=True,
            text=True,
        )
        if res.returncode != 0 or not wav_path.exists():
            raise RuntimeError(f"PowerShell speech synthesis failed: {res.stderr}")
        return wav_path

    raise FileNotFoundError(
        f"Audio fixture {cache_filename} not found in {AUDIO_CACHE_DIR} and synthesis only available on Windows."
    )


def read_pcm_from_wav(wav_path: Path) -> bytes:
    """Extract raw 16-bit 16kHz mono PCM frames from a WAV file."""
    with wave.open(str(wav_path), "rb") as w:
        nchannels = w.getnchannels()
        sampwidth = w.getsampwidth()
        framerate = w.getframerate()
        nframes = w.getnframes()
        if nchannels != 1 or sampwidth != 2 or framerate != 16000:
            raise ValueError(
                f"WAV file {wav_path} is {nchannels}ch, {sampwidth*8}bit, {framerate}Hz. "
                "Expected 1ch, 16bit, 16000Hz mono PCM."
            )
        return w.readframes(nframes)


def mint_session(
    http_base: str,
    user_id: str,
    planned_topics_str: str,
    token: str | None = None,
    ssl_context: ssl.SSLContext | None = None,
) -> str:
    """Create and mint a new session ID via POST /api/sessions."""
    validate_token_security(http_base, token)
    topics = [t.strip() for t in planned_topics_str.split(",") if t.strip()]
    post_data = json.dumps({
        "user_id": user_id,
        "planned_topics": topics,
        "campaign_type": DEFAULT_CAMPAIGN_TYPE,
    }).encode("utf-8")

    req_headers = {"Content-Type": "application/json"}
    if token:
        req_headers["Authorization"] = f"Bearer {token}"

    session_url = f"{http_base}/api/sessions"
    req = urllib.request.Request(
        session_url,
        data=post_data,
        headers=req_headers,
    )
    try:
        with urllib.request.urlopen(req, context=ssl_context, timeout=60.0) as resp:
            info = json.loads(resp.read().decode("utf-8"))
            if info.get("status") != "ok":
                raise RuntimeError(f"Failed to create session: {info}")
            return info["session_id"]
    except urllib.error.HTTPError as err:
        print(f"\n[ERROR] HTTP {err.code} when minting session on {session_url}: {err.reason}", file=sys.stderr)
        if err.code == 502:
            print("-> 502 Bad Gateway: Cloud Armor likely denied your IP. Connect to corporate VPN or verify IP allow-list.", file=sys.stderr)
        elif err.code == 403:
            print("-> 403 Forbidden: Caller is not authorized or token is missing/expired. Provide Google ID token.", file=sys.stderr)
        elif err.code == 404:
            print("-> 404 Not Found: Path not allowed by URL map, or host is unknown.", file=sys.stderr)
        body = err.read().decode("utf-8", errors="replace")
        if body:
            print(f"-> Response Body: {body}", file=sys.stderr)
        raise
    except Exception as exc:
        print(f"\n[ERROR] Connection failed to {session_url}: {exc}", file=sys.stderr)
        raise


class AudioStreamTester:
    def __init__(
        self,
        scenario_name: str,
        http_base: str,
        ws_base: str,
        token: str | None = None,
        ssl_context: ssl.SSLContext | None = None,
        raw_mode: bool = False,
        save_audio_path: Path | None = None,
    ):
        self.scenario_name = scenario_name
        self.http_base = http_base
        self.ws_base = ws_base
        self.token = token
        self.ssl_context = ssl_context
        self.raw_mode = raw_mode
        self.save_audio_path = save_audio_path
        self.downstream_pcm_frames: list[bytes] = []

        # Assertion tracking
        self.connected_ok = False
        self.live_ready_received = False
        self.upstream_chunks_sent = 0
        self.upstream_bytes_sent = 0
        self.downstream_audio_chunks = 0
        self.downstream_audio_bytes = 0
        self.input_transcriptions: list[str] = []
        self.output_transcriptions: list[str] = []
        self.tool_calls: list[dict] = []
        self.tool_responses: list[dict] = []
        self.commit_succeeded = False
        self.pending_function_calls = 0

        # Post-commit verification
        self.post_commit_audio_chunks = 0
        self.post_commit_audio_bytes = 0
        self.post_commit_output_transcriptions: list[str] = []

    async def run(self) -> bool:
        turns = SCENARIOS[self.scenario_name]
        planned = PLANNED_TOPICS.get(self.scenario_name, "")
        user_id = "audio_smoke_tester"

        print("\n========================================================")
        print(f"  AUDIO SMOKE TEST: {self.scenario_name}")
        print(f"  Planned Topics: {planned}")
        print("========================================================")

        # Query vad_silence_ms from /api/config (+0.4s safety margin)
        vad_silence_ms = fetch_server_vad_silence_ms(
            self.http_base, token=self.token, ssl_context=self.ssl_context, default_ms=2000
        )
        vad_silence_duration_s = (vad_silence_ms / 1000.0) + 0.4

        # 1. Mint session
        print("1. Minting session with backend...")
        session_id = mint_session(
            self.http_base,
            user_id,
            planned,
            token=self.token,
            ssl_context=self.ssl_context,
        )
        print(f"   -> Minted session_id: {session_id}")

        query = urllib.parse.urlencode({
            "planned_topics": planned,
            "campaign_type": DEFAULT_CAMPAIGN_TYPE,
        })
        ws_url = f"{self.ws_base}/{user_id}/{session_id}?{query}"
        print(f"2. Connecting WebSocket: {ws_url}")

        connect_kwargs = {
            "max_size": None,
        }
        if self.token:
            connect_kwargs["additional_headers"] = {"Authorization": f"Bearer {self.token}"}
        if self.ssl_context and ws_url.startswith("wss://"):
            connect_kwargs["ssl"] = self.ssl_context

        try:
            async with websockets.connect(ws_url, **connect_kwargs) as ws:
                self.connected_ok = True
                print("   -> WebSocket connected. Awaiting 'live_ready' from Gemini Live...")

                # Reader background task
                reader_queue: asyncio.Queue = asyncio.Queue()
                reader_task = asyncio.create_task(self._ws_reader(ws, reader_queue))

                try:
                    # 2. Await live_ready
                    await self._wait_for_live_ready(reader_queue, timeout=60.0)
                    print("   -> [PASS] 'live_ready' signal confirmed! Gemini Live is streaming.")

                    # 3. Execute scripted audio turns
                    for turn_idx, turn_info in enumerate(turns, start=1):
                        turn_name = turn_info["name"]
                        turn_text = turn_info["text"]
                        cache_file = turn_info["cache_file"]

                        print(f"\n--- Turn {turn_idx}: [REP SPEAKS] ({turn_name.upper()}) ---")
                        print(f"    Text: {turn_text!r}")

                        wav_path = synthesize_or_load_wav(turn_text, cache_file)
                        pcm_data = read_pcm_from_wav(wav_path)
                        duration_s = len(pcm_data) / (SAMPLE_RATE * BYTES_PER_SAMPLE)
                        print(f"    Audio: {wav_path.name} ({duration_s:.2f}s, {len(pcm_data)} bytes)")

                        # Stream speech chunks
                        print("    Streaming 16kHz PCM chunks (20ms / 640B each)...")
                        start_stream = time.time()
                        await self._stream_pcm(ws, pcm_data)
                        stream_duration = time.time() - start_stream
                        print(f"    -> Finished voice audio in {stream_duration:.2f}s.")

                        # Stream silence frames to trigger Server VAD
                        print(f"    Streaming {vad_silence_duration_s:.2f}s silence frames for Server VAD trigger...")
                        await self._stream_silence(ws, vad_silence_duration_s)
                        print("    -> Silence sent. Waiting for model response...")

                        # Drain and process response events until model turn completes
                        is_last = turn_idx == len(turns)
                        quiet_period = 12.0 if is_last else 4.0
                        await self._drain_model_turn(reader_queue, quiet_period=quiet_period)

                    print("\n========================================================")
                    print("  TEST SUMMARY & VERIFICATION")
                    print("========================================================")
                    passed = self._verify_assertions()

                    if self.save_audio_path and self.downstream_pcm_frames:
                        self._save_downstream_audio(self.save_audio_path)

                    return passed

                finally:
                    reader_task.cancel()
                    with contextlib.suppress(asyncio.CancelledError):
                        await reader_task
        except Exception as err:
            handle_websocket_handshake_error(err)
            raise

    async def _ws_reader(self, ws: websockets.WebSocketClientProtocol, queue: asyncio.Queue) -> None:
        """Continuously read messages from WebSocket and push to queue."""
        close_sentinel = {"type": "_connection_closed", "code": 1000, "reason": "normal"}
        try:
            async for raw in ws:
                await queue.put(raw)
        except websockets.ConnectionClosed as e:
            rcvd = getattr(e, "rcvd", None)
            code = getattr(rcvd, "code", None) or getattr(e, "code", None)
            reason = getattr(rcvd, "reason", None) or getattr(e, "reason", None)
            close_sentinel = {"type": "_connection_closed", "code": code, "reason": reason}
        except Exception as e:
            logger.debug("Reader error: %s", e)
            close_sentinel = {"type": "_connection_error", "error": str(e)}
        finally:
            await queue.put(json.dumps(close_sentinel))

    async def _wait_for_live_ready(self, queue: asyncio.Queue, timeout: float = 60.0) -> None:
        """Wait until {"type": "live_ready"} arrives from the server."""
        deadline = asyncio.get_running_loop().time() + timeout
        while True:
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                raise TimeoutError("Timed out waiting for 'live_ready' message from server.")
            raw = await asyncio.wait_for(queue.get(), timeout=remaining)
            evt = json.loads(raw)
            evt_type = evt.get("type")
            if evt_type in ("_connection_closed", "_connection_error"):
                raise ConnectionError(f"WebSocket closed before live_ready: {evt}")
            if evt_type == "live_ready":
                self.live_ready_received = True
                return
            if evt_type == "server_config":
                print(f"   -> Server policy: reconnect={evt.get('reconnect_same_session')}, auto_close={evt.get('auto_close_delay_s')}s")

    async def _stream_pcm(self, ws: websockets.WebSocketClientProtocol, pcm_bytes: bytes) -> None:
        """Send PCM in 20ms chunks paced at real-time."""
        offset = 0
        while offset < len(pcm_bytes):
            chunk = pcm_bytes[offset : offset + CHUNK_SIZE_BYTES]
            if len(chunk) < CHUNK_SIZE_BYTES:
                chunk = chunk + b"\x00" * (CHUNK_SIZE_BYTES - len(chunk))
            await ws.send(chunk)
            self.upstream_chunks_sent += 1
            self.upstream_bytes_sent += len(chunk)
            offset += CHUNK_SIZE_BYTES
            await asyncio.sleep(CHUNK_DURATION_S)

    async def _stream_silence(self, ws: websockets.WebSocketClientProtocol, duration_s: float) -> None:
        """Send zero-byte PCM frames at real-time pace to emulate pause for VAD."""
        num_chunks = int(duration_s / CHUNK_DURATION_S)
        silence_chunk = b"\x00" * CHUNK_SIZE_BYTES
        for _ in range(num_chunks):
            await ws.send(silence_chunk)
            self.upstream_chunks_sent += 1
            self.upstream_bytes_sent += len(silence_chunk)
            await asyncio.sleep(CHUNK_DURATION_S)

    async def _drain_model_turn(self, queue: asyncio.Queue, quiet_period: float) -> None:
        """Drain ADK events until the model has finished speaking and executing tools."""
        loop = asyncio.get_running_loop()
        deadline = loop.time() + 60.0
        saw_turn_complete = False

        while True:
            remaining = deadline - loop.time()
            if remaining <= 0:
                print("    (turn timeout cap reached)")
                return

            # Wait until any pending function call has received its response before honoring quiet_period
            wait_for = (
                min(quiet_period, remaining)
                if (saw_turn_complete and self.pending_function_calls == 0)
                else remaining
            )

            try:
                raw = await asyncio.wait_for(queue.get(), timeout=wait_for)
            except asyncio.TimeoutError:
                if saw_turn_complete and self.pending_function_calls == 0:
                    return
                print("    (no response from model)")
                return

            evt = json.loads(raw)
            evt_type = evt.get("type")
            if evt_type in ("_connection_closed", "_connection_error"):
                if saw_turn_complete and self.pending_function_calls == 0 and evt.get("code") == 1000:
                    return
                raise ConnectionError(f"WebSocket closed unexpectedly during turn: {evt}")

            if self.raw_mode:
                print("RAW:", json.dumps(evt))

            self._process_adk_event(evt)

            if evt.get("turnComplete"):
                saw_turn_complete = True

    def _process_adk_event(self, evt: dict) -> None:
        """Extract transcription, tools, and audio frames from ADK event."""
        # Input transcription (what Gemini heard from our audio)
        it = evt.get("inputTranscription", {})
        if it.get("text"):
            txt = it["text"].strip()
            if it.get("finished"):
                self.input_transcriptions.append(txt)
                print(f"    [IN_TX] (rep voice transcribed): {txt!r}")

        # Parts: tools & native audio
        content = evt.get("content") or {}
        parts = content.get("parts") or []
        for part in parts:
            if part.get("functionCall"):
                fc = part["functionCall"]
                name = fc.get("name")
                args = fc.get("args")
                self.tool_calls.append({"name": name, "args": args})
                self.pending_function_calls += 1
                print(f"    [TOOL_CALL] {name} -> args: {args}")

            if part.get("functionResponse"):
                fr = part["functionResponse"]
                name = fr.get("name")
                resp = fr.get("response") or {}
                self.tool_responses.append({"name": name, "response": resp})
                if self.pending_function_calls > 0:
                    self.pending_function_calls -= 1
                print(f"    [TOOL_RESP] {name} -> status: {resp.get('status')}")
                if name == "commit_visit_notes" and resp.get("status") in ("committed", "success"):
                    self.commit_succeeded = True

            if part.get("inlineData"):
                data_b64 = part["inlineData"].get("data", "")
                if data_b64:
                    rem = len(data_b64) % 4
                    if rem:
                        data_b64 += "=" * (4 - rem)
                    try:
                        raw_audio = base64.b64decode(data_b64)
                        self.downstream_pcm_frames.append(raw_audio)
                        self.downstream_audio_chunks += 1
                        self.downstream_audio_bytes += len(raw_audio)
                        if self.commit_succeeded:
                            self.post_commit_audio_chunks += 1
                            self.post_commit_audio_bytes += len(raw_audio)
                    except Exception as e:
                        logger.debug("Failed to decode audio: %s", e)

        # Output transcription (what Gemini is speaking aloud)
        ot = evt.get("outputTranscription", {})
        if ot.get("text"):
            txt = ot["text"].strip()
            if ot.get("finished"):
                self.output_transcriptions.append(txt)
                if self.commit_succeeded:
                    self.post_commit_output_transcriptions.append(txt)
                print(f"    [OUT_TX] (agent spoke): {txt!r}")

        if evt.get("turnComplete"):
            print("    [TURN_COMPLETE]")

    def _verify_assertions(self) -> bool:
        """Check all required test invariants and print checklist."""
        staging_calls = [c for c in self.tool_calls if c["name"] == "stage_visit_notes"]
        has_staging_call = len(staging_calls) > 0
        has_staging_resp = any(
            r["name"] == "stage_visit_notes" and r.get("response", {}).get("status") == "staged"
            for r in self.tool_responses
        )
        has_commit_call = any(c["name"] == "commit_visit_notes" for c in self.tool_calls)

        assertions = [
            ("WebSocket connected to /ws endpoint", self.connected_ok),
            ("Received 'live_ready' signal from server", self.live_ready_received),
            (f"Streamed upstream audio chunks ({self.upstream_chunks_sent} chunks, {self.upstream_bytes_sent}B)", self.upstream_chunks_sent > 50),
            ("Gemini transcribed spoken input (inputTranscription)", len(self.input_transcriptions) > 0),
            ("Gemini invoked stage_visit_notes tool", has_staging_call),
            ("Backend validated & returned stage_visit_notes with status: staged", has_staging_resp),
            (f"Received native 24kHz audio chunks ({self.downstream_audio_chunks} chunks, {self.downstream_audio_bytes}B)", self.downstream_audio_chunks > 0),
            ("Gemini invoked commit_visit_notes tool", has_commit_call),
            ("Commit passed all workflow gates (status: committed)", self.commit_succeeded),
            ("Closing spoken audio was delivered post-commit", len(self.post_commit_output_transcriptions) > 0 or self.post_commit_audio_chunks > 0),
        ]

        if self.scenario_name == "correction":
            staging_responses = [r for r in self.tool_responses if r["name"] == "stage_visit_notes"]
            last_staging_resp = staging_responses[-1] if staging_responses else None
            last_staging_status_ok = (
                last_staging_resp is not None
                and last_staging_resp.get("response", {}).get("status") == "staged"
            )
            stage_indices = [i for i, r in enumerate(self.tool_responses) if r["name"] == "stage_visit_notes"]
            commit_resp_indices = [i for i, r in enumerate(self.tool_responses) if r["name"] == "commit_visit_notes"]
            ordering_ok = (
                bool(stage_indices and commit_resp_indices)
                and stage_indices[-1] < commit_resp_indices[0]
            )
            correction_ok = (
                len(staging_calls) >= 2
                and staging_calls[-1].get("args", {}).get("event_type") == "Meeting"
                and last_staging_status_ok
                and ordering_ok
            )
            assertions.append(
                ("Correction turn re-staged event_type as 'Meeting' with status: staged before commit", correction_ok)
            )

        all_passed = True
        for desc, passed in assertions:
            mark = "[PASS]" if passed else "[FAIL]"
            print(f"  {mark:8s} - {desc}")
            if not passed:
                all_passed = False

        print("--------------------------------------------------------")
        if all_passed:
            print("  RESULT: ALL AUDIO PIPELINE GATES PASSED! (Exit 0)")
        else:
            print("  RESULT: ONE OR MORE VERIFICATIONS FAILED! (Exit 1)")
        print("========================================================\n")
        return all_passed

    def _save_downstream_audio(self, path: Path) -> None:
        """Save received Gemini Live 24kHz audio frames to a WAV file."""
        path.parent.mkdir(parents=True, exist_ok=True)
        all_bytes = b"".join(self.downstream_pcm_frames)
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(24000)
            w.writeframes(all_bytes)
        print(f"Saved {len(all_bytes)} bytes of Gemini 24kHz spoken response to: {path.resolve()}")


async def async_main(args: argparse.Namespace) -> None:
    workspace_dir = Path(__file__).parent.parent

    if args.local:
        target_url = "http://localhost:8000"
        static_ip = None
    elif args.url:
        target_url = args.url
        static_ip = args.resolve_ip or os.getenv("DEPLOYED_STATIC_IP")
    else:
        target_url = os.getenv("DEPLOYED_BASE_URL", "https://dev-sellntell.agents.hdsupply.com")
        static_ip = args.resolve_ip or os.getenv("DEPLOYED_STATIC_IP")

    http_base, ws_base = normalize_endpoints(target_url)
    hostname = urllib.parse.urlparse(http_base).hostname or ""
    is_localhost = hostname in ("localhost", "127.0.0.1", "0.0.0.0")

    if static_ip and hostname and not is_localhost:
        setup_dns_override(hostname, static_ip)

    auth_token = None
    if not is_localhost:
        auth_token = os.getenv("DEPLOYED_AUTH_TOKEN")
        if not auth_token:
            auth_token = get_sso_identity_token()
        validate_token_security(http_base, auth_token)

    ssl_context = (
        create_ssl_context(cafile=args.cafile)
        if (http_base.startswith("https://") or ws_base.startswith("wss://"))
        else None
    )

    print(f"Target HTTP Base: {http_base}")
    print(f"Target WS Base:   {ws_base}")
    if auth_token:
        print("Auth Token:       [Bound successfully via SSO]")
    else:
        print("Auth Token:       [None (Local mode)]")

    # Check health for local runs
    if is_localhost and not check_server_health(http_base, token=auth_token, ssl_context=ssl_context):
        if args.auto_start:
            print("Server is not running. Launching uvicorn background process...")
            subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
                cwd=str(workspace_dir),
            )
            for _ in range(20):
                await asyncio.sleep(0.5)
                if check_server_health(http_base, timeout=1.0):
                    print("Server is up and healthy!")
                    break
            else:
                print("Failed to auto-start server.")
                sys.exit(1)
        else:
            print("\n[ERROR]: Sell-n-Tell server is not running on http://localhost:8000")
            print("Please start the server first: uv run uvicorn app.main:app --port 8000\n")
            sys.exit(1)

    save_path = Path(args.save_audio) if args.save_audio else None
    tester = AudioStreamTester(
        scenario_name=args.scenario,
        http_base=http_base,
        ws_base=ws_base,
        token=auth_token,
        ssl_context=ssl_context,
        raw_mode=args.raw,
        save_audio_path=save_path,
    )
    passed = await tester.run()
    sys.exit(0 if passed else 1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Automated WebSocket Audio Loop Smoke Test")
    parser.add_argument("url", nargs="?", default=None, help="Base HTTP or WS URL (e.g. https://dev-sellntell.agents.hdsupply.com)")
    parser.add_argument("--scenario", default="clean_save", choices=list(SCENARIOS.keys()), help="Scenario to execute")
    parser.add_argument("--local", action="store_true", help="Force local test (http://localhost:8000)")
    parser.add_argument("--resolve-ip", default=None, help="Static IP to resolve hostname to (defaults to DEPLOYED_STATIC_IP from .env)")
    parser.add_argument("--cafile", default=None, help="Path to custom CA bundle file for TLS verification")
    parser.add_argument("--raw", action="store_true", help="Print full raw ADK event JSON")
    parser.add_argument("--save-audio", default=None, help="Save received model audio to WAV file (e.g. out.wav)")
    parser.add_argument("--auto-start", action="store_true", help="Automatically launch uvicorn if server is not running locally")
    args = parser.parse_args()
    try:
        asyncio.run(async_main(args))
    except KeyboardInterrupt:
        print("\nTest aborted by user.")
        sys.exit(1)


if __name__ == "__main__":
    main()
