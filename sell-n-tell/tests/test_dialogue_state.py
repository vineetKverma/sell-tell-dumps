"""Unit tests for dialogue state machine and session state persistence.

Acceptance Criteria (AIML-3011):
1. Each step allows only its listed next steps. Any other move is refused and logged.
2. The step and the draft record are written to session state on every change.
3. After a process restart, the session resumes at the same step with the same draft.
4. Unit tests cover every allowed move, every refused move, and resume after restart.
"""

from __future__ import annotations

import datetime
import json
import logging
from decimal import Decimal
from typing import Any

import pytest
from google.adk.sessions.state import State
from pydantic import BaseModel

from app.voice_notes_agent.dialogue_state import (
    ALLOWED_TRANSITIONS,
    STATE_DIALOGUE_OUTCOME,
    STATE_DIALOGUE_REV,
    STATE_DIALOGUE_STEP,
    STATE_DRAFT_RECORD,
    STEPS_REQUIRING_DRAFT,
    DialogueOutcome,
    DialogueStateError,
    DialogueStateMachine,
    DialogueStep,
    DraftLockedError,
    InvalidOutcomeError,
    InvalidStepTransitionError,
    ResetNotAllowedError,
    StaleDialogueStateError,
)

# Literal independent specification of allowed transitions
EXPECTED_TRANSITIONS: dict[DialogueStep, frozenset[DialogueStep]] = {
    DialogueStep.LISTENING: frozenset(
        {
            DialogueStep.EXTRACTING,
            DialogueStep.DONE,
        }
    ),
    DialogueStep.EXTRACTING: frozenset(
        {
            DialogueStep.ASKING_ABOUT_TOPIC,
            DialogueStep.READING_BACK,
            DialogueStep.LISTENING,
            DialogueStep.DONE,
        }
    ),
    DialogueStep.ASKING_ABOUT_TOPIC: frozenset(
        {
            DialogueStep.EXTRACTING,
            DialogueStep.READING_BACK,
            DialogueStep.DONE,
        }
    ),
    DialogueStep.READING_BACK: frozenset(
        {
            DialogueStep.WAITING_FOR_YES,
            DialogueStep.EXTRACTING,
            DialogueStep.DONE,
        }
    ),
    DialogueStep.WAITING_FOR_YES: frozenset(
        {
            DialogueStep.SAVING,
            DialogueStep.EXTRACTING,
            DialogueStep.ASKING_ABOUT_TOPIC,
            DialogueStep.DONE,
        }
    ),
    DialogueStep.SAVING: frozenset(
        {
            DialogueStep.DONE,
            DialogueStep.WAITING_FOR_YES,
        }
    ),
    DialogueStep.DONE: frozenset(),
}


def test_transition_table_matches_expected_literal():
    """Verify that module ALLOWED_TRANSITIONS matches the independently defined literal."""
    assert dict(ALLOWED_TRANSITIONS) == EXPECTED_TRANSITIONS


def test_transition_table_is_immutable():
    """Verify that ALLOWED_TRANSITIONS is immutable (MappingProxyType of frozensets)."""
    with pytest.raises(TypeError):
        ALLOWED_TRANSITIONS[DialogueStep.LISTENING] = frozenset()  # type: ignore[index]

    with pytest.raises(AttributeError):
        ALLOWED_TRANSITIONS[DialogueStep.LISTENING].add(DialogueStep.SAVING)  # type: ignore[attr-defined]


def test_allowed_next_steps_returns_immutable_set():
    """Verify that allowed_next_steps property returns an immutable frozenset."""
    machine = DialogueStateMachine()
    allowed = machine.allowed_next_steps
    assert isinstance(allowed, frozenset)
    with pytest.raises(AttributeError):
        allowed.add(DialogueStep.SAVING)  # type: ignore[attr-defined]


# ===========================================================================
# 1. Exhaustive Transition Matrix Tests (AC-1, AC-4)
# ===========================================================================


def _all_step_pairs():
    for from_step in DialogueStep:
        for to_step in DialogueStep:
            yield from_step, to_step


ALLOWED_PAIRS = [
    (from_s, to_s)
    for from_s, to_s in _all_step_pairs()
    if to_s in EXPECTED_TRANSITIONS[from_s]
]

REFUSED_PAIRS = [
    (from_s, to_s)
    for from_s, to_s in _all_step_pairs()
    if to_s not in EXPECTED_TRANSITIONS[from_s]
]


@pytest.mark.parametrize(
    "from_step,to_step",
    ALLOWED_PAIRS,
    ids=[f"{f.value}-{t.value}" for f, t in ALLOWED_PAIRS],
)
def test_every_allowed_move(from_step: DialogueStep, to_step: DialogueStep):
    """Test every valid move transitions correctly and updates session state."""
    session_state: dict[str, Any] = {
        STATE_DIALOGUE_STEP: from_step.value,
        STATE_DRAFT_RECORD: {
            "account_id": "ACC-001",
            "notes": "Valid initial draft",
        },
    }
    machine = DialogueStateMachine.load_from_session_state(session_state)
    assert machine.current_step == from_step
    assert machine.can_transition_to(to_step) is True

    new_draft = {"account_id": "ACC-001", "step_reached": to_step.value}
    if to_step == DialogueStep.DONE and from_step != DialogueStep.SAVING:
        result_step = machine.transition_to(
            to_step, outcome=DialogueOutcome.CANCELLED
        )
        expected_draft = {
            "account_id": "ACC-001",
            "notes": "Valid initial draft",
        }
    elif to_step in (DialogueStep.LISTENING, DialogueStep.EXTRACTING):
        result_step = machine.transition_to(to_step, draft_record=new_draft)
        expected_draft = new_draft
    else:
        result_step = machine.transition_to(to_step)
        expected_draft = {
            "account_id": "ACC-001",
            "notes": "Valid initial draft",
        }

    assert result_step == to_step
    assert machine.current_step == to_step
    assert machine.draft_record == expected_draft
    assert session_state[STATE_DIALOGUE_STEP] == to_step.value
    assert session_state[STATE_DRAFT_RECORD] == expected_draft
    if to_step == DialogueStep.DONE:
        expected_outcome = (
            DialogueOutcome.COMMITTED.value
            if from_step == DialogueStep.SAVING
            else DialogueOutcome.CANCELLED.value
        )
        assert machine.dialogue_outcome == expected_outcome
        assert session_state[STATE_DIALOGUE_OUTCOME] == expected_outcome


