"""Acceptance tests for AIML-3014 dialogue-step tools and lifecycle guards."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from app.voice_notes_agent import tools
from app.voice_notes_agent.confirmation import ConfirmationResult
from app.voice_notes_agent.dialogue_state import (
    STATE_DIALOGUE_OUTCOME,
    STATE_DIALOGUE_REV,
    STATE_DIALOGUE_STEP,
    STATE_DRAFT_RECORD,
    DialogueOutcome,
    DialogueStateMachine,
    DialogueStep,
)
from app.voice_notes_agent.silence_watchdog import SilenceWatchdog


def _ctx(session_id: str = "sess-3014", planned: list[str] | None = None):
    state: dict = {}
    if planned is not None:
        state["planned_topics"] = planned
    return SimpleNamespace(state=state, session=SimpleNamespace(id=session_id))


def _topics():
    return [
        {
            "topic": "Pricing",
            "disposition_code": 1,
            "executive_summary": "Quoted pricing.",
            "discussed": True,
        }
    ]


def test_failed_or_refused_second_dictation_does_not_report_first_as_saved():
    async def _run():
        ctx = _ctx("sess-second-dict", planned=["Pricing"])
        r1 = await tools.submit_visit_notes(
            event_type="Meeting",
            executive_summary="First visit.",
            raw_transcript_backup="Met Bob about Pricing.",
            topics=_topics(),
            tool_context=ctx,
        )
        assert r1["status"] == "staged"
        tools.record_server_reply("sess-second-dict", "Yes, save it.")

        with patch(
            "app.voice_notes_agent.tools.resilient_interpret",
            return_value=ConfirmationResult(intent="confirm", reasoning="yes"),
        ):
            s1 = await tools.save_visit_notes(ctx, user_reply="Yes, save it.")
        assert s1["status"] == "success"
        assert ctx.state[STATE_DIALOGUE_STEP] == DialogueStep.DONE.value

        # Second dictation in the same session is refused at terminal DONE
        r2 = await tools.submit_visit_notes(
            event_type="Meeting",
            executive_summary="Second visit.",
            raw_transcript_backup="Met Alice.",
            topics=_topics(),
            tool_context=ctx,
        )
        assert r2["status"] == "error"
        assert r2["error"] == "session_already_done"
        assert "closing_statement" not in r2

    asyncio.run(_run())


def test_same_turn_submit_then_save_refused_without_server_reply():
    """Comment 1: submit -> save in the same turn (no new rep reply) must not commit."""

    async def _run():
        sid = "sess-same-turn"
        ctx = _ctx(sid, planned=["Pricing"])
        tools.record_server_reply(sid, "Initial dictation.")
        r1 = await tools.submit_visit_notes(
            event_type="Meeting",
            executive_summary="First visit.",
            raw_transcript_backup="Met Bob about Pricing.",
            topics=_topics(),
            tool_context=ctx,
        )
        assert r1["status"] == "staged"
        assert ctx.state[STATE_DIALOGUE_STEP] == DialogueStep.READING_BACK.value

        # Model races and calls save_visit_notes in the same turn without a new rep reply
        s1 = await tools.save_visit_notes(ctx, user_reply="yes, save it")
        assert s1["status"] == "error"
        assert s1["error"] == "no_reply_heard"
        assert ctx.state[STATE_DIALOGUE_STEP] == DialogueStep.READING_BACK.value
        assert ctx.state.get("committed") is False

    asyncio.run(_run())


def test_save_uses_server_reply_not_model_user_reply():
    """Comment 2: classifier must evaluate server-captured reply, not model-supplied user_reply."""

    async def _run():
        sid = "sess-server-reply"
        ctx = _ctx(sid, planned=["Pricing"])
        await tools.submit_visit_notes(
            event_type="Meeting",
            executive_summary="First visit.",
            raw_transcript_backup="Met Bob about Pricing.",
            topics=_topics(),
            tool_context=ctx,
        )
        # Server recorded a correction request, while model claims "yes, save it"
        tools.record_server_reply(sid, "Actually change it to a phone call.")

        captured_inputs: list[str] = []

        async def _spy_interpret(text: str, **kwargs):
            captured_inputs.append(text)
            return ConfirmationResult(intent="correction", correction_detail="phone call")

        with patch("app.voice_notes_agent.tools.resilient_interpret", side_effect=_spy_interpret):
            res = await tools.save_visit_notes(ctx, user_reply="yes, save it")

        assert captured_inputs == ["Actually change it to a phone call."]
        assert res["status"] == "blocked"
        assert res["error"] == "correction_requested"
        assert ctx.state.get("committed") is False

    asyncio.run(_run())


def test_rejected_resubmit_from_asking_about_topic_reverts_to_asking_about_topic():
    """Comment 5: failed re-submit from ASKING_ABOUT_TOPIC must revert to ASKING_ABOUT_TOPIC."""

    async def _run():
        sid = "sess-revert-asking"
        ctx = _ctx(sid, planned=["Pricing", "Contract renewal"])
        r1 = await tools.submit_visit_notes(
            event_type="Meeting",
            executive_summary="Discussed Pricing.",
            raw_transcript_backup="Discussed Pricing.",
            topics=_topics(),
            tool_context=ctx,
        )
        assert r1["status"] == "staged"
        assert ctx.state[STATE_DIALOGUE_STEP] == DialogueStep.ASKING_ABOUT_TOPIC.value

        # Re-submit with invalid event_type -> rejected
        r_bad = await tools.submit_visit_notes(
            event_type="InvalidType",
            executive_summary="Updated.",
            raw_transcript_backup="Updated.",
            topics=_topics(),
            tool_context=ctx,
        )
        assert r_bad["status"] == "rejected"
        assert ctx.state[STATE_DIALOGUE_STEP] == DialogueStep.ASKING_ABOUT_TOPIC.value

        # Attempting to save now must still be blocked by ASKING_ABOUT_TOPIC
        tools.record_server_reply(sid, "Yes, save it.")
        s_blocked = await tools.save_visit_notes(ctx, user_reply="Yes, save it.")
        assert s_blocked["status"] == "blocked"
        assert s_blocked["error"] == "incomplete_coverage"

    asyncio.run(_run())


def test_submit_response_does_not_leak_raw_transcript_or_draft_record():
    """Comment 10: submit_visit_notes response must not include draft_record or raw_transcript_backup."""

    async def _run():
        ctx = _ctx("sess-no-leak", planned=["Pricing"])
        res = await tools.submit_visit_notes(
            event_type="Meeting",
            executive_summary="Met Bob.",
            raw_transcript_backup="Sensitive verbatim transcript.",
            topics=_topics(),
            tool_context=ctx,
        )
        assert res["status"] == "staged"
        assert "draft_record" not in res
        assert "raw_transcript_backup" not in res
        assert STATE_DRAFT_RECORD in ctx.state

    asyncio.run(_run())


def test_rejected_second_submit_before_done_clears_prior_commit_markers():
    async def _run():
        ctx = _ctx("sess-reject-clear", planned=["Pricing"])
        ctx.state["committed"] = True
        ctx.state["commit_result"] = {"session_id": "old", "closing_statement": "Saved!"}

        r_bad = await tools.submit_visit_notes(
            event_type="InvalidEventType",
            executive_summary="Bad.",
            raw_transcript_backup="Bad.",
            topics=_topics(),
            tool_context=ctx,
        )
        assert r_bad["status"] == "rejected"
        assert ctx.state["committed"] is False
        assert ctx.state["commit_result"] is None

    asyncio.run(_run())


def test_per_invocation_machine_scoping_increments_revision():
    async def _run():
        ctx = _ctx("sess-rev", planned=["Pricing"])
        await tools.submit_visit_notes(
            event_type="Meeting",
            executive_summary="Draft 1.",
            raw_transcript_backup="Draft 1.",
            topics=_topics(),
            tool_context=ctx,
        )
        rev_after_first = ctx.state[STATE_DIALOGUE_REV]
        assert rev_after_first >= 2

        await tools.submit_visit_notes(
            event_type="Phone Call",
            executive_summary="Draft 2.",
            raw_transcript_backup="Draft 2.",
            topics=_topics(),
            tool_context=ctx,
        )
        assert ctx.state[STATE_DIALOGUE_REV] > rev_after_first
        assert ctx.state[STATE_DRAFT_RECORD]["payload"]["event_type"] == "Phone Call"

    asyncio.run(_run())


def test_reconcile_resumed_saving_committed_and_uncommitted():
    state_committed = {
        STATE_DIALOGUE_STEP: DialogueStep.SAVING.value,
        STATE_DRAFT_RECORD: {"session_id": "s-1", "payload": {"event_type": "Meeting", "topics": []}},
        "committed": True,
        "commit_result": {"session_id": "s-1", "closing_statement": "Saved!"},
    }
    res = tools.reconcile_resumed_saving(state_committed, "s-1")
    assert res == {"session_id": "s-1", "closing_statement": "Saved!"}
    assert state_committed[STATE_DIALOGUE_STEP] == DialogueStep.DONE.value
    assert state_committed[STATE_DIALOGUE_OUTCOME] == DialogueOutcome.COMMITTED.value

    state_pending = {
        STATE_DIALOGUE_STEP: DialogueStep.SAVING.value,
        STATE_DRAFT_RECORD: {"session_id": "s-2", "payload": {"event_type": "Meeting", "topics": []}},
        "committed": False,
    }
    res2 = tools.reconcile_resumed_saving(state_pending, "s-2")
    assert res2 is None
    assert state_pending[STATE_DIALOGUE_STEP] == DialogueStep.WAITING_FOR_YES.value
    assert state_pending[STATE_DRAFT_RECORD]["session_id"] == "s-2"


def test_skip_and_cancel_require_explicit_confirmation_and_watchdog_abandonment():
    async def _run():
        # 1. Skip in save_visit_notes asks for confirmation instead of immediate DONE
        sid = "sess-cancel"
        ctx = _ctx(sid, planned=["Pricing"])
        await tools.submit_visit_notes(
            event_type="Meeting",
            executive_summary="Visit.",
            raw_transcript_backup="Visit.",
            topics=_topics(),
            tool_context=ctx,
        )
        tools.record_server_reply(sid, "Scratch that.")
        with patch(
            "app.voice_notes_agent.tools.resilient_interpret",
            return_value=ConfirmationResult(intent="skip", reasoning="skip"),
        ):
            skip_res = await tools.save_visit_notes(ctx)
        assert skip_res["status"] == "confirm_cancel"
        assert ctx.state[STATE_DIALOGUE_STEP] == DialogueStep.WAITING_FOR_YES.value
        assert ctx.state.get("pending_cancel") is True

        # 2. Confirming discard in cancel_visit_notes transitions to DONE(CANCELLED)
        tools.record_server_reply(sid, "Yes, discard it.")
        with patch(
            "app.voice_notes_agent.tools.resilient_interpret",
            return_value=ConfirmationResult(intent="confirm", reasoning="yes"),
        ):
            cancel_res = await tools.cancel_visit_notes(ctx)
        assert cancel_res["status"] == "cancelled"
        assert ctx.state[STATE_DIALOGUE_STEP] == DialogueStep.DONE.value
        assert ctx.state[STATE_DIALOGUE_OUTCOME] == DialogueOutcome.CANCELLED.value

        # Save after cancellation is refused
        tools.record_server_reply(sid, "yes")
        save_after = await tools.save_visit_notes(ctx, user_reply="yes")
        assert save_after["status"] == "error"
        assert save_after["error"] == "session_already_done"

        # 3. Silence watchdog abandonment
        abandon_state: dict = {
            STATE_DIALOGUE_STEP: DialogueStep.WAITING_FOR_YES.value,
            STATE_DRAFT_RECORD: {"session_id": "sess-abandon", "payload": {"event_type": "Meeting", "topics": []}},
        }

        def _on_abandon():
            m = DialogueStateMachine.load_from_session_state(abandon_state)
            if m.current_step not in (DialogueStep.DONE, DialogueStep.SAVING):
                m.transition_to(DialogueStep.DONE, outcome=DialogueOutcome.ABANDONED)

        wd = SilenceWatchdog(
            session_id="sess-abandon",
            silence_timeout_s=0.01,
            max_silence_prompts=1,
            settle_delay_s=0.0,
            goodbye_grace_s=0.0,
            is_staged_fn=lambda: abandon_state.get(STATE_DIALOGUE_STEP)
            in (DialogueStep.READING_BACK.value, DialogueStep.WAITING_FOR_YES.value),
            on_abandon=_on_abandon,
        )
        wd.consecutive_silence_count = 1
        mock_queue = MagicMock()
        mock_ws = MagicMock()
        mock_ws.close = AsyncMock()
        stopped = await wd._handle_prompt_cycle(mock_queue, mock_ws)
        assert stopped is True
        assert abandon_state[STATE_DIALOGUE_STEP] == DialogueStep.DONE.value
        assert abandon_state[STATE_DIALOGUE_OUTCOME] == DialogueOutcome.ABANDONED.value

    asyncio.run(_run())
