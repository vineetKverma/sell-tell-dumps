"""Manual dev smoke-test client for the voice-notes WebSocket, text-mode.

Drives a scripted conversation through /ws/{user}/{session} using TEXT turns
(bypassing the mic/audio pipeline entirely). The native-audio model still
replies with audio, but `output_audio_transcription` is enabled server side,
so we can read back what it *said* as text.

Per the contract-simplification pass: the guided flow is retired (no more
`agent_mode` argument -- there is only one flow now).

`campaign_type` IS sent on the connection query string (business decision:
keep it flowing end-to-end for forward-compatibility) but is NOT processed
by the backend -- see main.py's websocket_endpoint docstring. It has no
effect on this test's scenarios or assertions; it's included only so the
smoke test continues to exercise the full, real connection contract the
frontend uses.

Supports testing local development as well as deployed environments (Cloud Run
behind Global Load Balancer & Cloud Armor).

Usage:
    # 1. Run against deployed environment (loads .env & acquires SSO token automatically):
    uv run python scripts/ws_smoke_test.py
    uv run python scripts/ws_smoke_test.py --scenario clean_save

    # 2. Run against local server (http://localhost:8000):
    uv run python scripts/ws_smoke_test.py --local
    uv run python scripts/ws_smoke_test.py --local --scenario missing_topic

    # 3. Custom parameters if needed:
    uv run python scripts/ws_smoke_test.py --url https://dev-sellntell.agents.hdsupply.com --resolve-ip 35.201.127.235
"""

from __future__ import annotations

import argparse
import asyncio
import functools
import json
import os
from pathlib import Path
import ssl
import struct
import sys
import urllib.error
import urllib.parse
import urllib.request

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
    create_ssl_context,
    get_sso_identity_token,
    handle_websocket_handshake_error,
    load_env_file,
    normalize_endpoints,
    setup_dns_override,
    validate_token_security,
)

# Load environment configuration from .env file if present
load_env_file()

RAW_MODE = False

# campaign_type is sent but inert on the backend (see module docstring).
# Kept as a plain constant, not a CLI flag, since there is currently nothing
# server-side to vary it against -- add a --campaign-type flag if/when
# notes_workflow.validate_payload() starts reading it.
DEFAULT_CAMPAIGN_TYPE = "standard_sales"

# ---------------------------------------------------------------------------
# Scripted turns per scenario. Each turn is one simulated "rep speaks" event.
# (Guided-flow scenarios removed -- that flow is retired.)
# ---------------------------------------------------------------------------

SCENARIOS: dict[str, list[str]] = {
    "clean_save": [
        "I met with the customer on site today. We discussed pricing and "
        "they said it was too expensive for their budget right now. End of "
        "notes.",
        "Save it.",
    ],
    "correction": [
        "Had a phone call about pricing concerns, budget is tight. Done.",
        "Actually change that to a meeting.",
        "Save.",
    ],
    # AIML-2703 AC#3. The correction shapes the ticket names, one per scenario,
    # because they exercise different paths through stage_notes: `correction`
    # above changes a top-level field (event_type), and the three below change a
    # topic's disposition, restate the summary, and add a topic that was never
    # staged.
    #
    # None of these can exercise the supersede gate -- the model always commits
    # the record it just staged, never the one it replaced. That gate is covered
    # by tests/test_notes_workflow_gates.py, which drives notes_workflow
    # directly -- including the live same-session_id call pattern tools.py uses.
    "correction_summary": [
        "Met on site to talk about pricing. They said it was too expensive. "
        "End of notes.",
        "That summary isn't right -- say they're reviewing it with their "
        "finance team before deciding.",
        "Save it.",
    ],
    "correction_disposition": [
        "Met on site and went through pricing. They placed an order for it. "
        "End of notes.",
        "That's wrong -- they didn't order anything, the price was too high "
        "for their budget.",
        "Save it.",
    ],
    "correction_add_topic": [
        "Met on site, we went through pricing and they said it was too "
        "expensive. End of notes.",
        "I also covered the contract renewal and they placed an order for it.",
        "Save it.",
    ],
    "missing_topic": [
        "Talked about pricing, they said it's too expensive.",
        "We didn't get to the contract renewal, ran out of time.",
        "Save it.",
    ],
    "multi_topic": [
        "Met on site. Discussed pricing -- too expensive for them right "
        "now. Also talked about a contract renewal, they already placed an "
        "order for it.",
        "Save.",
    ],
    "silence_nudge": [
        "__SILENCE__",
        (
            "I met with the customer on site today. We discussed pricing and "
            "they said it was too expensive for their budget right now. End of "
            "notes."
        ),
        "Save it.",
    ],
}