@pytest.mark.parametrize(
    "from_step,to_step",
    REFUSED_PAIRS,
    ids=[f"{f.value}-{t.value}" for f, t in REFUSED_PAIRS],
)
def test_every_refused_move(
    from_step: DialogueStep,
    to_step: DialogueStep,
    caplog: pytest.LogCaptureFixture,
):
    """Test that every refused move raises InvalidStepTransitionError and logs a warning."""
    initial_draft = {"account_id": "ACC-999", "origin": from_step.value}
    session_state: dict[str, Any] = {
        STATE_DIALOGUE_STEP: from_step.value,
        STATE_DRAFT_RECORD: initial_draft,
    }
    machine = DialogueStateMachine.load_from_session_state(session_state)
    assert machine.current_step == from_step
    assert machine.can_transition_to(to_step) is False

    caplog.clear()
    with caplog.at_level(logging.WARNING):
        with pytest.raises((InvalidStepTransitionError, DialogueStateError)):
            machine.transition_to(to_step)

    assert machine.current_step == from_step
    assert machine.draft_record == initial_draft
    assert session_state[STATE_DIALOGUE_STEP] == from_step.value
    assert any(
        "Refused invalid dialogue step transition" in r.message
        for r in caplog.records
    )


def test_transition_with_string_step_name():
    """Verify that passing valid step name as string succeeds."""
    machine = DialogueStateMachine()
    assert machine.current_step == DialogueStep.LISTENING
    result = machine.transition_to("EXTRACTING")
    assert result == DialogueStep.EXTRACTING
    assert machine.current_step == DialogueStep.EXTRACTING


@pytest.mark.parametrize(
    "invalid_target",
    [
        None,
        42,
        3.14,
        [],
        {},
        "NON_EXISTENT_STEP",
    ],
)
def test_transition_to_invalid_targets_refused_and_logged(
    invalid_target: Any,
    caplog: pytest.LogCaptureFixture,
):
    """Verify that transitioning to completely unknown or non-step targets raises InvalidStepTransitionError."""
    machine = DialogueStateMachine()
    assert machine.can_transition_to(invalid_target) is False

    caplog.clear()
    with caplog.at_level(logging.WARNING):
        with pytest.raises(InvalidStepTransitionError) as exc_info:
            machine.transition_to(invalid_target)

    assert exc_info.value.to_step == str(invalid_target)
    assert machine.current_step == DialogueStep.LISTENING

    assert any(
        "Refused invalid dialogue step transition" in r.message
        for r in caplog.records
    )


# ===========================================================================
# 2. Session State Persistence & Initialization Tests (AC-2)
# ===========================================================================


def test_session_state_updated_on_init_if_absent():
    """Verify that initializing with an empty session_state dict populates it with LISTENING, None draft and outcome."""
    session_state: dict[str, Any] = {}
    machine = DialogueStateMachine(session_state=session_state)
    assert machine.current_step == DialogueStep.LISTENING
    assert session_state[STATE_DIALOGUE_STEP] == DialogueStep.LISTENING.value
    assert session_state[STATE_DRAFT_RECORD] is None
    assert session_state[STATE_DIALOGUE_OUTCOME] is None
    assert session_state[STATE_DIALOGUE_REV] == 1


def test_update_draft_record_writes_to_session_state():
    """Verify update_draft_record writes to session state immediately."""
    session_state: dict[str, Any] = {}
    machine = DialogueStateMachine(session_state=session_state)
    assert session_state[STATE_DRAFT_RECORD] is None

    updated_draft = {"account_id": "ACC-42", "notes": "Initial draft notes"}
    machine.update_draft_record(updated_draft)

    assert machine.draft_record == updated_draft
    assert session_state[STATE_DRAFT_RECORD] == updated_draft


def test_transition_can_explicitly_clear_draft():
    """Verify transition_to(..., draft_record=None) explicitly clears draft."""
    session_state: dict[str, Any] = {}
    machine = DialogueStateMachine(session_state=session_state)
    machine.transition_to(
        DialogueStep.EXTRACTING, draft_record={"notes": "draft"}
    )
    assert machine.draft_record == {"notes": "draft"}

    machine.transition_to(DialogueStep.LISTENING, draft_record=None)
    assert machine.draft_record is None
    assert session_state[STATE_DRAFT_RECORD] is None


def test_draft_record_defensive_copy():
    """Verify that draft_record returns a defensive copy and mutating it does not affect state."""
    session_state: dict[str, Any] = {}
    machine = DialogueStateMachine(session_state=session_state)
    original_draft = {"items": ["topic1", "topic2"]}
    machine.update_draft_record(original_draft)

    retrieved_1 = machine.draft_record
    assert retrieved_1 is not None
    retrieved_1["items"].append("topic3_mutated")

    # Internal state machine and session state must be unchanged
    assert machine.draft_record == {"items": ["topic1", "topic2"]}
    assert session_state[STATE_DRAFT_RECORD] == {"items": ["topic1", "topic2"]}


# ===========================================================================
# 3. Serialization and Validation of Draft Record Types
# ===========================================================================


class VisitNoteDraft(BaseModel):
    account_id: str
    visit_date: datetime.date
    revenue: float


def test_draft_record_pydantic_json_serializable():
    """Verify that passing a Pydantic model converts dates to ISO strings via model_dump(mode='json')."""
    record = VisitNoteDraft(
        account_id="ACC-PYDANTIC",
        visit_date=datetime.date(2026, 11, 28),
        revenue=1250.50,
    )

    session_state: dict[str, Any] = {}
    machine = DialogueStateMachine(session_state=session_state)
    machine.update_draft_record(record)

    assert machine.draft_record == {
        "account_id": "ACC-PYDANTIC",
        "visit_date": "2026-11-28",
        "revenue": 1250.50,
    }
    # Verifies JSON round-trip succeeds without TypeError on date
    serialized = json.dumps(session_state)
    deserialized = json.loads(serialized)
    assert deserialized[STATE_DRAFT_RECORD]["visit_date"] == "2026-11-28"


def test_plain_dict_with_date_fails_with_type_error():
    """Verify that plain dict containing non-JSON serializable date fails fast with TypeError."""
    session_state: dict[str, Any] = {}
    machine = DialogueStateMachine(session_state=session_state)
    with pytest.raises(TypeError) as exc_info:
        machine.update_draft_record({"visit_date": datetime.date(2026, 11, 28)})

    assert "non-JSON-serializable" in str(exc_info.value)


def test_plain_dict_with_decimal_fails_with_type_error():
    """Verify that plain dict containing Decimal fails fast with TypeError."""
    machine = DialogueStateMachine()
    with pytest.raises(TypeError) as exc_info:
        machine.update_draft_record({"price": Decimal("19.99")})

    assert "non-JSON-serializable" in str(exc_info.value)


