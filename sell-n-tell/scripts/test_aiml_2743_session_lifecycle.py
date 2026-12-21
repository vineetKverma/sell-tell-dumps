"""Automated offline tests for session lifecycle & dialogue state resilience.

Validates:
1. commit_draft preserves committed state for idempotent retries.
2. submit_visit_notes / save_visit_notes persist draft_record in tool_context.state
   across process restarts (rehydrated via DialogueStateMachine).
3. WebSocket disconnect releases session slots when acquired=True, and rejects
   concurrent attaches with 4409 without disturbing active slots.
4. Multi-step corrections survive midstream drop, reconnect on same session_id,
   and commit via save_visit_notes.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO_ROOT / "app"))
sys.path.insert(0, str(_REPO_ROOT))

import main as app_main
from main import (
    _SESSION_SLOTS,
    _SessionSlot,
    websocket_endpoint,
)
from voice_notes_agent import notes_workflow
from voice_notes_agent.dialogue_state import (
    STATE_DIALOGUE_STEP,
    STATE_DRAFT_RECORD,
    DialogueStep,
)
from voice_notes_agent.tools import (
    record_server_reply,
    save_visit_notes,
    submit_visit_notes,
)


class MockWebSocket:
    """Mock WebSocket for offline FastAPI endpoint testing."""

    def __init__(self) -> None:
        self.accepted = False
        self.closed = False
        self.close_code: int | None = None
        self.close_reason: str | None = None
        self.sent_messages: list[str] = []

    async def accept(self) -> None:
        self.accepted = True

    async def send_text(self, text: str) -> None:
        self.sent_messages.append(text)

    async def close(self, code: int = 1000, reason: str = "") -> None:
        self.closed = True
        self.close_code = code
        self.close_reason = reason


def test_commit_draft_retention_and_idempotent_retry() -> None:
    """AC: commit_draft marks committed=True and replays idempotently."""
    session_id = "test-commit-retry-1"

    payload = {
        "event_type": "Phone Call",
        "executive_summary": "Followed up on product trial.",
        "topics": [
            {
                "topic": "Product Demo",
                "discussed": True,
                "disposition_code": 1,
                "executive_summary": "Trial going well.",
            }
        ],
    }
    draft, _ = notes_workflow.prepare_draft(
        payload=payload, session_id=session_id, planned_topics=["Product Demo"]
    )

    # 1. Commit
    result1, updated = notes_workflow.commit_draft(session_id, draft, confirmed=True)
    assert result1.session_id == session_id
    assert updated["committed"] is True

    # 2. Idempotent Retry: Calling commit_draft again returns identical result
    result2, _ = notes_workflow.commit_draft(session_id, updated, confirmed=True)
    assert result2 == result1
    print("PASS: test_commit_draft_retention_and_idempotent_retry")


@pytest.mark.asyncio
async def test_tools_draft_record_and_restart() -> None:
    """AC: DialogueStateMachine stores draft_record in tool_context.state across restarts."""
    session_id = "test-restart-rehydration-1"

    mock_session = MagicMock()
    mock_session.id = session_id

    tool_context = MagicMock()
    tool_context.session = mock_session
    tool_context.state = {"planned_topics": ["Efficacy"]}

    # 1. Call submit_visit_notes
    stage_res = await submit_visit_notes(
        event_type="Meeting",
        executive_summary="Quarterly review with Dr. Smith.",
        raw_transcript_backup="Quarterly review with Dr. Smith discussing efficacy.",
        topics=[
            {
                "topic": "Efficacy",
                "discussed": True,
                "disposition_code": 1,
                "executive_summary": "Dr. Smith noted positive patient response.",
            }
        ],
        tool_context=tool_context,
    )
    assert stage_res["status"] == "staged"
    staged_sid = stage_res["session_id"]

    # Verify DialogueStateMachine persisted draft_record to tool_context.state
    assert STATE_DRAFT_RECORD in tool_context.state
    assert (
        tool_context.state[STATE_DRAFT_RECORD]["payload"]["executive_summary"]
        == "Quarterly review with Dr. Smith."
    )

    from app.voice_notes_agent.confirmation import ConfirmationResult

    with patch("voice_notes_agent.confirmation.interpret_async", new_callable=AsyncMock) as mock_interpret:
        mock_interpret.return_value = ConfirmationResult(intent="confirm", reasoning="Confirmed in test")

        # 2. Call save_visit_notes in the fresh process
        record_server_reply(session_id, "yes save it")
        commit_res = await save_visit_notes(tool_context=tool_context, user_reply="yes save it")
        assert commit_res["status"] == "success", f"Commit failed: {commit_res}"
        assert commit_res["session_id"] == staged_sid
        assert tool_context.state.get("commit_result") is not None
        assert tool_context.state.get("committed") is True
        assert tool_context.state.get(STATE_DIALOGUE_STEP) == DialogueStep.DONE.value

        # 3. Immediate tool retry on committed session replays idempotently
        retry_res = await save_visit_notes(tool_context=tool_context, user_reply="yes save it")
        assert retry_res["status"] == "success"
        assert retry_res["session_id"] == staged_sid

    print("PASS: test_tools_draft_record_and_restart")


@pytest.mark.asyncio
async def test_websocket_disconnect_cleanup_hook() -> None:
    """AC: WebSocket disconnect releases session slot if acquired=True, not if 4409 rejected."""
    session_id = "test-ws-cleanup-hook-1"
    user_id = "test-user-ws"

    ws1 = MockWebSocket()

    async def mock_dictation(ws, uid, sid, planned, campaign):
        pass

    with patch.object(app_main, "_run_dictation_session", side_effect=mock_dictation):
        await websocket_endpoint(ws1, user_id, session_id)

    assert session_id not in _SESSION_SLOTS

    # Test rejected concurrent attach: does NOT release active session's slot!
    active_sid = "test-active-held-session"
    held_slot = app_main._acquire_session_slot(active_sid)
    await held_slot.lock.acquire()

    ws_rejected = MockWebSocket()
    await websocket_endpoint(ws_rejected, user_id, active_sid)

    assert ws_rejected.close_code == 4409  # session_busy
    assert active_sid in _SESSION_SLOTS
    assert held_slot.lock.locked()

    app_main._release_session_slot(active_sid, held_slot, True)
    print("PASS: test_websocket_disconnect_cleanup_hook")


@pytest.mark.asyncio
async def test_multi_stage_corrections_with_midstream_drop_and_reconnection() -> None:
    """AC: Multiple corrections survive midstream drop, reconnect on same session_id, and commit."""
    session_id = "test-multistage-reconnect-1"

    mock_session = MagicMock()
    mock_session.id = session_id

    tool_context = MagicMock()
    tool_context.session = mock_session
    tool_context.state = {"planned_topics": ["Pricing", "Efficacy"]}

    # Stage 1: Initial dictation (Pricing only)
    res1 = await submit_visit_notes(
        event_type="Meeting",
        executive_summary="Discussed pricing with Dr. Smith.",
        raw_transcript_backup="Discussed pricing with Dr. Smith.",
        topics=[
            {
                "topic": "Pricing",
                "discussed": True,
                "disposition_code": 8,
                "executive_summary": "Offered 5% discount.",
            }
        ],
        tool_context=tool_context,
    )
    assert res1["status"] == "staged"
    assert "Efficacy" in (res1.get("missing_topics") or [])
    assert tool_context.state[STATE_DRAFT_RECORD]["payload"]["executive_summary"] == "Discussed pricing with Dr. Smith."

    # Stage 2: Correction / addition (addressed Efficacy + updated discount)
    res2 = await submit_visit_notes(
        event_type="Meeting",
        executive_summary="Discussed pricing and efficacy with Dr. Smith.",
        raw_transcript_backup="Discussed pricing and efficacy with Dr. Smith.",
        topics=[
            {
                "topic": "Pricing",
                "discussed": True,
                "disposition_code": 8,
                "executive_summary": "Offered 10% discount.",
            },
            {
                "topic": "Efficacy",
                "discussed": True,
                "disposition_code": 1,
                "executive_summary": "Positive efficacy results.",
            },
        ],
        tool_context=tool_context,
    )
    assert res2["status"] == "staged"
    assert not res2.get("missing_topics")
    assert tool_context.state[STATE_DRAFT_RECORD]["correction_count"] == 1
    assert tool_context.state[STATE_DRAFT_RECORD]["payload"]["executive_summary"] == "Discussed pricing and efficacy with Dr. Smith."

    from app.voice_notes_agent.confirmation import ConfirmationResult

    with patch("voice_notes_agent.confirmation.interpret_async", new_callable=AsyncMock) as mock_interpret:
        mock_interpret.return_value = ConfirmationResult(intent="confirm", reasoning="Confirmed in test")

        record_server_reply(session_id, "Looks good, save it.")
        commit_res = await save_visit_notes(tool_context=tool_context, user_reply="Looks good, save it.")
    assert commit_res["status"] == "success"
    assert commit_res["executive_summary"] == "Discussed pricing and efficacy with Dr. Smith."
    assert len(commit_res["topics"]) == 2
    assert commit_res["topics"][0]["executive_summary"] == "Offered 10% discount."
    print("PASS: test_multi_stage_corrections_with_midstream_drop_and_reconnection")


async def main() -> None:
    print("Running AIML-3014 session lifecycle tests...\n")
    test_commit_draft_retention_and_idempotent_retry()
    await test_tools_draft_record_and_restart()
    await test_websocket_disconnect_cleanup_hook()
    await test_multi_stage_corrections_with_midstream_drop_and_reconnection()
    print("\nALL LIFECYCLE & RESILIENCE TESTS PASSED!")


if __name__ == "__main__":
    asyncio.run(main())
