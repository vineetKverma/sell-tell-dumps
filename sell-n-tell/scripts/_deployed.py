"""Shared utilities for deployed GCP and local end-to-end smoke testing.

Centralizes DNS override, SSO token resolution, environment loading,
endpoint normalization, SSL context creation, and WebSocket handshake error handling.
"""

from __future__ import annotations

import functools
import json
import os
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

print = functools.partial(print, flush=True)


def get_repo_root() -> Path:
    """Return the absolute path to the repository root directory."""
    return Path(__file__).resolve().parent.parent


def load_env_file(dotenv_path: Path | str | None = None) -> dict[str, str]:
    """Parse KEY=VALUE pairs from .env into os.environ without third-party dependencies."""
    if dotenv_path is None:
        dotenv_path = get_repo_root() / ".env"
    path = Path(dotenv_path)

    env_vars: dict[str, str] = {}
    if not path.is_file():
        return env_vars

    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip("'\"")
                if k:
                    env_vars[k] = v
                    if k not in os.environ:
                        os.environ[k] = v
    except Exception as exc:
        print(f"[WARN] Failed to parse .env file at {path}: {exc}", file=sys.stderr)

    return env_vars


def setup_dns_override(hostname: str, target_ip: str) -> None:
    """Route DNS lookup for hostname directly to target_ip while preserving TLS SNI."""
    orig_getaddrinfo = socket.getaddrinfo

    def _custom_getaddrinfo(h, port, family=0, type=0, proto=0, flags=0):
        if h == hostname:
            return orig_getaddrinfo(target_ip, port, family, type, proto, flags)
        return orig_getaddrinfo(h, port, family, type, proto, flags)

    socket.getaddrinfo = _custom_getaddrinfo
    print(f"[DNS Override] Routed '{hostname}' directly to static IP '{target_ip}'")


def get_sso_identity_token() -> str:
    """Fetch personal Google ID token via gcloud non-interactively.

    Fails cleanly if expired or missing rather than spawning an interactive browser login.
    """
    print("[Auth SSO] Checking for existing Google Cloud identity token via gcloud...")
    try:
        proc = subprocess.run(
            ["gcloud", "auth", "print-identity-token"],
            capture_output=True,
            text=True,
            check=False,
            shell=(sys.platform == "win32"),
        )
        token = proc.stdout.strip()
        if proc.returncode == 0 and token:
            print("[Auth SSO] Successfully retrieved Google ID token via gcloud.")
            return token
        if proc.stderr and proc.stderr.strip():
            print(f"[Auth SSO] gcloud output: {proc.stderr.strip()}", file=sys.stderr)
    except Exception as exc:
        print(f"[Auth SSO] Error querying gcloud: {exc}", file=sys.stderr)

    error_msg = (
        "\n[Auth Error] No active Google Cloud identity token found.\n"
        "To authenticate, please run the following command in your terminal:\n"
        "    gcloud auth login\n"
        "Then retry this test.\n"
    )
    print(error_msg, file=sys.stderr)
    raise RuntimeError("Missing or expired Google Cloud identity token. Run 'gcloud auth login'.")


def validate_token_security(endpoint: str, token: str | None) -> None:
    """Refuse to send authentication tokens over unencrypted connections to remote hosts."""
    if not token:
        return
    parsed = urllib.parse.urlparse(endpoint)
    hostname = (parsed.hostname or "").lower()
    is_localhost = hostname in ("localhost", "127.0.0.1", "0.0.0.0")
    if parsed.scheme.lower() not in ("https", "wss") and not is_localhost:
        raise ValueError(
            f"Security guardrail: Refusing to send authentication tokens over unencrypted "
            f"'{parsed.scheme}://' to remote host '{hostname}'. Use HTTPS/WSS."
        )


def normalize_endpoints(url_arg: str) -> tuple[str, str]:
    """Normalize input URL into (http_base, ws_base)."""
    raw = url_arg.strip().rstrip("/")
    if not raw.startswith(("http://", "https://", "ws://", "wss://")):
        raw = "https://" + raw

    parsed = urllib.parse.urlparse(raw)
    scheme = parsed.scheme.lower()
    netloc = parsed.netloc

    if scheme in ("https", "wss"):
        http_base = f"https://{netloc}"
        ws_base = f"wss://{netloc}/ws"
    else:
        http_base = f"http://{netloc}"
        ws_base = f"ws://{netloc}/ws"
    return http_base, ws_base


def create_ssl_context(cafile: str | None = None) -> ssl.SSLContext:
    """Create a verified default SSL context.

    Fails loudly if certificate verification fails; never falls back to unverified context.
    """
    return ssl.create_default_context(cafile=cafile)


def extract_websocket_status_code(err: Exception) -> int | None:
    """Extract HTTP status code across websockets 15.x (InvalidStatus) and legacy (InvalidStatusCode)."""
    # websockets 15.x asyncio client raises InvalidStatus with err.response.status_code
    response = getattr(err, "response", None)
    if response is not None and hasattr(response, "status_code"):
        return getattr(response, "status_code")
    # legacy InvalidStatusCode has err.status_code
    if hasattr(err, "status_code"):
        return getattr(err, "status_code")
    return None


def handle_websocket_handshake_error(err: Exception) -> None:
    """Print diagnostic hints for HTTP handshake errors (502 Cloud Armor, 403 IAM, 404 URL Map)."""
    status_code = extract_websocket_status_code(err)
    if status_code is not None:
        print(f"\n[ERROR] WebSocket handshake rejected with HTTP {status_code}", file=sys.stderr)
        if status_code == 502:
            print("-> 502 Bad Gateway: Cloud Armor denied connection. Ensure you are on corporate VPN.", file=sys.stderr)
        elif status_code == 403:
            print("-> 403 Forbidden: Caller lacks Cloud Run Invoker permission or token is missing/invalid.", file=sys.stderr)
        elif status_code == 404:
            print("-> 404 Not Found: Check WebSocket path or Load Balancer URL map.", file=sys.stderr)


def check_server_health(
    http_base: str,
    token: str | None = None,
    ssl_context: ssl.SSLContext | None = None,
    timeout: float = 30.0,
) -> bool:
    """Check if /healthz is reachable and returns status: ok."""
    validate_token_security(http_base, token)
    try:
        req_headers = {}
        if token:
            req_headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(f"{http_base}/healthz", headers=req_headers)
        with urllib.request.urlopen(req, context=ssl_context, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("status") == "ok"
    except Exception:
        return False


def fetch_server_vad_silence_ms(
    http_base: str,
    token: str | None = None,
    ssl_context: ssl.SSLContext | None = None,
    default_ms: int = 2000,
    timeout: float = 30.0,
) -> int:
    """Query /api/config to fetch configured vad_silence_ms, falling back to default_ms."""
    validate_token_security(http_base, token)
    try:
        req_headers = {}
        if token:
            req_headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(f"{http_base}/api/config", headers=req_headers)
        with urllib.request.urlopen(req, context=ssl_context, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if "vad_silence_ms" in data:
                return int(data["vad_silence_ms"])
    except Exception as exc:
        print(
            f"[WARN] Failed to query vad_silence_ms from {http_base}/api/config ({exc}); "
            f"falling back to {default_ms}ms",
            file=sys.stderr,
        )
    return default_ms