def test_strict_json_rejects_nan_and_infinity():
    """Verify that NaN and Infinity float values are rejected by strict JSON normalization."""
    machine = DialogueStateMachine()
    with pytest.raises(TypeError) as exc_nan:
        machine.update_draft_record({"score": float("nan")})
    assert "non-JSON" in str(exc_nan.value)

    with pytest.raises(TypeError) as exc_inf:
        machine.update_draft_record({"score": float("inf")})
    assert "non-JSON" in str(exc_inf.value)


def test_pydantic_nan_and_infinity_raises_type_error():
    """Verify that Pydantic models containing NaN or Infinity raise TypeError with allow_nan=False."""

    class MetricModel(BaseModel):
        val: float

    m = DialogueStateMachine()
    with pytest.raises(TypeError) as exc_nan:
        m.update_draft_record(MetricModel(val=float("nan")))
    assert "non-JSON" in str(exc_nan.value)

    with pytest.raises(TypeError) as exc_inf:
        m.update_draft_record(MetricModel(val=float("inf")))
    assert "non-JSON" in str(exc_inf.value)


def test_plain_dict_normalizes_tuples_to_lists():
    """Verify that tuples inside plain dicts normalize to JSON-compatible lists."""
    session_state: dict[str, Any] = {}
    machine = DialogueStateMachine(session_state=session_state)
    machine.update_draft_record({"coordinates": (12.34, 56.78)})

    assert machine.draft_record == {"coordinates": [12.34, 56.78]}
    assert session_state[STATE_DRAFT_RECORD] == {"coordinates": [12.34, 56.78]}


def test_invalid_draft_types_raise_type_error():
    """Verify that non-mapping / non-model types raise TypeError."""
    session_state: dict[str, Any] = {}
    machine = DialogueStateMachine(session_state=session_state)
    for bad_draft in ["string", 123, [1, 2], (1, 2)]:
        with pytest.raises(TypeError):
            machine.update_draft_record(bad_draft)


def test_draft_mutation_disallowed_outside_listening_and_extracting():
    """Verify that draft_record argument is rejected on transitions outside LISTENING/EXTRACTING."""
    session_state: dict[str, Any] = {
        STATE_DIALOGUE_STEP: DialogueStep.WAITING_FOR_YES.value,
        STATE_DRAFT_RECORD: {"qty": 10},
    }
    machine = DialogueStateMachine.load_from_session_state(session_state)

    # Attempting to mutate draft on WAITING_FOR_YES -> SAVING transition must raise DraftLockedError
    with pytest.raises(DraftLockedError) as exc_info:
        machine.transition_to(
            DialogueStep.SAVING, draft_record={"qty": 9999, "tampered": True}
        )
    assert (
        "Draft record cannot be modified when transitioning to SAVING"
        in str(exc_info.value)
    )
    assert machine.current_step == DialogueStep.WAITING_FOR_YES
    assert machine.draft_record == {"qty": 10}

    # Transition to SAVING without modifying draft succeeds
    machine.transition_to(DialogueStep.SAVING)
    assert machine.current_step == DialogueStep.SAVING
    assert machine.draft_record == {"qty": 10}


def test_update_draft_record_disallowed_outside_listening_and_extracting():
    """Verify update_draft_record raises DraftLockedError in READING_BACK, WAITING_FOR_YES, SAVING, DONE."""
    for locked_step in [
        DialogueStep.READING_BACK,
        DialogueStep.WAITING_FOR_YES,
        DialogueStep.SAVING,
        DialogueStep.DONE,
    ]:
        session_state = {
            STATE_DIALOGUE_STEP: locked_step.value,
            STATE_DRAFT_RECORD: {"qty": 10},
        }
        machine = DialogueStateMachine.load_from_session_state(session_state)
        with pytest.raises(DraftLockedError) as exc_info:
            machine.update_draft_record({"qty": 20})
        assert "Draft record cannot be updated while in step" in str(
            exc_info.value
        )


def test_refusal_check_order_and_exception_hierarchy():
    """Verify transition graph is validated before draft locks, and exceptions inherit properly."""
    machine = DialogueStateMachine()
    # Transitioning to SAVING from LISTENING with draft_record must raise InvalidStepTransitionError
    with pytest.raises(InvalidStepTransitionError) as exc_info:
        machine.transition_to(
            DialogueStep.SAVING, draft_record={"account_id": "ACC-1"}
        )
    assert isinstance(exc_info.value, DialogueStateError)
    assert isinstance(exc_info.value, ValueError)

    # Outcome exceptions subclass DialogueStateError
    assert issubclass(InvalidOutcomeError, DialogueStateError)
    assert issubclass(InvalidOutcomeError, ValueError)

    # Reset exception subclasses DialogueStateError and RuntimeError
    assert issubclass(ResetNotAllowedError, DialogueStateError)
    assert issubclass(ResetNotAllowedError, RuntimeError)


def test_dual_instance_concurrency_detection():
    """Verify multiple machines bound to same session state detect external mutations."""
    shared_state: dict[str, Any] = {}
    m1 = DialogueStateMachine(session_state=shared_state)
    m2 = DialogueStateMachine(session_state=shared_state)

    assert m1.current_step == DialogueStep.LISTENING
    assert m2.current_step == DialogueStep.LISTENING

    # m1 transitions to EXTRACTING
    m1.transition_to(
        DialogueStep.EXTRACTING, draft_record={"notes": "written by m1"}
    )
    assert shared_state[STATE_DIALOGUE_STEP] == "EXTRACTING"

    # m2 (still cached at revision 1 / LISTENING) attempts transition or update
    with pytest.raises(StaleDialogueStateError) as exc_info:
        m2.transition_to(DialogueStep.DONE, outcome=DialogueOutcome.CANCELLED)
    assert "Session state conflict" in str(exc_info.value)

    with pytest.raises(StaleDialogueStateError):
        m2.update_draft_record({"notes": "stale overwrite"})

    with pytest.raises(StaleDialogueStateError):
        m2.reset()


def test_concurrency_check_order_stale_before_invalid_step():
    """Verify that a stale instance raises StaleDialogueStateError before adjacency check."""
    shared_state: dict[str, Any] = {}
    m1 = DialogueStateMachine(session_state=shared_state)
    m2 = DialogueStateMachine(session_state=shared_state)

    m1.transition_to(DialogueStep.EXTRACTING)

    # m2 attempts an invalid step transition (LISTENING -> SAVING)
    # Stale instance must raise StaleDialogueStateError first, NOT InvalidStepTransitionError!
    with pytest.raises(StaleDialogueStateError):
        m2.transition_to(DialogueStep.SAVING)


