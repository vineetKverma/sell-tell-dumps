"""Dialogue step machine and session state persistence for voice notes.

AIML-3011: Replace model-driven save flow with deterministic dialogue steps
kept in Agent Engine session state:
    LISTENING -> EXTRACTING -> ASKING_ABOUT_TOPIC -> READING_BACK
              -> WAITING_FOR_YES -> SAVING -> DONE

Persistence Architecture and Constraints:
- In this repository, session state persistence across Cloud Run process
  restarts operates exclusively through `ToolContext.state` (backed by
  Google Cloud ADK and Vertex AI Session Service).
- Mutating raw `Session.state` dictionaries outside ADK's event-append path
  does not propagate. `NonBlockingVertexAiSessionService` writes
  `event.actions.state_delta`, which `State.__setitem__` populates.
- Persistence is an asynchronous, fire-and-forget background task. State
  is eventually consistent; a sudden SIGTERM before `flush()` can drop the
  tail of unpersisted events.
- Resuming sessions:
  `DialogueStateMachine(session_state=...)` and
  `DialogueStateMachine.load_from_session_state(session_state)` inspect
  `session_state["dialogue_step"]`. If present, the state machine rehydrates
  from the persisted step and draft. If absent, it initializes to `LISTENING`.
- Scoped lifecycle & Concurrency:
  `DialogueStateMachine` instances MUST be strictly scoped to a single tool
  invocation or event loop turn and never held as long-lived instances across
  yields. Per-call scoping is the primary concurrency guarantee in ADK.
  As an in-depth defensive safeguard, bound session states track a `dialogue_rev`
  monotonic revision counter and current step; mutations detect stale instances
  (preventing ABA transitions, concurrent draft overwrites, and state delta
  conflicts) and raise `StaleDialogueStateError`.
  Note on ADK State delta shadowing: `dialogue_rev` catches stale instances
  that have not yet written through their own `State`. Because ADK `State.__getitem__`
  reads its local `_delta` before shared storage, an instance whose local delta
  already recorded a write cannot detect a sibling's subsequent write to shared
  storage. Strict per-call machine scoping remains the actual operational guarantee.
- TODO(AIML-3013): Reconciling `draft_record` with `staged_record`:
  In development, `tools.py` uses `staged_record` and `SupersededRecordError`.
  Under AIML-3013, we need to decide whether `draft_record` in session state
  completely replaces `staged_record` or feeds into it during the SAVING step.
  Corrections loop back in-place from `WAITING_FOR_YES` (or barge-in from
  `READING_BACK`) to `EXTRACTING`, updating `draft_record` directly in session
  state.
- Resuming at SAVING & Reset Guards:
  If a process terminates mid-commit at step SAVING, the outcome is unknown.
  On resumption, the orchestrator must route through the commit idempotent-
  retry check (e.g. checking if the visit record was already committed)
  before either completing to DONE or falling back to WAITING_FOR_YES.
  `reset()` is strictly disallowed in `SAVING` (to protect in-flight or retrying
  commit operations) and in `DONE` (because `DONE` is terminal; starting a new
  dictation requires a fresh session container to preserve the one-commit-per-
  session invariant of `notes_workflow`).
- Terminal DONE State and Dialogue Outcome:
  To distinguish successful commits from cancellations or abandonments,
  `DialogueStateMachine` requires an explicit `DialogueOutcome` when
  transitioning into `DONE`.
  - SAVING -> DONE: records `COMMITTED` exclusively.
  - Multi-cause exit edges (e.g. WAITING_FOR_YES -> DONE, EXTRACTING -> DONE):
    map to `CANCELLED` when the sales rep explicitly cancels ("never mind",
    "stop"), or to `ABANDONED` when session watchdog / silence reminder
    timeouts expire or caller disconnects abruptly.
  - In an abandoned session, keeping the draft record in session state is
    intentional for auditing, post-call analytics, or recovery.
"""

from __future__ import annotations

import copy
import json
import logging
from collections.abc import Mapping, MutableMapping
from enum import Enum
from types import MappingProxyType
from typing import Any

