"""Business-rule and dialogue-step gates for voice notes.

Moved from the legacy _STAGED_NOTES / supersede gates to run directly against
``DialogueStateMachine`` and ``notes_workflow``'s pure draft/commit rules
(validation, planned-topic coverage reminder, in-place corrections, and
one-commit-per-session terminal DONE).
"""

from __future__ import annotations

import json
import logging

import pytest

from conftest import ds, payload, topic, wf


def _stage_via_machine(
    session_state: dict,
    note_payload: dict,
    planned_topics: list[str] | None = None,
    session_id: str = "ws-session-1",
) -> tuple[dict, dict]:
    """Drive LISTENING/READING_BACK/WAITING_FOR_YES -> EXTRACTING -> ASKING/READING_BACK."""
    machine = ds.DialogueStateMachine.load_from_session_state(session_state)
    if machine.current_step != ds.DialogueStep.EXTRACTING:
        machine.transition_to(ds.DialogueStep.EXTRACTING)
    draft, info = wf.prepare_draft(
        note_payload,
        previous_draft=machine.draft_record,
        planned_topics=planned_topics,
        session_id=session_id,
    )
    machine.update_draft_record(draft)
    if info["missing_topics"]:
        machine.transition_to(ds.DialogueStep.ASKING_ABOUT_TOPIC)
    else:
        machine.transition_to(ds.DialogueStep.READING_BACK)
    return draft, info


def _commit_via_machine(session_state: dict, session_id: str) -> object:
    """Drive READING_BACK -> WAITING_FOR_YES -> SAVING -> DONE(COMMITTED)."""
    machine = ds.DialogueStateMachine.load_from_session_state(session_state)
    if machine.current_step == ds.DialogueStep.READING_BACK:
        machine.transition_to(ds.DialogueStep.WAITING_FOR_YES)
    if machine.current_step == ds.DialogueStep.WAITING_FOR_YES:
        machine.transition_to(ds.DialogueStep.SAVING)
    result, updated = wf.commit_draft(session_id, machine.draft_record, True)
    session_state["committed"] = True
    session_state["commit_result"] = (
        result.model_dump(mode="json") if hasattr(result, "model_dump") else dict(result)
    )
    machine.transition_to(
        ds.DialogueStep.DONE, outcome=ds.DialogueOutcome.COMMITTED
    )
    return result