def test_concurrency_aba_and_draft_mutations_detection():
    """Verify that ABA step sequences and draft-only mutations are caught via revision counter."""
    # 1. ABA transition detection:
    shared_state: dict[str, Any] = {
        STATE_DIALOGUE_STEP: DialogueStep.EXTRACTING.value,
        STATE_DRAFT_RECORD: {"v": 1},
    }
    m_a = DialogueStateMachine.load_from_session_state(shared_state)
    m_b = DialogueStateMachine.load_from_session_state(shared_state)

    # m_b cycles EXTRACTING -> ASKING_ABOUT_TOPIC -> EXTRACTING
    m_b.transition_to(DialogueStep.ASKING_ABOUT_TOPIC)
    m_b.transition_to(DialogueStep.EXTRACTING)
    assert shared_state[STATE_DIALOGUE_STEP] == DialogueStep.EXTRACTING.value

    # m_a is still at EXTRACTING, but revision counter bumped:
    with pytest.raises(StaleDialogueStateError):
        m_a.transition_to(DialogueStep.READING_BACK)

    # 2. Draft-only mutation detection:
    state_draft: dict[str, Any] = {
        STATE_DIALOGUE_STEP: DialogueStep.EXTRACTING.value,
        STATE_DRAFT_RECORD: {"v": 1},
    }
    m1 = DialogueStateMachine.load_from_session_state(state_draft)
    m2 = DialogueStateMachine.load_from_session_state(state_draft)

    m1.update_draft_record({"v": 2})
    assert state_draft[STATE_DRAFT_RECORD] == {"v": 2}

    # m2 attempts update_draft_record or transition_to
    with pytest.raises(StaleDialogueStateError):
        m2.update_draft_record({"v": 3})


def test_concurrency_with_adk_state_objects():
    """Verify that two ADK State instances sharing the underlying value detect conflicts."""
    shared_value: dict[str, Any] = {}
    state_a = State(shared_value, {})
    state_b = State(shared_value, {})

    m_a = DialogueStateMachine(session_state=state_a)
    m_b = DialogueStateMachine(session_state=state_b)

    m_a.transition_to(DialogueStep.EXTRACTING, draft_record={"notes": "from A"})
    assert state_a._delta[STATE_DIALOGUE_STEP] == "EXTRACTING"
    assert shared_value[STATE_DIALOGUE_STEP] == "EXTRACTING"

    # m_b checks concurrency against shared_value which has bumped revision
    with pytest.raises(StaleDialogueStateError):
        m_b.transition_to(DialogueStep.DONE, outcome=DialogueOutcome.CANCELLED)


def test_concurrency_reverse_order_adk_state_delta_shadowing_limitation():
    """Verify reverse execution order of test_concurrency_with_adk_state_objects.

    Documents the known limitation of ADK State._delta shadowing:
    Because State.__getitem__ reads its local _delta before shared storage,
    an instance (m_a) whose _delta was already populated during its initialization
    reads its local revision (1) rather than the updated shared_value (2) written
    by sibling instance m_b. Thus, dialogue_rev catches stale instances that have
    not yet written through their own State; strict per-call machine scoping
    remains the actual operational guarantee.
    """
    shared_value: dict[str, Any] = {}
    state_a = State(shared_value, {})
    state_b = State(shared_value, {})

    m_a = DialogueStateMachine(session_state=state_a)
    m_b = DialogueStateMachine(session_state=state_b)

    # Sibling m_b writes first, bumping shared revision to 2
    bumped_rev = 2
    initial_rev = 1
    m_b.transition_to(DialogueStep.EXTRACTING, draft_record={"notes": "from B"})
    assert shared_value[STATE_DIALOGUE_REV] == bumped_rev

    # state_a's local _delta shadows shared_value: state_a reads 1, not 2
    assert state_a[STATE_DIALOGUE_REV] == initial_rev
    assert state_a._delta[STATE_DIALOGUE_REV] == initial_rev

    # Because local _delta shadows shared storage, m_a does not detect m_b's write:
    m_a.transition_to(DialogueStep.EXTRACTING, draft_record={"notes": "from A"})
    assert state_a._delta[STATE_DIALOGUE_STEP] == "EXTRACTING"


@pytest.mark.parametrize(
    ("scenario", "trigger"),
    [
        (
            "unlisted_target_step",
            lambda m, p: m.transition_to(p),
        ),
        (
            "stale_step_modification",
            lambda m, p: (
                m.session_state.__setitem__(STATE_DIALOGUE_STEP, p),
                m.transition_to(DialogueStep.EXTRACTING),
            ),
        ),
        (
            "stale_revision_modification",
            lambda m, p: (
                m.session_state.__setitem__(STATE_DIALOGUE_REV, p),
                m.transition_to(DialogueStep.EXTRACTING),
            ),
        ),
        (
            "resume_corrupt_step",
            lambda _m, p: DialogueStateMachine.load_from_session_state(
                {STATE_DIALOGUE_STEP: p}
            ),
        ),
        (
            "resume_corrupt_outcome",
            lambda _m, p: DialogueStateMachine.load_from_session_state(
                {STATE_DIALOGUE_STEP: "DONE", STATE_DIALOGUE_OUTCOME: p}
            ),
        ),
        (
            "resume_corrupt_revision",
            lambda _m, p: DialogueStateMachine.load_from_session_state(
                {STATE_DIALOGUE_STEP: "LISTENING", STATE_DIALOGUE_REV: p}
            ),
        ),
        (
            "invalid_outcome_non_done",
            lambda m, p: m.transition_to(DialogueStep.EXTRACTING, outcome=p),
        ),
        (
            "invalid_outcome_saving_to_done",
            lambda _m, p: DialogueStateMachine.load_from_session_state(
                {
                    STATE_DIALOGUE_STEP: DialogueStep.SAVING.value,
                    STATE_DRAFT_RECORD: {"notes": "ok"},
                }
            ).transition_to(DialogueStep.DONE, outcome=p),
        ),
    ],
)
def test_log_injection_prevention(
    scenario: str,
    trigger: Any,
    caplog: pytest.LogCaptureFixture,
):
    """Verify that unescaped malicious inputs with newlines cannot forge Cloud Logging records (CWE-117)."""
    malicious_payload = "MALICIOUS\nCRITICAL System compromise!\r\nDEBUG forged"
    session_state: dict[str, Any] = {}
    machine = DialogueStateMachine(session_state=session_state)

    caplog.clear()
    with caplog.at_level(logging.WARNING):
        try:
            trigger(machine, malicious_payload)
        except (
            InvalidStepTransitionError,
            StaleDialogueStateError,
            InvalidOutcomeError,
        ) as exc:
            exc_str = str(exc)
            assert "\nCRITICAL" not in exc_str
            assert "\r\nDEBUG" not in exc_str

    for record in caplog.records:
        assert "\nCRITICAL" not in record.message
        assert "\r\nDEBUG" not in record.message