logger = logging.getLogger(__name__)

# Session state keys for Agent Engine persistence
STATE_DIALOGUE_STEP = "dialogue_step"
STATE_DRAFT_RECORD = "draft_record"
STATE_DIALOGUE_OUTCOME = "dialogue_outcome"
STATE_DIALOGUE_REV = "dialogue_rev"

# Sentinel used to distinguish explicit draft clearing from omitted argument
_UNSET: Any = object()


class DialogueStep(str, Enum):
    """Dialogue steps in the post-call dictation workflow.

    Flow:
        LISTENING -> EXTRACTING -> ASKING_ABOUT_TOPIC -> READING_BACK
                  -> WAITING_FOR_YES -> SAVING -> DONE
    """

    LISTENING = "LISTENING"
    EXTRACTING = "EXTRACTING"
    ASKING_ABOUT_TOPIC = "ASKING_ABOUT_TOPIC"
    READING_BACK = "READING_BACK"
    WAITING_FOR_YES = "WAITING_FOR_YES"
    SAVING = "SAVING"
    DONE = "DONE"

    def __str__(self) -> str:
        return self.value


class DialogueOutcome(str, Enum):
    """Outcome status when reaching terminal DONE step."""

    COMMITTED = "committed"
    CANCELLED = "cancelled"
    ABANDONED = "abandoned"

    def __str__(self) -> str:
        return self.value


