"""Tests for AIML-3013: Resilience, Retry-Backoff, Session State Draft Retention,
and Non-Blocking Google Client Auth.

Acceptance Criteria:
1. Each failing dependency (extract, interpret) has a test showing one retry, then
   the typed error and the spoken line: "I couldn't save that, your notes are kept."
2. The transcript and draft stay in session state after a failure, so the rep can
   retry the save.
3. No connection shows an event-loop pause from auth (eliminating the 5-11s freeze
   found in live_credentials.py), checked in an asyncio latency trace.
4. Fail-fast on startup in cloud environments (K_SERVICE, CLOUD_RUN_JOB).
"""

from __future__ import annotations

import asyncio
import concurrent.futures
from datetime import datetime, timedelta, timezone
import gc
import logging
import time
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from app.extraction.catalog import Field
from app.extraction.extract import EventTypes
from app.voice_notes_agent import notes_workflow, turn_guard
from app.voice_notes_agent.confirmation import ConfirmationResult
from app.voice_notes_agent.live_credentials import (
    GoogleCredentialsManager,
    StartupAuthError,
    start_background_refresh,
)
from app.voice_notes_agent.resilience import (
    FALLBACK_SPOKEN_LINE,
    DependencyFailureError,
    format_save_failure_response,
    resilient_extract,
    resilient_interpret,
    with_retry_backoff,
)
from app.voice_notes_agent.tools import (
    _LAST_CONFIRMATION_KEY,
    _STAGED_SESSION_KEY,
    commit_visit_notes,
    stage_visit_notes,
)

try:
    import google.genai.errors as genai_errors
except ImportError:
    genai_errors = None


def _run(coro):
    """Run an async coroutine synchronously using asyncio."""
    return asyncio.run(coro)


@pytest.fixture(autouse=True)
def set_default_project_env(monkeypatch):
    """Ensure GOOGLE_CLOUD_PROJECT is set for tests unless explicitly un-set."""
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "test-project-3013")


@pytest.fixture(autouse=True)
def reset_credentials_manager():
    """Ensure GoogleCredentialsManager is cleanly reset before and after each test."""
    GoogleCredentialsManager.reset()
    yield
    GoogleCredentialsManager.reset()


class MockToolContext:
    """Mock ADK ToolContext providing session and state dicts."""

    def __init__(self, session_id: str = "test-session-3013"):
        self.session = MagicMock()
        self.session.id = session_id
        self.state: dict[str, Any] = {
            notes_workflow.STATE_PLANNED_TOPICS: ["Pricing", "Rollout Schedule"],
        }


# ===========================================================================
# 1. Dependency Retry & Backoff Tests (AC-1)
# ===========================================================================


def test_with_retry_backoff_succeeds_on_second_attempt():
    """Verify that a transient failure is retried once with backoff and succeeds."""

    async def _test():
        attempts = 0
        sleep_durations: list[float] = []

        async def flaky_op():
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise ConnectionError("Temporary connection drop")
            return "success_val"

        async def fake_sleep(duration):
            sleep_durations.append(duration)

        with patch("asyncio.sleep", side_effect=fake_sleep):
            res = await with_retry_backoff(
                flaky_op,
                service_name="test_service",
                max_retries=1,
                initial_backoff_s=0.05,
                backoff_factor=2.0,
            )

        assert res == "success_val"
        assert attempts == 2
        assert len(sleep_durations) == 1
        # initial_backoff_s = 0.05 with uniform(0.5, 1.5) jitter gives [0.025, 0.075]
        assert 0.025 <= sleep_durations[0] <= 0.075

    _run(_test())


def test_with_retry_backoff_fails_fast_on_permanent_error():
    """Verify that non-transient errors (like ValueError) fail immediately without retrying."""

    async def _test():
        attempts = 0

        async def permanent_error_op():
            nonlocal attempts
            attempts += 1
            raise ValueError("Invalid argument")

        with pytest.raises(DependencyFailureError) as exc_info:
            await with_retry_backoff(
                permanent_error_op,
                service_name="test_permanent",
                max_retries=2,
                initial_backoff_s=0.01,
            )

        assert attempts == 1
        assert isinstance(exc_info.value.original_error, ValueError)

    _run(_test())