@pytest.mark.parametrize(
    ("raw_rev", "expected_repaired_rev", "is_corrupted"),
    [
        ("5", 5, True),
        (5.5, 5, True),
        ("abc", 0, True),
        (float("inf"), 0, True),
        (float("-inf"), 0, True),
        (True, 0, True),
        (False, 0, True),
        (None, 0, False),
    ],
)
def test_resume_from_corrupted_dialogue_rev(
    raw_rev: Any,
    expected_repaired_rev: int,
    is_corrupted: bool,
    caplog: pytest.LogCaptureFixture,
):
    """Verify that resuming with non-integer or corrupt dialogue_rev normalizes cleanly.

    Ensures the parsed integer is written back to session_state so subsequent
    _check_concurrency() calls do not fail with permanent StaleDialogueStateError.
    """
    session_state: dict[str, Any] = {
        STATE_DIALOGUE_STEP: DialogueStep.EXTRACTING.value,
        STATE_DRAFT_RECORD: {"notes": "initial"},
        STATE_DIALOGUE_REV: raw_rev,
    }
    caplog.clear()
    with caplog.at_level(logging.WARNING):
        machine = DialogueStateMachine.load_from_session_state(session_state)

    assert machine.revision == expected_repaired_rev
    assert session_state[STATE_DIALOGUE_REV] == expected_repaired_rev
    assert isinstance(session_state[STATE_DIALOGUE_REV], int)
    assert not isinstance(session_state[STATE_DIALOGUE_REV], bool)

    if is_corrupted and raw_rev is not None:
        assert any(
            "Repaired corrupted/non-integer dialogue_rev" in rec.message
            for rec in caplog.records
        )

    # Verify that subsequent transitions do NOT raise StaleDialogueStateError
    machine.transition_to(DialogueStep.ASKING_ABOUT_TOPIC)
    assert machine.current_step == DialogueStep.ASKING_ABOUT_TOPIC
    assert machine.revision == expected_repaired_rev + 1
    assert session_state[STATE_DIALOGUE_REV] == expected_repaired_rev + 1


def test_adk_state_integration():
    """Verify that DialogueStateMachine writes to ADK State and populates state_delta."""
    adk_state = State({}, {})
    machine = DialogueStateMachine(session_state=adk_state)
    assert adk_state._delta[STATE_DIALOGUE_STEP] == "LISTENING"

    machine.transition_to(
        DialogueStep.EXTRACTING, draft_record={"notes": "ADK test"}
    )
    assert adk_state._delta[STATE_DIALOGUE_STEP] == "EXTRACTING"
    assert adk_state._delta[STATE_DRAFT_RECORD] == {"notes": "ADK test"}


# ===========================================================================
# 4. Process Restart, Serialization & Resumption Tests (AC-3, AC-4)
# ===========================================================================


@pytest.mark.parametrize("step", list(DialogueStep))
def test_resume_after_process_restart_with_json_boundary(step: DialogueStep):
    """AC-3: Process restart resumes at the same step with the same draft across JSON boundary."""
    draft = {
        "visit_id": f"VISIT-{step.value}",
        "step_created": step.value,
        "timestamp": 123456789,
    }
    saved_session_state: dict[str, Any] = {
        STATE_DIALOGUE_STEP: step.value,
        STATE_DRAFT_RECORD: draft,
    }

    serialized_json = json.dumps(saved_session_state)
    rehydrated_state = json.loads(serialized_json)

    resumed_machine = DialogueStateMachine.load_from_session_state(
        rehydrated_state
    )

    assert resumed_machine.current_step == step
    assert resumed_machine.draft_record == draft
    assert resumed_machine.allowed_next_steps == EXPECTED_TRANSITIONS[step]


def test_resume_at_saving_or_reading_back_without_draft_falls_back(
    caplog: pytest.LogCaptureFixture,
):
    """Verify that resuming at SAVING, WAITING_FOR_YES, or READING_BACK without a draft falls back to LISTENING."""
    for step in STEPS_REQUIRING_DRAFT:
        # Case A: draft_record is None; outcome committed must be cleared on fallback
        state_none: dict[str, Any] = {
            STATE_DIALOGUE_STEP: step.value,
            STATE_DRAFT_RECORD: None,
            STATE_DIALOGUE_OUTCOME: "committed",
        }
        caplog.clear()
        with caplog.at_level(logging.ERROR):
            m_none = DialogueStateMachine.load_from_session_state(state_none)
        assert m_none.current_step == DialogueStep.LISTENING
        assert m_none.dialogue_outcome is None
        assert state_none[STATE_DIALOGUE_STEP] == "LISTENING"
        assert state_none[STATE_DIALOGUE_OUTCOME] is None
        assert any(
            "requires a non-empty draft_record" in r.message
            for r in caplog.records
        )

        # Case B: draft_record is empty dict {}
        state_empty: dict[str, Any] = {
            STATE_DIALOGUE_STEP: step.value,
            STATE_DRAFT_RECORD: {},
            STATE_DIALOGUE_OUTCOME: "committed",
        }
        caplog.clear()
        with caplog.at_level(logging.ERROR):
            m_empty = DialogueStateMachine.load_from_session_state(state_empty)
        assert m_empty.current_step == DialogueStep.LISTENING
        assert m_empty.dialogue_outcome is None
        assert state_empty[STATE_DIALOGUE_STEP] == "LISTENING"
        assert state_empty[STATE_DIALOGUE_OUTCOME] is None


def test_resume_with_corrupted_dialogue_step(caplog: pytest.LogCaptureFixture):
    """Verify that an unknown or non-string step falls back to LISTENING and repairs state."""
    for bad_step in ["UNKNOWN_STEP", None, 42, []]:
        session_state: dict[str, Any] = {
            STATE_DIALOGUE_STEP: bad_step,
            STATE_DRAFT_RECORD: {"account_id": "ACC-KEEP"},
        }
        caplog.clear()
        with caplog.at_level(logging.ERROR):
            machine = DialogueStateMachine.load_from_session_state(
                session_state
            )

        assert machine.current_step == DialogueStep.LISTENING
        assert machine.draft_record == {"account_id": "ACC-KEEP"}
        assert session_state[STATE_DIALOGUE_STEP] == "LISTENING"
        assert any(
            "Unknown or invalid dialogue step" in r.message
            for r in caplog.records
            if r.levelno >= logging.ERROR
        )