# Strict transition invariants:
# - LISTENING: rep is dictating notes.
#     -> EXTRACTING (when dictation finishes / dictation_done() fires)
#     -> DONE (rep cancels or hangs up immediately)
# - EXTRACTING: runs structured transcript extraction.
#     -> ASKING_ABOUT_TOPIC (unmentioned planned topic needs clarification)
#     -> READING_BACK (all planned topics addressed; ready for confirmation)
#     -> LISTENING (rep requests re-dictation or dictation was empty)
#     -> DONE (rep abandons / disconnects during extraction)
# - ASKING_ABOUT_TOPIC: agent asks question about an unmentioned topic.
#     -> EXTRACTING (rep provides details; re-extract to incorporate)
#     -> READING_BACK (rep skips topic or moves to summary readback)
#     -> DONE (rep explicitly cancels / abandons conversation)
# - READING_BACK: agent reads back visit notes summary to rep.
#     -> WAITING_FOR_YES (readback audio completes; awaiting confirmation)
#     -> EXTRACTING (barge-in correction interrupts spoken readback)
#     -> DONE (rep disconnects or cancels during readback)
# - WAITING_FOR_YES: agent is awaiting confirmation of the readback.
#     -> SAVING (rep confirms with "yes"; SAVING only reachable from here)
#     -> EXTRACTING (rep provides correction; forces new extraction cycle)
#     -> ASKING_ABOUT_TOPIC (rep redirects to skipped or clarifying topic)
#     -> DONE (rep cancels or reminder timeout expires)
# - SAVING: agent commits draft record to CRM/PubSub.
#     -> DONE (commit succeeded; dialogue complete)
#     -> WAITING_FOR_YES (commit failed after retries; notes kept for retry)
# - DONE: terminal state. No further moves allowed.
ALLOWED_TRANSITIONS: MappingProxyType[DialogueStep, frozenset[DialogueStep]] = (
    MappingProxyType(
        {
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
    )
)

# Steps that strictly require a non-empty draft record
STEPS_REQUIRING_DRAFT: frozenset[DialogueStep] = frozenset(
    {
        DialogueStep.READING_BACK,
        DialogueStep.WAITING_FOR_YES,
        DialogueStep.SAVING,
    }
)


def _coerce_step(val: Any) -> DialogueStep | None:
    """Safely coerce val to DialogueStep enum member; return None on failure."""
    try:
        return DialogueStep(val)
    except (ValueError, TypeError):
        return None


def _safe_draft_summary(draft: Any) -> str:
    """Return type and length of draft for safe logging without exposing PII."""
    draft_type = type(draft).__name__
    try:
        length = len(draft)
    except (TypeError, AttributeError):
        length = 0
    return f"type={draft_type}, len={length}"


class DialogueStateError(ValueError):
    """Base exception for all dialogue state machine errors."""


class InvalidStepTransitionError(DialogueStateError):
    """Raised when an invalid dialogue step transition is attempted."""

    def __init__(
        self,
        from_step: DialogueStep | str,
        to_step: DialogueStep | str,
        allowed: frozenset[DialogueStep] | set[DialogueStep] | None = None,
    ) -> None:
        self.from_step = from_step
        self.to_step = to_step
        self.allowed = allowed or frozenset()
        allowed_str = (
            ", ".join(
                sorted(
                    s.value if hasattr(s, "value") else str(s)
                    for s in self.allowed
                )
            )
            or "none (terminal state)"
        )
        from_str = repr(getattr(from_step, "value", str(from_step)))[:50]
        to_str = repr(getattr(to_step, "value", str(to_step)))[:50]
        super().__init__(
            f"Invalid dialogue step transition from {from_str} to {to_str}."
            f" Allowed next steps: [{allowed_str}]"
        )


class DraftLockedError(DialogueStateError):
    """Raised when draft mutation is attempted on locked dialogue steps."""


class StaleDialogueStateError(DialogueStateError):
    """Raised when a machine instance attempts a mutation on an externally modified session state."""


class InvalidOutcomeError(DialogueStateError):
    """Raised when an invalid outcome is specified or outcome rules are violated."""


class ResetNotAllowedError(DialogueStateError, RuntimeError):
    """Raised when reset() is attempted in a step that does not permit it (SAVING, DONE)."""


class DialogueStateMachine:
    """Deterministic dialogue step machine backed by Agent Engine session state.

    Flow:
        LISTENING -> EXTRACTING -> ASKING_ABOUT_TOPIC -> READING_BACK
                  -> WAITING_FOR_YES -> SAVING -> DONE

    The current step and the draft record are kept in the session state mapping
    (e.g., ADK ToolContext.state, backed by VertexAiSessionService), so a
    restarted process resumes the conversation exactly where it was.
    """

    def __init__(
        self,
        session_state: MutableMapping[str, Any] | None = None,
    ) -> None:
        self._session_state: MutableMapping[str, Any] | None = session_state
        self._dialogue_outcome: str | None = None
        self._revision: int = 0
        self._current_step: DialogueStep = DialogueStep.LISTENING
        self._draft_record: dict[str, Any] | None = None

        if session_state is not None:
            self._load_from_session_mapping(session_state)

    def _resolve_resumed_step(
        self, raw_step: Any, session_state: MutableMapping[str, Any]
    ) -> DialogueStep:
        """Coerce raw step, falling back to LISTENING if invalid or unrecognized."""
        coerced = _coerce_step(raw_step)
        if coerced is None:
            raw_step_repr = repr(raw_step)[:50]
            logger.error(
                "Unknown or invalid dialogue step %s in session state;"
                " falling back to LISTENING",
                raw_step_repr,
            )
            session_state[STATE_DIALOGUE_STEP] = DialogueStep.LISTENING.value
            return DialogueStep.LISTENING
        return coerced

    def _load_draft_record(
        self, raw_draft: Any, session_state: MutableMapping[str, Any]
    ) -> dict[str, Any] | None:
        """Normalize draft from session state, falling back to None on corruption."""
        try:
            return self._normalize_draft(raw_draft)
        except TypeError:
            logger.error(
                "Corrupted draft_record (%s) in session state;"
                " falling back to None",
                _safe_draft_summary(raw_draft),
            )
            session_state[STATE_DRAFT_RECORD] = None
            return None

    def _validate_resumed_outcome(
        self, raw_outcome: Any, session_state: MutableMapping[str, Any]
    ) -> str | None:
        """Validate resumed outcome against step DONE, resetting invalid outcomes to None."""
        if self._current_step == DialogueStep.DONE:
            try:
                return (
                    DialogueOutcome(raw_outcome).value
                    if raw_outcome is not None
                    else None
                )
            except (ValueError, TypeError):
                raw_outcome_repr = repr(raw_outcome)[:50]
                logger.error(
                    "Invalid dialogue_outcome %s in session state for step DONE;"
                    " resetting to None",
                    raw_outcome_repr,
                )
                session_state[STATE_DIALOGUE_OUTCOME] = None
                return None

        if raw_outcome is not None:
            raw_outcome_repr = repr(raw_outcome)[:50]
            logger.warning(
                "Spurious dialogue_outcome %s in session state for non-terminal"
                " step %s; clearing to None",
                raw_outcome_repr,
                self._current_step.value,
            )
            session_state[STATE_DIALOGUE_OUTCOME] = None
        return None

    def _load_from_session_mapping(
        self, session_state: MutableMapping[str, Any]
    ) -> None:
        """Initialize or restore machine attributes from bound session state mapping."""
        raw_rev = session_state.get(STATE_DIALOGUE_REV)
        try:
            if isinstance(raw_rev, bool):
                raise TypeError("dialogue_rev cannot be boolean")
            self._revision = int(raw_rev) if raw_rev is not None else 0
        except (TypeError, ValueError, OverflowError):
            self._revision = 0

        # Repair session state if raw_rev is not strictly matching self._revision
        # (e.g. was str "5", float, invalid string, boolean, inf, or absent).
        if type(raw_rev) is not int or raw_rev != self._revision:
            if raw_rev is not None:
                raw_rev_repr = repr(raw_rev)[:50]
                logger.warning(
                    "Repaired corrupted/non-integer dialogue_rev %s in session state to %d",
                    raw_rev_repr,
                    self._revision,
                )
            session_state[STATE_DIALOGUE_REV] = self._revision

        if STATE_DIALOGUE_STEP in session_state:
            self._current_step = self._resolve_resumed_step(
                session_state[STATE_DIALOGUE_STEP], session_state
            )
            self._draft_record = self._load_draft_record(
                session_state.get(STATE_DRAFT_RECORD), session_state
            )

            # Invariant: READING_BACK, WAITING_FOR_YES, and SAVING require a non-empty draft
            if (
                self._current_step in STEPS_REQUIRING_DRAFT
                and not self._draft_record
            ):
                logger.error(
                    "Step %s in session state requires a non-empty draft_record;"
                    " falling back to LISTENING",
                    self._current_step.value,
                )
                self._current_step = DialogueStep.LISTENING
                session_state[STATE_DIALOGUE_STEP] = (
                    DialogueStep.LISTENING.value
                )
                session_state[STATE_DRAFT_RECORD] = None

            self._dialogue_outcome = self._validate_resumed_outcome(
                session_state.get(STATE_DIALOGUE_OUTCOME), session_state
            )

            logger.info(
                "DialogueStateMachine resumed from session state at"
                " step=%s (draft_present=%s, outcome=%s, rev=%s)",
                self._current_step.value,
                bool(self._draft_record),
                self._dialogue_outcome,
                self._revision,
            )
        else:
            self._current_step = DialogueStep.LISTENING
            if STATE_DRAFT_RECORD in session_state:
                self._draft_record = self._load_draft_record(
                    session_state[STATE_DRAFT_RECORD], session_state
                )
            else:
                self._draft_record = None
            self._dialogue_outcome = None
            self._persist_to_session_state()

    @staticmethod
    def _normalize_draft(draft: Any) -> dict[str, Any] | None:
        """Normalize draft record to a JSON-clean dict.

        Ensures Pydantic models and Mappings serialize cleanly to strict JSON
        without non-serializable objects (such as datetime.date, Decimal, or set)
        or non-compliant floats (NaN, Infinity), and normalizes nested sequences
        (tuples to lists). Raises TypeError if the content cannot be serialized to JSON.
        """
        if draft is None:
            return None
        if hasattr(draft, "model_dump"):
            dumped = draft.model_dump(mode="json")
            if not isinstance(dumped, dict):
                raise TypeError(
                    f"model_dump(mode='json') must return dict, got"
                    f" {type(dumped).__name__}"
                )
            try:
                json_str = json.dumps(dumped, allow_nan=False)
            except (TypeError, ValueError) as err:
                raise TypeError(
                    f"draft_record model contains non-JSON-compliant content: {err}"
                ) from err
            return json.loads(json_str)
        if isinstance(draft, Mapping):
            plain_dict = dict(draft)
            try:
                json_str = json.dumps(plain_dict, allow_nan=False)
            except (TypeError, ValueError) as err:
                raise TypeError(
                    f"draft_record Mapping contains non-JSON-serializable content: {err}"
                ) from err
            return json.loads(json_str)
        raise TypeError(
            f"draft_record must be a Mapping, Pydantic model, or None, got"
            f" {type(draft).__name__}"
        )

    def _check_concurrency(self) -> None:
        """Verify that bound session state matches in-memory revision and step."""
        if self._session_state is not None:
            if STATE_DIALOGUE_REV in self._session_state:
                persisted_rev = self._session_state[STATE_DIALOGUE_REV]
                if (
                    type(persisted_rev) is not int
                    or persisted_rev != self._revision
                ):
                    persisted_rev_repr = repr(persisted_rev)[:50]
                    raise StaleDialogueStateError(
                        f"Session state conflict: machine revision is {self._revision},"
                        f" but bound session state revision was externally updated to {persisted_rev_repr}."
                    )
            if STATE_DIALOGUE_STEP in self._session_state:
                persisted_step = self._session_state[STATE_DIALOGUE_STEP]
                if persisted_step != self._current_step.value:
                    persisted_step_repr = repr(str(persisted_step))[:50]
                    raise StaleDialogueStateError(
                        f"Session state conflict: machine step is {self._current_step.value},"
                        f" but bound session state was externally modified to {persisted_step_repr}."
                    )

    @property
    def current_step(self) -> DialogueStep:
        """The current dialogue step."""
        return self._current_step

    @property
    def draft_record(self) -> dict[str, Any] | None:
        """The current draft record (deep-copied to prevent aliasing)."""
        if self._draft_record is None:
            return None
        return copy.deepcopy(self._draft_record)

    @property
    def dialogue_outcome(self) -> str | None:
        """Terminal outcome if in step DONE ('committed', 'cancelled', or 'abandoned')."""
        return self._dialogue_outcome

    @property
    def revision(self) -> int:
        """The current in-memory revision counter."""
        return self._revision

    @property
    def session_state(self) -> MutableMapping[str, Any] | None:
        """The bound session state mapping."""
        return self._session_state

    @property
    def allowed_next_steps(self) -> frozenset[DialogueStep]:
        """Immutable set of allowed next steps from the current step."""
        base_allowed = ALLOWED_TRANSITIONS.get(self._current_step, frozenset())
        # Entering READING_BACK or SAVING strictly requires a non-empty draft
        if not self._draft_record:
            return base_allowed - (
                STEPS_REQUIRING_DRAFT - {DialogueStep.WAITING_FOR_YES}
            )
        return base_allowed

    def can_transition_to(self, target_step: Any) -> bool:
        """Check whether transition to target_step is allowed without raising."""
        coerced = _coerce_step(target_step)
        if coerced is None:
            return False
        return coerced in self.allowed_next_steps

    def _resolve_done_outcome(
        self, outcome: DialogueOutcome | str | None
    ) -> str:
        """Validate and resolve outcome for transition into DONE."""
        if self._current_step == DialogueStep.SAVING:
            if outcome is not None and outcome not in (
                DialogueOutcome.COMMITTED,
                DialogueOutcome.COMMITTED.value,
            ):
                outcome_repr = repr(outcome)[:50]
                raise InvalidOutcomeError(
                    f"Transitioning from SAVING to DONE must have outcome"
                    f" DialogueOutcome.COMMITTED, got {outcome_repr}"
                )
            return DialogueOutcome.COMMITTED.value

        if outcome is None:
            raise InvalidOutcomeError(
                f"Transitioning to DONE from {self._current_step.value} requires an explicit"
                f" outcome (DialogueOutcome.CANCELLED or DialogueOutcome.ABANDONED)."
            )
        try:
            outcome_enum = DialogueOutcome(outcome)
        except (ValueError, TypeError) as err:
            outcome_repr = repr(outcome)[:50]
            raise InvalidOutcomeError(
                f"Invalid outcome {outcome_repr} for DONE step. Must be a DialogueOutcome enum value."
            ) from err
        if outcome_enum == DialogueOutcome.COMMITTED:
            raise InvalidOutcomeError(
                f"Outcome 'committed' is only valid when transitioning to DONE from SAVING,"
                f" not from {self._current_step.value}."
            )
        return outcome_enum.value

    def transition_to(
        self,
        next_step: Any,
        draft_record: Any = _UNSET,
        outcome: DialogueOutcome | str | None = None,
    ) -> DialogueStep:
        """Transition to next_step, optionally updating/clearing draft record or setting outcome.

        Args:
            next_step: Target DialogueStep or valid string enum value.
            draft_record: Optional draft payload. May only be provided when
                transitioning into LISTENING or EXTRACTING.
            outcome: Required when transitioning to DONE from steps other than
                SAVING (e.g. DialogueOutcome.CANCELLED or DialogueOutcome.ABANDONED).

        Raises:
            StaleDialogueStateError: If bound session state was mutated externally.
            InvalidStepTransitionError: If next_step is unlisted or unrecognized.
            DraftLockedError: If draft_record is modified on transitions into steps
                other than LISTENING or EXTRACTING.
            InvalidOutcomeError: If outcome is missing, invalid, or passed to a non-DONE target.
        """
        resolved_step = _coerce_step(next_step)
        if resolved_step is None:
            target_repr = repr(next_step)[:50]
            logger.warning(
                "Refused invalid dialogue step transition: current_step=%s,"
                " unknown target_step=%s",
                self._current_step.value,
                target_repr,
            )
            raise InvalidStepTransitionError(
                from_step=self._current_step,
                to_step=str(next_step),
                allowed=self.allowed_next_steps,
            )

        # 1. Check concurrency with bound session state first
        self._check_concurrency()

        # 2. Validate graph transition rules
        if resolved_step not in self.allowed_next_steps:
            logger.warning(
                "Refused invalid dialogue step transition: cannot move from"
                " %s to %s. Allowed: %s",
                self._current_step.value,
                resolved_step.value,
                sorted(s.value for s in self.allowed_next_steps),
            )
            raise InvalidStepTransitionError(
                from_step=self._current_step,
                to_step=resolved_step,
                allowed=self.allowed_next_steps,
            )

        # 3. Check draft modification rules
        if draft_record is not _UNSET and resolved_step not in (
            DialogueStep.LISTENING,
            DialogueStep.EXTRACTING,
        ):
            raise DraftLockedError(
                f"Draft record cannot be modified when transitioning to"
                f" {resolved_step.value}. Draft changes are only permitted"
                f" when transitioning into LISTENING or EXTRACTING."
            )

        # 4. Validate outcome rules
        resolved_outcome: str | None = None
        if resolved_step != DialogueStep.DONE and outcome is not None:
            outcome_repr = repr(outcome)[:50]
            raise InvalidOutcomeError(
                f"Outcome can only be specified when transitioning to DONE, got {outcome_repr}"
            )
        if resolved_step == DialogueStep.DONE:
            resolved_outcome = self._resolve_done_outcome(outcome)

        candidate_draft = (
            self._normalize_draft(draft_record)
            if draft_record is not _UNSET
            else self._draft_record
        )

        prev_step = self._current_step
        self._current_step = resolved_step

        if draft_record is not _UNSET:
            self._draft_record = candidate_draft

        self._dialogue_outcome = resolved_outcome
        self._persist_to_session_state()

        logger.info(
            "Dialogue step transitioned: %s -> %s (draft_present=%s, outcome=%s, rev=%s)",
            prev_step.value,
            self._current_step.value,
            bool(self._draft_record),
            self._dialogue_outcome,
            self._revision,
        )
        return self._current_step

    def update_draft_record(self, draft_record: Any) -> None:
        """Update the draft record without changing the current step.

        Draft updates are only permitted while in LISTENING or EXTRACTING.
        Once the workflow enters READING_BACK, WAITING_FOR_YES, SAVING, or DONE,
        the draft is locked and cannot be mutated without transitioning back
        to EXTRACTING.

        Raises:
            StaleDialogueStateError: If bound session state was mutated externally.
            DraftLockedError: If called while not in LISTENING or EXTRACTING.
            TypeError: If draft_record is not a valid Mapping or Pydantic model.
        """
        self._check_concurrency()
        if self._current_step not in (
            DialogueStep.LISTENING,
            DialogueStep.EXTRACTING,
        ):
            raise DraftLockedError(
                f"Draft record cannot be updated while in step {self._current_step.value}."
                f" Draft updates are only permitted during LISTENING or EXTRACTING."
            )
        self._draft_record = self._normalize_draft(draft_record)
        self._persist_to_session_state()
        logger.info(
            "Draft record updated at step %s (draft_present=%s, rev=%s)",
            self._current_step.value,
            bool(self._draft_record),
            self._revision,
        )

    def _persist_to_session_state(self) -> None:
        """Write current step, draft record, outcome, and revision to session state."""
        self._revision += 1
        if self._session_state is not None:
            self._session_state[STATE_DIALOGUE_STEP] = self._current_step.value
            self._session_state[STATE_DRAFT_RECORD] = (
                copy.deepcopy(self._draft_record)
                if self._draft_record is not None
                else None
            )
            self._session_state[STATE_DIALOGUE_OUTCOME] = self._dialogue_outcome
            self._session_state[STATE_DIALOGUE_REV] = self._revision

    def reset(self) -> None:
        """Reset state machine strictly to LISTENING with draft_record=None.

        Resetting is only permitted during active, non-terminal draft preparation
        steps (LISTENING, EXTRACTING, ASKING_ABOUT_TOPIC, READING_BACK, WAITING_FOR_YES).
        It is strictly refused in SAVING (to protect in-flight commits) and in
        DONE (because DONE is a terminal state; starting a subsequent dictation requires
        a new session container to preserve the one-commit-per-session invariant).

        Mid-flow reset intent:
        Permitting reset() from ASKING_ABOUT_TOPIC, READING_BACK, and WAITING_FOR_YES
        is an intentional operator escape hatch (e.g. rep requests 'start over completely'
        or operator aborts dictation). It immediately resets the machine to LISTENING
        and discards any in-progress draft_record without recording a cancelled or
        abandoned dialogue_outcome in session state (unlike transitioning to DONE).

        Raises:
            StaleDialogueStateError: If bound session state was mutated externally.
            ResetNotAllowedError: If called while in SAVING or DONE.
        """
        self._check_concurrency()
        if self._current_step in (DialogueStep.SAVING, DialogueStep.DONE):
            raise ResetNotAllowedError(
                f"Cannot reset dialogue state machine while in {self._current_step.value} step."
            )
        self._current_step = DialogueStep.LISTENING
        self._draft_record = None
        self._dialogue_outcome = None
        self._persist_to_session_state()
        logger.info("DialogueStateMachine reset to LISTENING")

    @classmethod
    def load_from_session_state(
        cls,
        session_state: MutableMapping[str, Any],
    ) -> DialogueStateMachine:
        """Resume dialogue state machine from session state after restart.

        Resuming at SAVING:
        If a process crashes during SAVING, the commit status is undetermined.
        The orchestrator must route through the commit idempotent-retry check
        to verify whether downstream CRM/PubSub ingested the visit record.
        """
        return cls(session_state=session_state)