PLANNED_TOPICS: dict[str, str] = {
    "clean_save": "Pricing discussion",
    "silence_nudge": "Pricing discussion",
    "correction": "Pricing discussion",
    "correction_summary": "Pricing discussion",
    "correction_disposition": "Pricing discussion",
    # Contract renewal is planned but deliberately not mentioned on the first
    # pass -- the correction turn is what adds it, so this also proves the
    # coverage gate releases once a re-stage supplies the missing topic.
    "correction_add_topic": "Pricing discussion,Contract renewal",
    "missing_topic": "Pricing discussion,Contract renewal",
    "multi_topic": "Pricing discussion,Contract renewal",
}

EXPECT_COMMIT: dict[str, bool] = {
    "clean_save": True,
    "correction": True,
    "correction_summary": True,
    "correction_disposition": True,
    "correction_add_topic": True,
    "missing_topic": True,
    "multi_topic": True,
    "silence_nudge": True,
}


def _summarize_event(evt: dict) -> str | None:
    bits = []
    author = evt.get("author", "?")
    if evt.get("inputTranscription", {}).get("text"):
        bits.append(f"IN_TX={evt['inputTranscription']['text']!r}")
    if evt.get("outputTranscription", {}).get("text"):
        bits.append(f"OUT_TX={evt['outputTranscription']['text']!r}")
    content = evt.get("content") or {}
    for part in content.get("parts", []) or []:
        if part.get("functionCall"):
            fc = part["functionCall"]
            bits.append(f"TOOL_CALL={fc.get('name')}({fc.get('args')})")
        elif part.get("functionResponse"):
            fr = part["functionResponse"]
            bits.append(f"TOOL_RESP={fr.get('name')} -> {fr.get('response')}")
        elif part.get("text"):
            bits.append(f"TEXT={part['text'][:200]!r}")
    if evt.get("interrupted"):
        bits.append("INTERRUPTED")
    if evt.get("turnComplete"):
        bits.append("TURN_COMPLETE")
    if not bits:
        return None
    return f"[{author}] " + " | ".join(bits)


# How long the agent must stay silent AFTER a turn_complete before we accept
# that it has finished and send the next scripted turn.
QUIET_PERIOD_S = 3.0
# After the LAST scripted turn the agent often still owes trailing work --
# e.g. speaking the closing_statement after commit_visit_notes returns, which
# needs another beat (and may need main.py's auto-continue nudge to land).
# Closing the socket at the normal quiet period cuts that off and the
# scenario ends with no commit for reasons that have nothing to do with the
# code under test.
FINAL_QUIET_PERIOD_S = 15.0
# Absolute cap on how long one scripted turn may take.
TURN_TIMEOUT_S = 60.0


async def _drain_until_agent_settles(
    ws, quiet_period: float = QUIET_PERIOD_S, event_collector: list[dict] | None = None
) -> bool:
    """Read events until the agent has genuinely finished its response."""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + TURN_TIMEOUT_S
    saw_turn_complete = False

    while True:
        remaining = deadline - loop.time()
        if remaining <= 0:
            print("(turn timeout -- moving on)")
            return saw_turn_complete
        # Before the first turn_complete, wait as long as the overall cap
        # allows. After it, a short silence means the agent is done.
        wait_for = (
            min(quiet_period, remaining) if saw_turn_complete else remaining
        )
        try:
            raw = await asyncio.wait_for(ws.recv(), timeout=wait_for)
        except asyncio.TimeoutError:
            if saw_turn_complete:
                return True  # agent has gone quiet -- safe to send the next turn
            print("(no response from agent -- moving on)")
            return False

        evt = json.loads(raw)
        if event_collector is not None:
            event_collector.append(evt)
        if RAW_MODE:
            print("RAW:", json.dumps(evt))
        summary = _summarize_event(evt)
        if summary:
            print(summary)
        if evt.get("turnComplete"):
            saw_turn_complete = True