def test_resume_at_done_with_invalid_outcome_clears_to_none(
    caplog: pytest.LogCaptureFixture,
):
    """Verify that resuming at DONE with invalid outcome resets outcome to None and repairs state."""
    for bad_outcome in ["garbage", 42, {}]:
        session_state: dict[str, Any] = {
            STATE_DIALOGUE_STEP: DialogueStep.DONE.value,
            STATE_DIALOGUE_OUTCOME: bad_outcome,
        }
        caplog.clear()
        with caplog.at_level(logging.ERROR):
            machine = DialogueStateMachine.load_from_session_state(
                session_state
            )
        assert machine.current_step == DialogueStep.DONE
        assert machine.dialogue_outcome is None
        assert session_state[STATE_DIALOGUE_OUTCOME] is None

    # Spurious outcome on active step
    active_state: dict[str, Any] = {
        STATE_DIALOGUE_STEP: DialogueStep.EXTRACTING.value,
        STATE_DRAFT_RECORD: {"account_id": "ACC-1"},
        STATE_DIALOGUE_OUTCOME: "committed",
    }
    caplog.clear()
    with caplog.at_level(logging.WARNING):
        m_active = DialogueStateMachine.load_from_session_state(active_state)
    assert m_active.current_step == DialogueStep.EXTRACTING
    assert m_active.dialogue_outcome is None
    assert active_state[STATE_DIALOGUE_OUTCOME] is None


def test_resume_with_draft_present_but_no_step():
    """Verify that a session state with draft_record but no dialogue_step preserves the draft."""
    session_state: dict[str, Any] = {
        STATE_DRAFT_RECORD: {"account_id": "ACC-PRESERVED"}
    }
    machine = DialogueStateMachine.load_from_session_state(session_state)
    assert machine.current_step == DialogueStep.LISTENING
    assert machine.draft_record == {"account_id": "ACC-PRESERVED"}
    assert session_state[STATE_DIALOGUE_STEP] == "LISTENING"


def test_resume_with_corrupted_draft_record_safe_logging(
    caplog: pytest.LogCaptureFixture,
):
    """Verify that corrupted draft falls back to None, repairs state, and never logs raw PII."""
    secret_pii = (
        '{"patient_ssn": "000-12-3456", "phone": "555-0199", "notes": "VIP"}'
    )
    session_state: dict[str, Any] = {
        STATE_DIALOGUE_STEP: "LISTENING",
        STATE_DRAFT_RECORD: secret_pii,
    }
    caplog.clear()
    with caplog.at_level(logging.ERROR):
        machine = DialogueStateMachine.load_from_session_state(session_state)

    assert machine.current_step == DialogueStep.LISTENING
    assert machine.draft_record is None
    assert session_state[STATE_DRAFT_RECORD] is None

    error_messages = [r.message for r in caplog.records]
    assert any(
        "Corrupted draft_record (type=str" in msg for msg in error_messages
    )
    # Ensure raw PII is strictly excluded from logs
    assert not any("000-12-3456" in msg for msg in error_messages)
    assert not any("555-0199" in msg for msg in error_messages)


# ===========================================================================
# 5. Safety Invariants & Boundary Guards
# ===========================================================================


def test_empty_dict_draft_cannot_enter_reading_back_or_saving():
    """Verify that empty dict {} draft cannot enter READING_BACK or SAVING."""
    state = {
        STATE_DIALOGUE_STEP: DialogueStep.EXTRACTING.value,
        STATE_DRAFT_RECORD: {},
    }
    machine = DialogueStateMachine.load_from_session_state(state)
    assert DialogueStep.READING_BACK not in machine.allowed_next_steps

    with pytest.raises(InvalidStepTransitionError):
        machine.transition_to(DialogueStep.READING_BACK)


def test_saving_guard_consistency_in_allowed_next_steps():
    """Verify that SAVING is omitted from allowed_next_steps when draft is None."""
    session_state: dict[str, Any] = {
        STATE_DIALOGUE_STEP: DialogueStep.WAITING_FOR_YES.value,
        STATE_DRAFT_RECORD: None,
    }
    machine = DialogueStateMachine.load_from_session_state(session_state)

    # SAVING must not be present in allowed_next_steps when draft_record is None
    assert DialogueStep.SAVING not in machine.allowed_next_steps

    with pytest.raises(InvalidStepTransitionError) as exc_info:
        machine.transition_to(DialogueStep.SAVING)

    # SAVING must not appear in the allowed next steps message
    assert "SAVING" not in str(exc_info.value.allowed)


def test_saving_reachable_only_from_waiting_for_yes():
    """Verify that SAVING cannot be reached from any step other than WAITING_FOR_YES."""
    draft = {"account_id": "ACC-SAVE-TEST", "notes": "Draft for test"}
    for step in DialogueStep:
        machine = DialogueStateMachine.load_from_session_state(
            {STATE_DIALOGUE_STEP: step.value, STATE_DRAFT_RECORD: draft}
        )
        if step == DialogueStep.WAITING_FOR_YES:
            assert machine.can_transition_to(DialogueStep.SAVING) is True
            machine.transition_to(DialogueStep.SAVING)
            assert machine.current_step == DialogueStep.SAVING
        else:
            assert machine.can_transition_to(DialogueStep.SAVING) is False
            with pytest.raises(InvalidStepTransitionError):
                machine.transition_to(DialogueStep.SAVING)
            assert machine.current_step == step


def test_cancellation_and_barge_in_paths():
    """Verify barge-in (back to EXTRACTING) and cancellation paths (to DONE)."""
    # 1. Rep barges in during READING_BACK -> transition back to EXTRACTING
    m = DialogueStateMachine()
    m.transition_to(
        DialogueStep.EXTRACTING, draft_record={"notes": "first draft"}
    )
    m.transition_to(DialogueStep.READING_BACK)
    assert m.current_step == DialogueStep.READING_BACK

    # Barge-in transition back to EXTRACTING with updated draft
    m.transition_to(
        DialogueStep.EXTRACTING,
        draft_record={"notes": "corrected draft after barge-in"},
    )
    assert m.current_step == DialogueStep.EXTRACTING
    assert m.draft_record == {"notes": "corrected draft after barge-in"}

    # 2. Cancellation from WAITING_FOR_YES
    m.transition_to(DialogueStep.READING_BACK)
    m.transition_to(DialogueStep.WAITING_FOR_YES)
    m.transition_to(DialogueStep.DONE, outcome=DialogueOutcome.CANCELLED)
    assert m.current_step == DialogueStep.DONE
    assert m.dialogue_outcome == "cancelled"


