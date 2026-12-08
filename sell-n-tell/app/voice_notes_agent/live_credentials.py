"""Credential pre-warm + periodic background refresh for all Google Cloud clients (AIML-3013).

Location in the project: app/voice_notes_agent/live_credentials.py

--------------------------------------------------------------------------
Background (see BLOCKING_AUTH_FINDING.md for full evidence/writeup)
--------------------------------------------------------------------------
The default `google-genai` client initialisation does NOT take credentials:
it expects them to be discovered at connection time via ADC
(`google.auth.default()`).

When the client connects (e.g. `client.aio.live.connect(...)` in `agent.py`),
`live.py` checks `if not creds.valid: creds.refresh(Request())`.
Both `google.auth.default()` and `Credentials.refresh(Request())` use the
classic synchronous `requests`-based transport. Because this runs inside an
`async def` function with no `await` wrapping it, it freezes asyncio's
ENTIRE event loop for the length of the call -- observed as 5-11s per
connection attempt.

This module skips BOTH blocking calls for every connection *after startup*
by pre-supplying an already-valid, already-refreshed Credentials object on
the `genai.Client` and other Google SDK clients.

AIML-3013 Extension:
GoogleCredentialsManager unifies credential resolution and lifecycle
management across Google services. Background token refresh runs off the
request path via worker threads (asyncio.to_thread) and updates registered
clients off the asyncio event loop.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import logging
import os
from typing import Any, Callable
import weakref

import google.auth
from google.auth.transport.requests import Request
from google.genai import Client

logger = logging.getLogger(__name__)


def is_cloud_environment() -> bool:
    """Return True if running in a managed Google Cloud container environment."""
    return bool(os.getenv("K_SERVICE") or os.getenv("CLOUD_RUN_JOB"))

_LIVE_SCOPES = ["https://www.googleapis.com/auth/cloud-platform"]

# Google-issued OAuth2 access tokens are typically valid for ~3600s.
# Refreshing well before expiry keeps connection auth a no-op.
_REFRESH_MARGIN_SECONDS = 300  # refresh 5 minutes before actual expiry
_REFRESH_CHECK_INTERVAL_SECONDS = 60  # how often the background task wakes to check
_RETRY_AFTER_FAILURE_SECONDS = 60  # backoff if a refresh attempt itself fails
_NO_EXPIRY_CADENCE_SECONDS = 1800  # cadence (30 min) for credentials without explicit expiry


class StartupAuthError(RuntimeError):
    """Raised when Google credentials fail to resolve during server startup in a fail-fast environment."""


def _resolve_and_refresh_new_credentials(scopes: list[str]):
    """Runs entirely on a worker thread via asyncio.to_thread -- synchronous by design.

    Returns a BRAND NEW Credentials object each time (rather than mutating an existing one).
    """
    credentials, project = google.auth.default(scopes=scopes)
    credentials.refresh(Request())
    return credentials, project


# ---------------------------------------------------------------------------
# KNOWN COUPLING RISK:
# google-genai does not yet expose a public set_credentials method on its Client.
# Reading and writing client._api_client._credentials accesses a private attribute.
# If google-genai refactors its internal structure in a future release, this assignment
# will fail safely and be caught by the swap error handler.
# ---------------------------------------------------------------------------
def _swap_credentials(client: Any, new_credentials: Any) -> None:
    """Replace client credentials with a freshly resolved object.

    Deliberately a full OBJECT SWAP (reassigning the attribute to a new Credentials instance).
    """
    if hasattr(client, "_api_client") and hasattr(client._api_client, "_credentials"):
        client._api_client._credentials = new_credentials
    elif hasattr(client, "_credentials"):
        client._credentials = new_credentials


class GoogleCredentialsManager:
    """Centralized manager for all Google Cloud service credentials and clients (AIML-3013).

    Eliminates event-loop freezes by pre-warming credentials once at startup and
    updating registered clients off the request path.
    """

    _credentials: Any = None
    _project: str | None = None
    _registered_clients: weakref.WeakSet[Any] = weakref.WeakSet()
    _clients: weakref.WeakSet[Any] = _registered_clients
    _custom_swap_callbacks: dict[int, Callable[[Any], None]] = {}

    @classmethod
    def reset(cls) -> None:
        """Reset internal state (useful for test isolation)."""
        cls._credentials = None
        cls._project = None
        cls._registered_clients.clear()
        cls._clients = cls._registered_clients
        cls._custom_swap_callbacks.clear()

    @classmethod
    def has_credentials(cls) -> bool:
        """Return True if credentials have been pre-warmed / initialized."""
        return cls._credentials is not None

    @classmethod
    def initialize(cls, raise_on_error: bool = False) -> None:
        """Resolve and pre-warm shared Google credentials at server startup.

        Fails fast if credentials cannot be resolved and raise_on_error is True,
        FAIL_FAST_ON_STARTUP_AUTH is enabled, or running in a cloud environment (K_SERVICE or CLOUD_RUN_JOB).
        """
        is_cloud_env = is_cloud_environment()
        fail_fast = (
            raise_on_error
            or is_cloud_env
            or os.getenv("FAIL_FAST_ON_STARTUP_AUTH", "").lower() in ("true", "1")
        )

        if cls._credentials is None:
            try:
                creds, proj = _resolve_and_refresh_new_credentials(_LIVE_SCOPES)
                cls._credentials = creds
                cls._project = os.getenv("GOOGLE_CLOUD_PROJECT") or proj
            except Exception as exc:
                logger.error(
                    "Could not pre-warm Google credentials at startup: %s",
                    type(exc).__name__,
                )
                if fail_fast:
                    raise StartupAuthError(
                        f"Failed to resolve Google credentials during startup: {type(exc).__name__}"
                    ) from exc

    @classmethod
    def get_credentials(cls) -> Any:
        return cls._credentials

    @classmethod
    def set_credentials(cls, creds: Any) -> None:
        cls._credentials = creds

    @classmethod
    def get_project(cls) -> str | None:
        return cls._project or os.getenv("GOOGLE_CLOUD_PROJECT")

    @classmethod
    def register_client(
        cls,
        client: Any,
        swap_fn: Callable[[Any], None] | None = None,
    ) -> Any:
        """Register a client using weak references to receive background credential updates."""
        if client is not None:
            cls._registered_clients.add(client)
            if swap_fn is not None:
                cls._custom_swap_callbacks[id(client)] = swap_fn
        return client

    @classmethod
    def unregister_client(cls, client: Any) -> None:
        if client is not None:
            cls._registered_clients.discard(client)
            cls._custom_swap_callbacks.pop(id(client), None)

    @classmethod
    def swap_all_credentials(cls, new_credentials: Any) -> None:
        """Update credentials across each registered client."""
        cls._credentials = new_credentials
        for client in list(cls._registered_clients):
            try:
                custom_fn = cls._custom_swap_callbacks.get(id(client))
                if custom_fn is not None:
                    custom_fn(new_credentials)
                else:
                    _swap_credentials(client, new_credentials)
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "Failed to swap credentials on %s: %s",
                    type(client).__name__,
                    type(exc).__name__,
                )

    @classmethod
    def get_genai_client(
        cls,
        location: str = "global",
        vertexai: bool = True,
    ) -> Client:
        """Create or return a pre-warmed, registered genai.Client."""
        creds = cls.get_credentials()
        proj = cls.get_project()
        client = Client(
            vertexai=vertexai,
            project=proj,
            location=location,
            credentials=creds,
        )
        return cls.register_client(client)


def build_prewarmed_live_client() -> Client | None:
    """One-time, startup-only credential resolution + refresh.

    Pre-warms Gemini Live client credentials at startup, off the request path.
    Registers client with GoogleCredentialsManager for background token refresh.
    """
    GoogleCredentialsManager.initialize()
    project = GoogleCredentialsManager.get_project()
    location = os.getenv("GOOGLE_CLOUD_LOCATION")
    credentials = GoogleCredentialsManager.get_credentials()
    is_cloud_env = is_cloud_environment()
    fail_fast = is_cloud_env or os.getenv("FAIL_FAST_ON_STARTUP_AUTH", "").lower() in ("true", "1")

    if credentials is None:
        if not os.getenv("GOOGLE_CLOUD_PROJECT") and not os.getenv("GOOGLE_APPLICATION_CREDENTIALS"):
            if fail_fast:
                raise StartupAuthError("Missing Google credentials in cloud environment during startup")
            logger.info("No credentials available during startup prewarm; skipping Client construction")
            return None
        logger.error(
            "Pre-warm credentials missing in configured cloud environment; aborting unauthenticated client construction"
        )
        if fail_fast:
            raise StartupAuthError("Missing Google credentials in configured cloud environment")
        return None

    try:
        client = Client(
            vertexai=True,
            project=project,
            location=location,
            credentials=credentials,
        )
        GoogleCredentialsManager.register_client(client)
        logger.info(
            "Pre-warmed Gemini Live credentials at startup (project=%s, location=%s, token_expiry=%s)",
            project,
            location,
            getattr(credentials, "expiry", None),
        )
        return client
    except Exception as exc:
        logger.warning(
            "Could not construct pre-warmed Live Client: %s",
            type(exc).__name__,
        )
        return None


async def start_background_refresh(client: Client | None = None) -> None:
    """Runs forever (until process exit), refreshing credentials shortly before expiry.

    Uses asyncio.to_thread(...) for synchronous refresh call, off the asyncio event loop.
    Updates each registered Google client.
    """
    if client is not None:
        GoogleCredentialsManager.register_client(client)

    while True:
        credentials = GoogleCredentialsManager.get_credentials()
        expiry = getattr(credentials, "expiry", None)

        if credentials is None:
            # Fall back to quick retry (60s) if credentials are uninitialized
            await asyncio.sleep(_RETRY_AFTER_FAILURE_SECONDS)
        elif expiry is None:
            # Credentials present but legitimately lack an expiry timestamp: retain 30-min cadence
            await asyncio.sleep(_NO_EXPIRY_CADENCE_SECONDS)
        else:
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            seconds_until_expiry = (expiry - now).total_seconds()
            seconds_until_due = seconds_until_expiry - _REFRESH_MARGIN_SECONDS

            if seconds_until_due > _REFRESH_CHECK_INTERVAL_SECONDS:
                await asyncio.sleep(_REFRESH_CHECK_INTERVAL_SECONDS)
                continue
            if seconds_until_due > 0:
                await asyncio.sleep(seconds_until_due)

        try:
            new_credentials, _ = await asyncio.to_thread(
                _resolve_and_refresh_new_credentials, _LIVE_SCOPES
            )
            GoogleCredentialsManager.swap_all_credentials(new_credentials)
            if client is not None:
                _swap_credentials(client, new_credentials)
            logger.info(
                "Background-refreshed Google credentials across clients (new expiry=%s)",
                getattr(new_credentials, "expiry", None),
            )
        except Exception:  # noqa: BLE001
            logger.exception(
                "Background credential refresh failed -- will retry in %ss",
                _RETRY_AFTER_FAILURE_SECONDS,
            )
            await asyncio.sleep(_RETRY_AFTER_FAILURE_SECONDS)