async def run_scenario(
    scenario: str,
    turns: list[str],
    planned_topics: str,
    http_base: str,
    ws_base: str,
    token: str | None = None,
    audio_streaming: bool = False,
    ssl_context: ssl.SSLContext | None = None,
) -> tuple[bool, int]:
    """Run one scripted scenario. Returns (passed: bool, discrepancies: int)."""
    validate_token_security(http_base, token)
    discrepancies = 0
    user_id = "smoke_tester"
    topics_list = (
        [t.strip() for t in planned_topics.split(",") if t.strip()]
        if planned_topics
        else []
    )

    # Mint session on server via POST /api/sessions (AIML-2743 / VertexAiSessionService)
    post_data = json.dumps(
        {
            "user_id": user_id,
            "planned_topics": topics_list,
            "campaign_type": DEFAULT_CAMPAIGN_TYPE,
        }
    ).encode("utf-8")

    session_url = f"{http_base}/api/sessions"
    req_headers = {"Content-Type": "application/json"}
    if token:
        req_headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(
        session_url,
        data=post_data,
        headers=req_headers,
    )

    print(f"\n=== {scenario} ===")
    print(f"minting session via POST {session_url} (cold start may take ~30s if idle)...")

    try:
        with urllib.request.urlopen(req, context=ssl_context, timeout=60) as resp:
            session_info = json.loads(resp.read().decode("utf-8"))
            if session_info.get("status") != "ok":
                raise RuntimeError(f"Failed to create session (status not ok): {session_info}")
            session_id = session_info["session_id"]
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

    query = urllib.parse.urlencode(
        {
            "planned_topics": planned_topics,
            "campaign_type": DEFAULT_CAMPAIGN_TYPE,
        }
    )
    url = f"{ws_base}/{user_id}/{session_id}?{query}"
    print(f"minted session: {session_id}")
    print(f"connecting: {url}")

    ws_headers = {}
    if token:
        ws_headers["Authorization"] = f"Bearer {token}"

    connect_kwargs = {
        "max_size": None,
    }
    if ws_headers:
        connect_kwargs["additional_headers"] = ws_headers
    if ssl_context and url.startswith("wss://"):
        connect_kwargs["ssl"] = ssl_context

    collected_events: list[dict] = []
    try:
        async with websockets.connect(url, **connect_kwargs) as ws:
            while True:
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=60.0)
                except asyncio.TimeoutError:
                    print("[ERROR] Timed out waiting for 'live_ready' from server.", file=sys.stderr)
                    return False, discrepancies
                evt = json.loads(raw)
                evt_type = evt.get("type")
                if evt_type == "error":
                    print(f"[ERROR] Received error event from server: {evt}", file=sys.stderr)
                    return False, discrepancies
                if evt_type == "server_config":
                    print(
                        f"server policy: reconnect={evt.get('reconnect_same_session')}, "
                        f"auto_close_delay_s={evt.get('auto_close_delay_s')}"
                    )
                    continue
                if evt_type == "live_ready":
                    print("connected, live_ready received")
                    break
                print(f"unexpected initial event: {evt}")
                return False, discrepancies

            audio_task = None
            amplitude = 200
            if audio_streaming:

                async def _stream_ambient() -> None:
                    try:
                        while True:
                            pcm_chunk = struct.pack("<320h", *([amplitude] * 320))
                            await ws.send(pcm_chunk)
                            await asyncio.sleep(0.02)
                    except asyncio.CancelledError:
                        pass
                    except Exception as e:
                        print(f"ambient audio streamer ended: {e}")

                audio_task = asyncio.create_task(_stream_ambient())

            try:
                for i, turn in enumerate(turns, start=1):
                    if i > 1:
                        await asyncio.sleep(0.5)

                    if turn == "__SILENCE__":
                        print(
                            f"\n--- turn {i}: REP STAYS SILENT (16s silence for watchdog) ---"
                        )
                        old_amp = amplitude
                        amplitude = 0
                        if not audio_streaming:
                            silence_chunk = struct.pack("<320h", *([0] * 320))
                            for _ in range(16 * 50):
                                await ws.send(silence_chunk)
                                await asyncio.sleep(0.02)
                        else:
                            await asyncio.sleep(16.0)
                        amplitude = old_amp
                        got_nudge = await _drain_until_agent_settles(ws, QUIET_PERIOD_S, collected_events)
                        if not got_nudge:
                            print(
                                "\n[DISCREPANCY DETECTED] Silence watchdog did not trigger a verbal nudge during the 16s quiet period."
                            )
                            print(
                                "-> Note: The deployed revision does not have the silence watchdog enabled or configured.\n"
                            )
                            discrepancies += 1
                        continue

                    print(f"\n--- turn {i}: REP SAYS: {turn!r} ---")
                    await ws.send(json.dumps({"type": "text", "text": turn}))
                    is_last = i == len(turns)
                    await _drain_until_agent_settles(
                        ws, FINAL_QUIET_PERIOD_S if is_last else QUIET_PERIOD_S, collected_events
                    )
                print("\n--- scenario complete ---")
            finally:
                if audio_task is not None:
                    audio_task.cancel()
    except Exception as err:
        handle_websocket_handshake_error(err)
        raise

    tool_calls: list[dict] = []
    tool_responses: list[dict] = []
    for evt in collected_events:
        content = evt.get("content") or {}
        for part in content.get("parts", []) or []:
            if part.get("functionCall"):
                tool_calls.append(part["functionCall"])
            elif part.get("functionResponse"):
                tool_responses.append(part["functionResponse"])

    staging_calls = [c for c in tool_calls if c.get("name") == "stage_visit_notes"]
    staging_resps = [r for r in tool_responses if r.get("name") == "stage_visit_notes"]
    commit_calls = [c for c in tool_calls if c.get("name") == "commit_visit_notes"]
    commit_resps = [r for r in tool_responses if r.get("name") == "commit_visit_notes"]

    has_staging_call = bool(staging_calls)
    has_staging_resp = any(
        r.get("response", {}).get("status") == "staged" for r in staging_resps
    )
    has_commit_success = any(
        r.get("response", {}).get("status") in ("committed", "success")
        for r in commit_resps
    )

    stage_indices = [i for i, r in enumerate(tool_responses) if r.get("name") == "stage_visit_notes"]
    commit_indices = [i for i, r in enumerate(tool_responses) if r.get("name") == "commit_visit_notes"]

    scenario_passed = True
    assertions: list[tuple[str, bool]] = [
        ("Gemini invoked stage_visit_notes", has_staging_call),
        ("stage_visit_notes returned status: staged", has_staging_resp),
    ]

    expect_commit = EXPECT_COMMIT.get(scenario, False)
    if expect_commit:
        assertions.append(("Gemini invoked commit_visit_notes", bool(commit_calls)))
        assertions.append(("commit_visit_notes returned status: success", has_commit_success))

    # All correction scenarios must re-stage (at least 2 stage_visit_notes calls with status: staged)
    # and the re-stage must strictly precede the commit call.
    is_correction = scenario.startswith("correction")
    if is_correction:
        staged_ok_count = len([
            r for r in staging_resps if r.get("response", {}).get("status") == "staged"
        ])
        two_stages_ok = len(staging_calls) >= 2 and staged_ok_count >= 2
        assertions.append(
            (
                f"Correction scenario re-staged notes (>= 2 stage_visit_notes with status: staged; got {len(staging_calls)} calls, {staged_ok_count} staged)",
                two_stages_ok,
            )
        )
        if expect_commit and commit_indices and stage_indices:
            ordering_ok = stage_indices[-1] < commit_indices[0]
            assertions.append(
                ("Final stage_visit_notes strictly preceded commit_visit_notes", ordering_ok)
            )

    # Specific assertions per correction variant:
    if scenario == "correction":
        last_event_type = staging_calls[-1].get("args", {}).get("event_type") if staging_calls else None
        assertions.append(
            (f"Correction turn re-staged event_type as 'Meeting' (got {last_event_type!r})", last_event_type == "Meeting")
        )

    elif scenario == "correction_disposition":
        def _get_disposition_codes(call: dict) -> list[int]:
            topics = call.get("args", {}).get("topics", [])
            return [int(t["disposition_code"]) for t in topics if "disposition_code" in t]

        first_codes = _get_disposition_codes(staging_calls[0]) if len(staging_calls) >= 1 else []
        last_codes = _get_disposition_codes(staging_calls[-1]) if len(staging_calls) >= 2 else []
        disp_changed = bool(first_codes and last_codes and first_codes != last_codes)
        assertions.append(
            (f"Correction updated disposition_code (from {first_codes} to {last_codes})", disp_changed)
        )

    # Coverage gate check: missing_topic and correction_add_topic must achieve full coverage
    if scenario in ("missing_topic", "correction_add_topic"):
        last_staging_resp = staging_resps[-1] if staging_resps else {}
        resp_body = last_staging_resp.get("response", {})
        topics_covered = (
            resp_body.get("all_topics_covered") is True
            and resp_body.get("missing_topics") == []
        )
        assertions.append(
            ("Final stage_visit_notes satisfied coverage gate (all_topics_covered=True, missing_topics=[])", topics_covered)
        )

    print("\nOutcome Assertions:")
    for desc, passed in assertions:
        mark = "[PASS]" if passed else "[FAIL]"
        print(f"  {mark:8s} - {desc}")
        if not passed:
            scenario_passed = False

    return scenario_passed, discrepancies