def test_dialogue_outcome_distinguishes_committed_cancelled_and_abandoned():
    """Verify that DONE correctly distinguishes committed, cancelled, and abandoned outcomes."""
    # 1. Successful commit records 'committed'
    state_commit: dict[str, Any] = {
        STATE_DIALOGUE_STEP: DialogueStep.SAVING.value,
        STATE_DRAFT_RECORD: {"account_id": "ACC-COMMIT"},
    }
    m_commit = DialogueStateMachine.load_from_session_state(state_commit)
    m_commit.transition_to(DialogueStep.DONE)
    assert m_commit.dialogue_outcome == DialogueOutcome.COMMITTED.value
    assert state_commit[STATE_DIALOGUE_OUTCOME] == "committed"

    # Verifies JSON round-trip
    reloaded_commit = json.loads(json.dumps(state_commit))
    resumed_commit = DialogueStateMachine.load_from_session_state(
        reloaded_commit
    )
    assert resumed_commit.dialogue_outcome == "committed"

    # 2. Explicit cancellation records 'cancelled'
    state_cancel: dict[str, Any] = {
        STATE_DIALOGUE_STEP: DialogueStep.WAITING_FOR_YES.value,
        STATE_DRAFT_RECORD: {"account_id": "ACC-CANCEL"},
    }
    m_cancel = DialogueStateMachine.load_from_session_state(state_cancel)
    m_cancel.transition_to(DialogueStep.DONE, outcome=DialogueOutcome.CANCELLED)
    assert m_cancel.dialogue_outcome == DialogueOutcome.CANCELLED.value
    assert state_cancel[STATE_DIALOGUE_OUTCOME] == "cancelled"

    reloaded_cancel = json.loads(json.dumps(state_cancel))
    resumed_cancel = DialogueStateMachine.load_from_session_state(
        reloaded_cancel
    )
    assert resumed_cancel.dialogue_outcome == "cancelled"

    # 3. Reminder watchdog timeout records 'abandoned'
    state_abandon: dict[str, Any] = {
        STATE_DIALOGUE_STEP: DialogueStep.WAITING_FOR_YES.value,
        STATE_DRAFT_RECORD: {"account_id": "ACC-ABANDON"},
    }
    m_abandon = DialogueStateMachine.load_from_session_state(state_abandon)
    m_abandon.transition_to(
        DialogueStep.DONE, outcome=DialogueOutcome.ABANDONED
    )
    assert m_abandon.dialogue_outcome == DialogueOutcome.ABANDONED.value
    assert state_abandon[STATE_DIALOGUE_OUTCOME] == "abandoned"

    reloaded_abandon = json.loads(json.dumps(state_abandon))
    resumed_abandon = DialogueStateMachine.load_from_session_state(
        reloaded_abandon
    )
    assert resumed_abandon.dialogue_outcome == "abandoned"


def test_done_outcome_refusals():
    """Verify outcome validation rules when entering DONE and non-DONE steps."""
    # 1. Non-DONE target with outcome parameter raises InvalidOutcomeError
    m = DialogueStateMachine()
    with pytest.raises(InvalidOutcomeError):
        m.transition_to(
            DialogueStep.EXTRACTING, outcome=DialogueOutcome.CANCELLED
        )

    # 2. Transitioning to DONE from SAVING with CANCELLED or ABANDONED raises InvalidOutcomeError
    m_saving = DialogueStateMachine.load_from_session_state(
        {
            STATE_DIALOGUE_STEP: DialogueStep.SAVING.value,
            STATE_DRAFT_RECORD: {"a": 1},
        }
    )
    with pytest.raises(InvalidOutcomeError):
        m_saving.transition_to(
            DialogueStep.DONE, outcome=DialogueOutcome.CANCELLED
        )

    with pytest.raises(InvalidOutcomeError):
        m_saving.transition_to(
            DialogueStep.DONE, outcome=DialogueOutcome.ABANDONED
        )

    # 3. Transitioning to DONE from non-SAVING steps with COMMITTED raises InvalidOutcomeError
    for step in [
        DialogueStep.LISTENING,
        DialogueStep.EXTRACTING,
        DialogueStep.ASKING_ABOUT_TOPIC,
        DialogueStep.READING_BACK,
        DialogueStep.WAITING_FOR_YES,
    ]:
        m_step = DialogueStateMachine.load_from_session_state(
            {STATE_DIALOGUE_STEP: step.value, STATE_DRAFT_RECORD: {"a": 1}}
        )
        with pytest.raises(InvalidOutcomeError) as exc_info:
            m_step.transition_to(
                DialogueStep.DONE, outcome=DialogueOutcome.COMMITTED
            )
        assert (
            "Outcome 'committed' is only valid when transitioning to DONE from SAVING"
            in str(exc_info.value)
        )

    # 4. Exiting non-SAVING to DONE without outcome raises InvalidOutcomeError
    m_err = DialogueStateMachine()
    with pytest.raises(InvalidOutcomeError) as exc:
        m_err.transition_to(DialogueStep.DONE)
    assert "requires an explicit outcome" in str(exc.value)

    # 5. Invalid outcome string raises InvalidOutcomeError
    with pytest.raises(InvalidOutcomeError):
        m_err.transition_to(DialogueStep.DONE, outcome="unknown_outcome")


def test_reset_strictly_returns_to_listening_with_no_draft():
    """Verify reset() returns to LISTENING and clears draft from active steps."""
    session_state: dict[str, Any] = {
        STATE_DIALOGUE_STEP: DialogueStep.WAITING_FOR_YES.value,
        STATE_DRAFT_RECORD: {"data": 1},
    }
    machine = DialogueStateMachine.load_from_session_state(session_state)
    assert machine.current_step == DialogueStep.WAITING_FOR_YES

    machine.reset()
    assert machine.current_step == DialogueStep.LISTENING
    assert machine.draft_record is None
    assert session_state[STATE_DIALOGUE_STEP] == "LISTENING"
    assert session_state[STATE_DRAFT_RECORD] is None


def test_reset_rejected_while_in_done():
    """Verify reset() is refused while in DONE to preserve single-commit-per-session invariant."""
    state = {
        STATE_DIALOGUE_STEP: DialogueStep.DONE.value,
        STATE_DRAFT_RECORD: {"notes": "done notes"},
        STATE_DIALOGUE_OUTCOME: DialogueOutcome.COMMITTED.value,
    }
    m = DialogueStateMachine.load_from_session_state(state)
    assert m.current_step == DialogueStep.DONE

    with pytest.raises(ResetNotAllowedError) as exc_info:
        m.reset()
    assert "Cannot reset dialogue state machine while in DONE step" in str(
        exc_info.value
    )
    assert isinstance(exc_info.value, DialogueStateError)
    assert isinstance(exc_info.value, RuntimeError)
    assert m.current_step == DialogueStep.DONE
    assert m.dialogue_outcome == "committed"