class TestDialogueStepGates:
    """In-place draft updates, coverage gate, and one-commit-per-session."""

    def test_correction_overwrites_in_place(self):
        sid = "ws-session-1"
        state: dict = {}
        _stage_via_machine(
            state,
            payload([topic("Pricing discussion", 2)]),
            planned_topics=["Pricing discussion"],
            session_id=sid,
        )
        _stage_via_machine(
            state,
            payload([topic("Pricing discussion", 8)]),
            planned_topics=["Pricing discussion"],
            session_id=sid,
        )

        machine = ds.DialogueStateMachine.load_from_session_state(state)
        assert machine.current_step == ds.DialogueStep.READING_BACK
        topics = machine.draft_record["payload"]["topics"]
        assert topics[0]["disposition_code"] == 8, "correction did not land"

    def test_correction_count_carries_forward(self):
        sid = "ws-session-2"
        state: dict = {}
        _stage_via_machine(
            state,
            payload([topic("Pricing discussion", 1)]),
            planned_topics=["Pricing discussion"],
            session_id=sid,
        )
        for code in (2, 8):
            _stage_via_machine(
                state,
                payload([topic("Pricing discussion", code)]),
                planned_topics=["Pricing discussion"],
                session_id=sid,
            )
        machine = ds.DialogueStateMachine.load_from_session_state(state)
        assert machine.draft_record["correction_count"] == 2

    def test_one_visit_commits_once(self):
        sid = "ws-session-3"
        state: dict = {}
        _stage_via_machine(
            state,
            payload([topic("Pricing discussion", 2)]),
            planned_topics=["Pricing discussion"],
            session_id=sid,
        )
        _stage_via_machine(
            state,
            payload([topic("Pricing discussion", 8)]),
            planned_topics=["Pricing discussion"],
            session_id=sid,
        )
        _commit_via_machine(state, sid)

        machine = ds.DialogueStateMachine.load_from_session_state(state)
        assert machine.current_step == ds.DialogueStep.DONE
        assert machine.dialogue_outcome == ds.DialogueOutcome.COMMITTED.value
        assert state["committed"] is True
        with pytest.raises(ds.InvalidStepTransitionError):
            machine.transition_to(ds.DialogueStep.EXTRACTING)

    def test_retry_replays_rather_than_404ing(self):
        sid = "ws-session-4"
        state: dict = {}
        _stage_via_machine(
            state,
            payload([topic("Pricing discussion", 8)]),
            planned_topics=["Pricing discussion"],
            session_id=sid,
        )
        machine = ds.DialogueStateMachine.load_from_session_state(state)
        first, updated = wf.commit_draft(sid, machine.draft_record, True)
        again, _ = wf.commit_draft(sid, updated, True)

        assert again is not None, "a retry must not raise"
        assert getattr(again, "session_id", sid) == getattr(
            first, "session_id", sid
        )

    def test_coverage_gate_blocks_then_releases(self):
        sid = "ws-session-5"
        state: dict = {}
        planned = ["Pricing discussion", "Contract renewal"]
        _stage_via_machine(
            state,
            payload([topic("Pricing discussion", 8)]),
            planned_topics=planned,
            session_id=sid,
        )
        machine = ds.DialogueStateMachine.load_from_session_state(state)
        assert machine.current_step == ds.DialogueStep.ASKING_ABOUT_TOPIC

        with pytest.raises(wf.IncompleteCoverageError) as exc:
            wf.commit_draft(sid, machine.draft_record, True)
        assert exc.value.missing_topics == ["Contract renewal"]

        _stage_via_machine(
            state,
            payload(
                [topic("Pricing discussion", 8), topic("Contract renewal", 2)]
            ),
            planned_topics=planned,
            session_id=sid,
        )
        result = _commit_via_machine(state, sid)
        assert result.session_id == sid
        assert state["committed"] is True


def test_an_off_plan_row_does_not_cover_a_planned_topic():
    """The agent adds off-plan subjects as their own rows and leaves undiscussed
    planned topics out. "Plumbing leak" containing "plumbing" must not count
    as the planned Plumbing, or the rep is never asked and it saves with no
    outcome."""
    planned = ["Plumbing", "MF Pools 26"]
    rows = [topic("Plumbing leak"), topic("Pools")]
    assert wf.compute_missing_topics(planned, rows) == ["Plumbing", "MF Pools 26"]
    rows += [topic("plumbing"), topic("MF  Pools 26")]
    assert wf.compute_missing_topics(planned, rows) == []


def test_the_read_back_after_a_reminder_says_what_the_rep_said():
    """After a reminder the rep says they skipped a planned topic; the agent
    re-stages it with discussed=false. That is the topic's outcome, and it was
    planned -- so not "a new topic ... as no outcome yet"."""
    planned = ["Plumbing", "MF Pools 26"]
    old = payload([topic("MF Pools 26")])
    skipped = dict(topic("Plumbing"), discussed=False, disposition_code=None)
    text = wf.build_change_confirmation(old, payload([topic("MF Pools 26"), skipped]), planned)
    assert "noted that you didn't get to Plumbing" in text
    assert "no outcome yet" not in text and "a new topic" not in text
    discussed = topic("Plumbing", code=2)
    assert "added Plumbing as" in wf.build_change_confirmation(old, payload([topic("MF Pools 26"), discussed]), planned)
    off_plan = topic("Water heaters", code=2)
    assert "added a new topic, Water heaters" in wf.build_change_confirmation(
        old, payload([topic("MF Pools 26"), off_plan]), planned)


def test_a_spacing_difference_is_not_read_back_as_a_removed_and_added_topic():
    old, new = payload([topic("MF Pools 26")]), payload([topic("mf  pools 26")])
    text = wf.build_change_confirmation(old, new, ["MF Pools 26"])
    assert "removed" not in text and "added" not in text