def test_retry_filtering_gemini_server_and_client_errors():
    """Verify that google-genai 5xx, 429, and concurrent.futures.TimeoutError are recognized as retryable."""

    async def _test():
        if genai_errors is not None:
            # 1. 503 Service Unavailable -> Transient / retryable
            attempts_503 = 0

            async def op_503():
                nonlocal attempts_503
                attempts_503 += 1
                if attempts_503 == 1:
                    raise genai_errors.ServerError(503, "Service Unavailable")
                return "recovered_503"

            res_503 = await with_retry_backoff(
                op_503,
                service_name="genai_503",
                max_retries=1,
                initial_backoff_s=0.001,
            )
            assert res_503 == "recovered_503"
            assert attempts_503 == 2

            # 2. 429 Resource Exhausted / Rate limit -> Transient / retryable
            attempts_429 = 0

            async def op_429():
                nonlocal attempts_429
                attempts_429 += 1
                if attempts_429 == 1:
                    raise genai_errors.ClientError(429, "Too Many Requests")
                return "recovered_429"

            res_429 = await with_retry_backoff(
                op_429,
                service_name="genai_429",
                max_retries=1,
                initial_backoff_s=0.001,
            )
            assert res_429 == "recovered_429"
            assert attempts_429 == 2

            # 3. 400 Bad Request -> Non-transient / fail-fast
            attempts_400 = 0

            async def op_400():
                nonlocal attempts_400
                attempts_400 += 1
                raise genai_errors.ClientError(400, "Bad Request")

            with pytest.raises(DependencyFailureError) as exc_400:
                await with_retry_backoff(
                    op_400,
                    service_name="genai_400",
                    max_retries=2,
                    initial_backoff_s=0.001,
                )
            assert attempts_400 == 1
            assert isinstance(exc_400.value.original_error, genai_errors.ClientError)

            # 4. APIError with 429 -> Transient / retryable
            attempts_api_429 = 0

            async def op_api_429():
                nonlocal attempts_api_429
                attempts_api_429 += 1
                if attempts_api_429 == 1:
                    raise genai_errors.APIError(429, "Rate limit exceeded")
                return "recovered_api_429"

            res_api = await with_retry_backoff(
                op_api_429,
                service_name="genai_api_429",
                max_retries=1,
                initial_backoff_s=0.001,
            )
            assert res_api == "recovered_api_429"
            assert attempts_api_429 == 2

        # 5. concurrent.futures.TimeoutError -> Transient / retryable
        attempts_cft = 0

        async def op_cft():
            nonlocal attempts_cft
            attempts_cft += 1
            if attempts_cft == 1:
                raise concurrent.futures.TimeoutError("Worker thread timeout")
            return "recovered_from_cft"

        res_cft = await with_retry_backoff(
            op_cft,
            service_name="test_cft",
            max_retries=1,
            initial_backoff_s=0.001,
        )
        assert res_cft == "recovered_from_cft"
        assert attempts_cft == 2

    _run(_test())