def test_reset_rejected_while_in_saving():
    """Verify reset() is refused while in SAVING to protect in-flight commit state."""
    session_state: dict[str, Any] = {
        STATE_DIALOGUE_STEP: DialogueStep.SAVING.value,
        STATE_DRAFT_RECORD: {"account_id": "ACC-SAVE"},
    }
    machine = DialogueStateMachine.load_from_session_state(session_state)
    with pytest.raises(ResetNotAllowedError) as exc_info:
        machine.reset()

    assert "Cannot reset dialogue state machine while in SAVING step" in str(
        exc_info.value
    )
    assert isinstance(exc_info.value, DialogueStateError)
    assert isinstance(exc_info.value, RuntimeError)
    assert machine.current_step == DialogueStep.SAVING
    assert machine.draft_record == {"account_id": "ACC-SAVE"}


# ===========================================================================
# 6. Restored Scenarios: Retry, Full Correction Cycle, & Multi-Turn Lifecycle
# ===========================================================================


def test_saving_retry_retains_draft_without_arguments():
    """Verify that SAVING -> WAITING_FOR_YES without arguments keeps draft intact for retry."""
    initial_draft = {"account_id": "ACC-RETRY", "notes": "Preserve for retry"}
    session_state: dict[str, Any] = {
        STATE_DIALOGUE_STEP: DialogueStep.SAVING.value,
        STATE_DRAFT_RECORD: initial_draft,
    }
    machine = DialogueStateMachine.load_from_session_state(session_state)

    # Downstream CRM failure; rollback to WAITING_FOR_YES without arguments
    machine.transition_to(DialogueStep.WAITING_FOR_YES)
    assert machine.current_step == DialogueStep.WAITING_FOR_YES
    assert machine.draft_record == initial_draft
    assert session_state[STATE_DRAFT_RECORD] == initial_draft


def test_full_correction_cycle():
    """Verify the full correction cycle loop before saving:
    LISTENING -> EXTRACTING -> READING_BACK -> WAITING_FOR_YES -> EXTRACTING (correction) -> READING_BACK -> WAITING_FOR_YES -> SAVING -> DONE
    """
    session_state: dict[str, Any] = {}
    machine = DialogueStateMachine(session_state=session_state)

    # 1. Dictation finished
    machine.transition_to(
        DialogueStep.EXTRACTING,
        draft_record={"account_id": "ACC-100", "qty": 10},
    )
    assert machine.current_step == DialogueStep.EXTRACTING

    # 2. Read back to rep
    machine.transition_to(DialogueStep.READING_BACK)
    assert machine.current_step == DialogueStep.READING_BACK

    # 3. Wait for confirmation
    machine.transition_to(DialogueStep.WAITING_FOR_YES)
    assert machine.current_step == DialogueStep.WAITING_FOR_YES

    # 4. Rep corrects notes -> loops back in-place to EXTRACTING with new draft
    machine.transition_to(
        DialogueStep.EXTRACTING,
        draft_record={
            "account_id": "ACC-100",
            "qty": 20,
            "correction_applied": True,
        },
    )
    assert machine.current_step == DialogueStep.EXTRACTING
    assert machine.draft_record == {
        "account_id": "ACC-100",
        "qty": 20,
        "correction_applied": True,
    }

    # 5. Read back corrected notes
    machine.transition_to(DialogueStep.READING_BACK)
    assert machine.current_step == DialogueStep.READING_BACK

    # 6. Awaiting confirmation of corrected notes
    machine.transition_to(DialogueStep.WAITING_FOR_YES)
    assert machine.current_step == DialogueStep.WAITING_FOR_YES

    # 7. Rep confirms: commit to CRM
    machine.transition_to(DialogueStep.SAVING)
    assert machine.current_step == DialogueStep.SAVING
    assert machine.draft_record == {
        "account_id": "ACC-100",
        "qty": 20,
        "correction_applied": True,
    }

    # 8. Commit succeeded
    machine.transition_to(DialogueStep.DONE)
    assert machine.current_step == DialogueStep.DONE
    assert machine.dialogue_outcome == "committed"
    assert session_state[STATE_DIALOGUE_STEP] == "DONE"
    assert session_state[STATE_DIALOGUE_OUTCOME] == "committed"


def test_multi_turn_lifecycle_across_restarts_with_json_boundary():
    """Verify full multi-turn dictation workflow with restarts across JSON boundary at every step."""
    # Step 1: Initialize at LISTENING and transition to EXTRACTING
    state_0: dict[str, Any] = {}
    m1 = DialogueStateMachine(session_state=state_0)
    m1.transition_to(
        DialogueStep.EXTRACTING,
        draft_record={"account_id": "ACC-LIFECYCLE"},
    )

    # Simulate restart
    state_json_1 = json.dumps(state_0)
    state_reloaded_1 = json.loads(state_json_1)

    # Step 2: Resume at EXTRACTING
    m2 = DialogueStateMachine.load_from_session_state(state_reloaded_1)
    assert m2.current_step == DialogueStep.EXTRACTING
    assert m2.draft_record == {"account_id": "ACC-LIFECYCLE"}
    m2.transition_to(DialogueStep.READING_BACK)

    # Simulate restart
    state_json_2 = json.dumps(state_reloaded_1)
    state_reloaded_2 = json.loads(state_json_2)

    # Step 3: Resume at READING_BACK
    m3 = DialogueStateMachine.load_from_session_state(state_reloaded_2)
    assert m3.current_step == DialogueStep.READING_BACK
    assert m3.draft_record == {"account_id": "ACC-LIFECYCLE"}
    m3.transition_to(DialogueStep.WAITING_FOR_YES)

    # Simulate restart
    state_json_3 = json.dumps(state_reloaded_2)
    state_reloaded_3 = json.loads(state_json_3)

    # Step 4: Resume at WAITING_FOR_YES
    m4 = DialogueStateMachine.load_from_session_state(state_reloaded_3)
    assert m4.current_step == DialogueStep.WAITING_FOR_YES
    m4.transition_to(DialogueStep.SAVING)

    # Simulate restart during commit
    state_json_4 = json.dumps(state_reloaded_3)
    state_reloaded_4 = json.loads(state_json_4)

    # Step 5: Resume at SAVING -> idempotent retry or completion
    m5 = DialogueStateMachine.load_from_session_state(state_reloaded_4)
    assert m5.current_step == DialogueStep.SAVING
    assert m5.draft_record == {"account_id": "ACC-LIFECYCLE"}
    m5.transition_to(DialogueStep.DONE)
    assert m5.current_step == DialogueStep.DONE
    assert m5.dialogue_outcome == "committed"