async def async_main(args: argparse.Namespace) -> None:
    global RAW_MODE
    RAW_MODE = args.raw

    # Determine target URL
    if args.local:
        target_url = "http://localhost:8000"
        resolve_ip = None
        token = None
    else:
        target_url = (
            args.url
            or os.environ.get("DEPLOYED_BASE_URL")
            or "https://dev-sellntell.agents.hdsupply.com"
        )
        resolve_ip = args.resolve_ip or os.environ.get("DEPLOYED_STATIC_IP")
        token = os.environ.get("DEPLOYED_AUTH_TOKEN")

    http_base, ws_base = normalize_endpoints(target_url)
    hostname = urllib.parse.urlparse(http_base).hostname or ""
    is_localhost = hostname in ("localhost", "127.0.0.1", "0.0.0.0")

    # If targeting a remote deployed service and no token provided, get via browser SSO
    if not is_localhost and not token:
        token = get_sso_identity_token()

    if resolve_ip and hostname and not is_localhost:
        setup_dns_override(hostname, resolve_ip)

    ssl_context: ssl.SSLContext | None = None
    if http_base.startswith("https://") or ws_base.startswith("wss://"):
        ssl_context = create_ssl_context(cafile=args.cafile)

    print(f"Target HTTP Base: {http_base}")
    print(f"Target WS Base:   {ws_base}")
    if token:
        print("Auth Token:       [Bound successfully via SSO]")
    else:
        print("Auth Token:       [None (Local mode)]")

    validate_token_security(http_base, token)

    names = [args.scenario] if args.scenario else list(SCENARIOS.keys())
    all_passed = True
    total_discrepancies = 0

    for name in names:
        turns = SCENARIOS[name]
        planned = PLANNED_TOPICS.get(name, "")
        passed, disc = await run_scenario(
            scenario=name,
            turns=turns,
            planned_topics=planned,
            http_base=http_base,
            ws_base=ws_base,
            token=token,
            audio_streaming=args.audio,
            ssl_context=ssl_context,
        )
        if not passed:
            all_passed = False
        total_discrepancies += disc

    if not all_passed:
        print("\n[FAILURE] One or more scenario outcome assertions or connections failed!")
        sys.exit(1)
    elif args.strict and total_discrepancies > 0:
        print(f"\n[STRICT MODE] {total_discrepancies} soft discrepancy(ies) detected (e.g. silence watchdog)!")
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Sell 'n Tell WebSocket smoke test client")
    parser.add_argument(
        "--local",
        action="store_true",
        help="Run against local dev server at http://localhost:8000 without auth",
    )
    parser.add_argument(
        "--url",
        "--base-url",
        dest="url",
        default=None,
        help="Base URL of deployed service (defaults to DEPLOYED_BASE_URL from .env)",
    )
    parser.add_argument(
        "--resolve-ip",
        default=None,
        help="Static IP to resolve hostname to (defaults to DEPLOYED_STATIC_IP from .env)",
    )
    parser.add_argument(
        "--cafile",
        default=None,
        help="Path to custom CA bundle file for TLS verification",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with non-zero exit code if any discrepancy (e.g. silence watchdog) is detected",
    )
    parser.add_argument(
        "--scenario", default=None, help="Run just one scenario (e.g. clean_save, missing_topic)"
    )
    parser.add_argument(
        "--raw", action="store_true", help="Print full raw event JSON"
    )
    parser.add_argument(
        "--audio",
        action="store_true",
        help="Stream continuous background 16kHz PCM audio",
    )
    args = parser.parse_args()
    try:
        asyncio.run(async_main(args))
    except KeyboardInterrupt:
        sys.exit(1)


if __name__ == "__main__":
    main()