# --- 1a. resilient_extract ---
def test_resilient_extract_retry_and_typed_error_on_exhaustion():
    """Test extract() dependency using real extract() with a mock client.

    Verifies that real extract() returning error_kind='call' is retried once
    and raises DependencyFailureError on exhaustion, while error_kind='input'
    fails fast without retries.
    """

    async def _test():
        # 1. Transient call failure (e.g. ConnectionError raised inside generate_content)
        call_count = 0

        def mock_generate_content(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            raise ConnectionError(f"Gemini API connection error attempt {call_count}")

        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = mock_generate_content
        mock_fields = [
            Field(id="U-01", name="budget", captures="Budget amount", priority=1)
        ]

        with pytest.raises(DependencyFailureError) as exc_info:
            await resilient_extract(
                note="Dr. Davis has a budget of 50k",
                planned=["budget"],
                vertical="pharma",
                fields=mock_fields,
                client=mock_client,
                event_types=EventTypes(("Meeting",), '- Event type: "Meeting".'),
                versions={"campaigns": "v1", "catalog": "v1", "event_types": "v1", "dispositions": "v1"},
                max_retries=1,
                initial_backoff_s=0.001,
            )

        assert call_count == 2
        err = exc_info.value
        assert err.service_name == "extract"
        assert err.attempts == 2

        resp = format_save_failure_response("extract", err)
        assert resp["status"] == "error"
        assert resp["error"] == "save_failed"
        assert resp["spoken_fallback"] == FALLBACK_SPOKEN_LINE
        assert "ConnectionError" in resp["detail"]
        assert FALLBACK_SPOKEN_LINE in resp["instruction_for_model"]

        # 2. Permanent input failure (e.g. note exceeds limit) fails fast on attempt 1
        huge_note = "A" * 200_000
        client_calls = 0

        def count_calls(*args, **kwargs):
            nonlocal client_calls
            client_calls += 1
            return MagicMock()

        mock_client_fast = MagicMock()
        mock_client_fast.models.generate_content.side_effect = count_calls

        with pytest.raises(DependencyFailureError) as fast_info:
            await resilient_extract(
                note=huge_note,
                planned=["budget"],
                vertical="pharma",
                fields=mock_fields,
                client=mock_client_fast,
                event_types=EventTypes(("Meeting",), '- Event type: "Meeting".'),
                versions={"campaigns": "v1", "catalog": "v1", "event_types": "v1", "dispositions": "v1"},
                max_retries=2,
                initial_backoff_s=0.001,
            )

        assert client_calls == 0  # Pre-call validation refused note
        assert fast_info.value.attempts == 1  # No retry loop executed

    _run(_test())


# --- 1b. resilient_interpret ---
def test_resilient_interpret_retry_and_typed_error_on_exhaustion():
    """Test interpret() dependency: retries once, then formats typed error & spoken line."""

    async def _test():
        call_count = 0

        async def mock_failing_interpret(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            raise ConnectionError(f"Network failure on attempt {call_count}")

        with patch(
            "app.voice_notes_agent.confirmation.interpret_async",
            side_effect=mock_failing_interpret,
        ):
            with pytest.raises(DependencyFailureError) as exc_info:
                await resilient_interpret(
                    "Yes, please save that now.",
                    client=MagicMock(),
                    max_retries=1,
                    initial_backoff_s=0.001,
                    fallback_to_unclear=False,
                )

        assert call_count == 2
        err = exc_info.value
        assert err.service_name == "interpret"

        resp = format_save_failure_response("interpret", err)
        assert resp["status"] == "error"
        assert resp["error"] == "save_failed"
        assert resp["spoken_fallback"] == FALLBACK_SPOKEN_LINE
        assert resp["detail"] == "ConnectionError"
        assert FALLBACK_SPOKEN_LINE in resp["instruction_for_model"]

    _run(_test())


# ===========================================================================
# 2. Session State Retention Across Failures (AC-2)
# ===========================================================================


def test_commit_reset_and_correction_supersedes_failed_draft():
    """Verify that commit failure keeps draft in state and subsequent correction supersedes it."""

    async def _test():
        sid = "session-reset-correction"
        ctx = MockToolContext(session_id=sid)
        turn_guard.cleanup_session(sid)
        notes_workflow._STAGED_NOTES.clear()

        # 1. Stage draft 1
        await stage_visit_notes(
            event_type="On-site visit",
            executive_summary="Draft 1: 50 units",
            raw_transcript_backup="Draft 1: 50 units",
            topics=[
                {"topic": "Pricing", "disposition_code": 1, "executive_summary": "Price 1"},
                {"topic": "Rollout Schedule", "disposition_code": 1, "executive_summary": "Schedule 1"},
            ],
            tool_context=ctx,
        )
        staged_id_1 = ctx.state[_STAGED_SESSION_KEY]
        staged_rec_1 = notes_workflow.get_staged(staged_id_1)

        ctx.state[_LAST_CONFIRMATION_KEY] = "Confirm save?"
        turn_guard.record_agent_speech(sid, "Confirm save?")
        turn_guard.record_user_turn(sid, "Yes, save.")

        # 2. Commit attempt 1 fails due to confirmation classification dependency outage
        with patch(
            "app.voice_notes_agent.tools.resilient_interpret",
            side_effect=DependencyFailureError("interpret", attempts=2, original_error=TimeoutError("Gemini timed out")),
        ):
            fail_resp = await commit_visit_notes(tool_context=ctx)

        assert fail_resp["status"] == "error"
        assert fail_resp["error"] == "save_failed"
        assert fail_resp["service"] == "interpret"
        assert fail_resp["spoken_fallback"] == FALLBACK_SPOKEN_LINE

        # Explicit assertion: committed must not be set True on failure
        assert staged_rec_1["committed"] is False
        assert ctx.state.get("committed") is not True

        # 3. Correction: Rep provides corrected notes and re-stages
        stage_resp_2 = await stage_visit_notes(
            event_type="On-site visit",
            executive_summary="Draft 2: Corrected to 100 units",
            raw_transcript_backup="Draft 2: Corrected to 100 units",
            topics=[
                {"topic": "Pricing", "disposition_code": 1, "executive_summary": "Updated bulk pricing"},
                {"topic": "Rollout Schedule", "disposition_code": 1, "executive_summary": "Updated schedule"},
            ],
            tool_context=ctx,
        )
        staged_id_2 = ctx.state[_STAGED_SESSION_KEY]
        assert staged_id_2 == staged_id_1  # Reuses/updates active dictation session
        staged_rec_2 = notes_workflow.get_staged(staged_id_2)
        assert staged_rec_2["payload"]["executive_summary"] == "Draft 2: Corrected to 100 units"
        assert staged_rec_2["committed"] is False

        # 4. Confirmation interpretation succeeds and notes commit cleanly
        ctx.state[_LAST_CONFIRMATION_KEY] = stage_resp_2["confirmation_text"]
        turn_guard.record_agent_speech(sid, stage_resp_2["confirmation_text"])
        turn_guard.record_user_turn(sid, "Yes, save corrected.")

        with patch(
            "app.voice_notes_agent.tools.resilient_interpret",
            return_value=ConfirmationResult(intent="confirm", reasoning="Confirmed"),
        ):
            success_resp = await commit_visit_notes(tool_context=ctx)

        assert success_resp["status"] == "success"
        assert success_resp["executive_summary"] == "Draft 2: Corrected to 100 units"
        assert ctx.state.get("committed") is True
        assert staged_rec_2["committed"] is True

    _run(_test())


def test_commit_visit_notes_idempotent_replay_executes_commit_once():
    """Verify that calling commit_visit_notes consecutively returns the cached result,

    asserting both return success with identical session_id and closing_statement,
    and that notes_workflow.commit_notes executes exactly once.
    """

    async def _test():
        sid = "session-idempotent-replay"
        ctx = MockToolContext(session_id=sid)
        turn_guard.cleanup_session(sid)
        notes_workflow._STAGED_NOTES.clear()

        stage_resp = await stage_visit_notes(
            event_type="On-site visit",
            executive_summary="Executive summary for idempotency test",
            raw_transcript_backup="Raw transcript backup",
            topics=[
                {"topic": "Pricing", "disposition_code": 1, "executive_summary": "Pricing agreed"},
                {"topic": "Rollout Schedule", "disposition_code": 1, "executive_summary": "Q3 rollout"},
            ],
            tool_context=ctx,
        )
        ctx.state[_LAST_CONFIRMATION_KEY] = stage_resp["confirmation_text"]
        turn_guard.record_agent_speech(sid, stage_resp["confirmation_text"])
        turn_guard.record_user_turn(sid, "Yes, save it.")

        with patch.object(notes_workflow, "commit_notes", wraps=notes_workflow.commit_notes) as spy_commit:
            with patch(
                "app.voice_notes_agent.tools.resilient_interpret",
                return_value=ConfirmationResult(intent="confirm", reasoning="Confirmed"),
            ):
                first_resp = await commit_visit_notes(tool_context=ctx)

            # Second consecutive invocation: rep gives no new input, model replays commit_visit_notes
            second_resp = await commit_visit_notes(tool_context=ctx)

        assert first_resp["status"] == "success"
        assert second_resp["status"] == "success"
        assert first_resp["session_id"] == second_resp["session_id"]
        assert first_resp["closing_statement"] == second_resp["closing_statement"]
        assert first_resp["instruction_for_model"] == second_resp["instruction_for_model"]
        assert spy_commit.call_count == 1

    _run(_test())


# ===========================================================================
# 3. Google Client Auth & Non-Blocking Token Refresh Tests (AC-4)
# ===========================================================================


def test_startup_auth_fail_fast_in_cloud_environment(monkeypatch):
    """Verify that credentials failure in cloud environment (K_SERVICE or CLOUD_RUN_JOB) raises StartupAuthError."""
    # Test K_SERVICE
    monkeypatch.setenv("K_SERVICE", "sell-n-tell-cloudrun")
    monkeypatch.delenv("CLOUD_RUN_JOB", raising=False)

    with patch(
        "app.voice_notes_agent.live_credentials._resolve_and_refresh_new_credentials",
        side_effect=RuntimeError("GCP Metadata server unavailable"),
    ):
        with pytest.raises(StartupAuthError) as exc_info:
            GoogleCredentialsManager.initialize()

        assert "Failed to resolve Google credentials during startup" in str(exc_info.value)

    # Test CLOUD_RUN_JOB
    GoogleCredentialsManager.reset()
    monkeypatch.delenv("K_SERVICE", raising=False)
    monkeypatch.setenv("CLOUD_RUN_JOB", "sell-n-tell-job")

    with patch(
        "app.voice_notes_agent.live_credentials._resolve_and_refresh_new_credentials",
        side_effect=RuntimeError("GCP Metadata server unavailable"),
    ):
        with pytest.raises(StartupAuthError) as exc_info2:
            GoogleCredentialsManager.initialize()

        assert "Failed to resolve Google credentials during startup" in str(exc_info2.value)


def test_startup_auth_sanitizes_logs(caplog, monkeypatch):
    """Verify that startup credential failure logs do not leak raw exception text."""
    monkeypatch.setenv("FAIL_FAST_ON_STARTUP_AUTH", "false")
    caplog.set_level(logging.ERROR)

    with patch(
        "app.voice_notes_agent.live_credentials._resolve_and_refresh_new_credentials",
        side_effect=RuntimeError("secret-token-leak-in-exception-text"),
    ):
        GoogleCredentialsManager.initialize()

        # Check log output: only exception type name is logged, not the raw text
        assert "RuntimeError" in caplog.text
        assert "secret-token-leak-in-exception-text" not in caplog.text


def test_background_refresh_cadence_split():
    """Verify split cadence: missing credentials retry at 60s, missing expiry retains 1800s."""

    async def _test():
        sleep_durations: list[float] = []

        async def fake_sleep(duration):
            sleep_durations.append(duration)
            raise asyncio.CancelledError()

        # 1. Missing credentials -> 60s retry
        GoogleCredentialsManager.set_credentials(None)
        with patch("asyncio.sleep", side_effect=fake_sleep):
            try:
                await start_background_refresh()
            except asyncio.CancelledError:
                pass
        assert sleep_durations == [60]

        # 2. Valid credentials lacking explicit expiry -> 1800s (30m) cadence
        sleep_durations.clear()
        creds_no_expiry = MagicMock(spec=[])  # No expiry attribute
        creds_no_expiry.expiry = None
        GoogleCredentialsManager.set_credentials(creds_no_expiry)

        with patch("asyncio.sleep", side_effect=fake_sleep):
            try:
                await start_background_refresh()
            except asyncio.CancelledError:
                pass
        assert sleep_durations == [1800]

    _run(_test())


def test_non_blocking_google_credentials_refresh():
    """Verify that start_background_refresh runs refresh off-thread without pausing the event loop."""

    async def _test():
        GoogleCredentialsManager.reset()

        fake_creds = MagicMock()
        fake_creds.valid = True
        fake_creds.expiry = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=10)
        GoogleCredentialsManager.set_credentials(fake_creds)

        mock_client1 = MagicMock()
        mock_client2 = MagicMock()
        GoogleCredentialsManager.register_client(mock_client1)
        GoogleCredentialsManager.register_client(mock_client2)

        tick_delays: list[float] = []
        stop_monitor = asyncio.Event()

        async def event_loop_latency_monitor():
            while not stop_monitor.is_set():
                t0 = time.perf_counter()
                await asyncio.sleep(0.005)
                delay = (time.perf_counter() - t0) - 0.005
                tick_delays.append(delay)

        monitor_task = asyncio.create_task(event_loop_latency_monitor())

        refreshed_creds = MagicMock()
        refreshed_creds.valid = True
        refreshed_creds.expiry = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=1)

        def slow_resolver(scopes):
            time.sleep(0.1)  # 100ms slow synchronous I/O
            return refreshed_creds, "mock-project-3013"

        with patch(
            "app.voice_notes_agent.live_credentials._resolve_and_refresh_new_credentials",
            side_effect=slow_resolver,
        ):
            bg_task = asyncio.create_task(start_background_refresh())
            await asyncio.sleep(0.18)
            bg_task.cancel()
            try:
                await bg_task
            except asyncio.CancelledError:
                pass

        stop_monitor.set()
        await monitor_task

        max_tick_delay_ms = max(tick_delays) * 1000.0 if tick_delays else 0.0
        assert max_tick_delay_ms < 50.0, (
            f"Event loop pause exceeded threshold: {max_tick_delay_ms:.2f}ms. "
            "Credentials refresh must run off-thread via asyncio.to_thread."
        )

        assert (
            mock_client1._credentials == refreshed_creds
            or mock_client1._api_client._credentials == refreshed_creds
        )
        assert (
            mock_client2._credentials == refreshed_creds
            or mock_client2._api_client._credentials == refreshed_creds
        )

    _run(_test())


def test_google_credentials_manager_weakref_cleanup():
    """Verify that GoogleCredentialsManager uses WeakSet and cleans up clients on garbage collection."""
    GoogleCredentialsManager.reset()

    class DummyClient:
        def __init__(self):
            self._credentials = None

    c1 = DummyClient()
    c2 = DummyClient()
    GoogleCredentialsManager.register_client(c1)
    GoogleCredentialsManager.register_client(c2)

    assert len(GoogleCredentialsManager._clients) == 2

    del c1
    gc.collect()

    assert len(GoogleCredentialsManager._clients) == 1
    assert c2 in GoogleCredentialsManager._clients