def test_a_correction_to_skipped_is_read_back_as_skipped():
    """The rep gave Plumbing an outcome, then says "actually we didn't get to
    it": the read-back says so, not "changed the outcome to no outcome yet"."""
    old = payload([topic("Plumbing", code=2)])
    new = payload([dict(topic("Plumbing", summary="Ran out of time."), discussed=False, disposition_code=None)])
    text = wf.build_change_confirmation(old, new, ["Plumbing"])
    assert "noted that you didn't get to Plumbing" in text
    assert "no outcome yet" not in text
    assert "updated the summary" not in text
    changed = wf.build_change_confirmation(old, payload([topic("Plumbing", code=8)]), ["Plumbing"])
    assert "changed the Plumbing outcome to" in changed


def test_a_correction_to_discussed_adds_an_outcome():
    """The rep first said they didn't get to Plumbing, then that they did:
    there was no outcome to change, so one is added."""
    old = payload([dict(topic("Plumbing"), discussed=False, disposition_code=None)])
    text = wf.build_change_confirmation(old, payload([topic("Plumbing", code=2)]), ["Plumbing"])
    assert "added an outcome for Plumbing:" in text
    assert "changed the Plumbing outcome" not in text


def test_a_near_match_is_reported_but_not_counted(caplog):
    """A paraphrased label ("MF Pools" for "MF Pools 26") still counts as
    missing; it is logged at INFO, once per pair per visit, not on every save."""
    rows = [topic("MF Pools"), topic("Water heaters")]
    assert wf.compute_missing_topics(["MF Pools 26"], rows) == ["MF Pools 26"]
    assert wf.near_matches(["MF Pools 26"], rows) == [("MF Pools 26", "MF Pools")]
    with caplog.at_level(logging.INFO):
        logged = wf.log_near_matches("s-1", ["MF Pools 26"], rows)
    assert "near-match" in caplog.text and "'MF Pools 26'" in caplog.text
    assert all(r.levelno == logging.INFO for r in caplog.records)
    caplog.clear()
    with caplog.at_level(logging.INFO):
        wf.log_near_matches("s-1", ["MF Pools 26"], rows, logged)
    assert "near-match" not in caplog.text
    assert wf.near_matches(["Plumbing"], [topic("Water heaters")]) == []


def test_a_near_match_is_logged_once_across_a_visits_saves(caplog):
    """Through dialogue steps: the first save logs the pair, a correction to the
    same visit does not log it again."""
    planned = ["MF Pools 26"]
    state: dict = {}
    with caplog.at_level(logging.INFO):
        _stage_via_machine(
            state,
            payload([topic("MF Pools")]),
            planned_topics=planned,
            session_id="v-1",
        )
    assert caplog.text.count("near-match") == 1
    caplog.clear()
    with caplog.at_level(logging.INFO):
        _stage_via_machine(
            state,
            payload([topic("MF Pools", code=2)]),
            planned_topics=planned,
            session_id="v-1",
        )
    assert "near-match" not in caplog.text


def test_the_draft_record_survives_a_json_round_trip(caplog):
    """The draft record is stored in ADK session state and persisted as JSON;
    after a restart it is rehydrated from that copy. It must serialise, and a
    re-stage after rehydrating must work and not log the pair again."""
    planned = ["MF Pools 26"]
    state: dict = {}
    _stage_via_machine(
        state,
        payload([topic("MF Pools")]),
        planned_topics=planned,
        session_id="v-2",
    )
    rehydrated_state = json.loads(json.dumps(state))
    assert rehydrated_state[ds.STATE_DRAFT_RECORD]["near_matches_logged"] == [
        ["MF Pools 26", "MF Pools"]
    ]
    with caplog.at_level(logging.INFO):
        _stage_via_machine(
            rehydrated_state,
            payload([topic("MF Pools", code=2)]),
            planned_topics=planned,
            session_id="v-2",
        )
    assert "near-match" not in caplog.text
    json.dumps(rehydrated_state[ds.STATE_DRAFT_RECORD])
