"""ADK function-call tools for the Voice Notes Logger agent.

Driven by ``DialogueStateMachine`` (``dialogue_state.py``) with strict
per-invocation machine scoping: every tool call loads a fresh
``DialogueStateMachine`` from ``tool_context.state``, performs validated
transitions, and lets the machine go out of scope on return.

Three tools cover the dialogue flow:

* ``submit_visit_notes`` -- transitions to ``EXTRACTING``, validates the
  extracted payload, updates ``draft_record``, and advances to
  ``ASKING_ABOUT_TOPIC`` (if planned topics are missing) or ``READING_BACK``.
* ``save_visit_notes`` -- verifies a server-captured rep reply arrived after
  readback, advances ``READING_BACK`` -> ``WAITING_FOR_YES``, classifies
  confirmation intent, transitions through ``SAVING`` -> ``DONE``
  (``DialogueOutcome.COMMITTED``), and returns Output2 (``CommitResult``).
* ``cancel_visit_notes`` -- requires explicit rep confirmation to discard,
  then transitions the active dialogue to ``DONE`` with
  ``DialogueOutcome.CANCELLED``.
"""

from __future__ import annotations

import logging
import os
from collections.abc import MutableMapping
from typing import Any

from google.adk.tools import ToolContext

from . import notes_workflow
from .confirmation import ConfirmationResult
from .dialogue_state import (
    DialogueOutcome,
    DialogueStateError,
    DialogueStateMachine,
    DialogueStep,
)
from .resilience import (
    DependencyFailureError,
    format_save_failure_response,
    resilient_interpret,
)
from .schemas import DiscussionTopic

logger = logging.getLogger(__name__)

_CLOSING_STATEMENT = notes_workflow._CLOSING_STATEMENT
_CANCEL_STATEMENT = "No problem, I've discarded this note."

# AIML-3012: Per-attempt timeout budget for confirmation intent classification
CONFIRMATION_TIMEOUT_S = float(os.getenv("CONFIRMATION_TIMEOUT_S", "4.0"))

_VALID_DISPOSITION_CODES = set(notes_workflow.VALID_DISPOSITION_CODES)

# Server-captured finished rep utterance per session (written by main.py from
# input_transcription.finished or non-empty text turns; cleared on submit and
# consumed on save/cancel so the model cannot self-confirm or spoof user_reply).
_SERVER_REPLIES: dict[str, str] = {}


def record_server_reply(session_id: str, text: str) -> None:
    """Record a server-verified finished rep utterance for ``session_id``."""
    cleaned = (text or "").strip()
    if cleaned:
        _SERVER_REPLIES[session_id] = cleaned
    else:
        _SERVER_REPLIES.pop(session_id, None)


def clear_server_reply(session_id: str) -> None:
    """Clear any pending server-verified rep reply for ``session_id``."""
    _SERVER_REPLIES.pop(session_id, None)


def _session_id_from_context(tool_context: ToolContext) -> str:
    session = getattr(tool_context, "session", None)
    sid = getattr(session, "id", None)
    return str(sid) if sid else "default-session"


def _coerce_topic_dict(raw: Any) -> dict[str, Any]:
    """Convert a DiscussionTopic or Mapping to a plain dict."""
    if hasattr(raw, "model_dump"):
        return raw.model_dump()
    if isinstance(raw, dict):
        return dict(raw)
    return {"topic": str(raw)}


def _revert_from_extracting(
    machine: DialogueStateMachine,
    origin_step: DialogueStep,
) -> None:
    """Return from EXTRACTING to the appropriate pre-save step on validation failure."""
    if machine.current_step != DialogueStep.EXTRACTING:
        return
    if origin_step in (
        DialogueStep.ASKING_ABOUT_TOPIC,
        DialogueStep.READING_BACK,
        DialogueStep.LISTENING,
    ):
        machine.transition_to(origin_step)
    elif machine.draft_record:
        machine.transition_to(DialogueStep.READING_BACK)
    else:
        machine.transition_to(DialogueStep.LISTENING)


def reconcile_resumed_saving(
    session_state: MutableMapping[str, Any],
    session_id: str,
) -> dict[str, Any] | None:
    """Idempotent commit-check when resuming a session at SAVING.

    Note: In normal execution, ``SAVING`` is transient within
    ``save_visit_notes`` (because tool state deltas flush on function-response
    events). This remains as a defensive guard if a session is ever persisted
    in ``SAVING``.

    - If ``committed`` is True and ``commit_result`` is present, transitions
      ``SAVING -> DONE`` with ``DialogueOutcome.COMMITTED`` and returns the
      stored commit payload.
    - Otherwise transitions ``SAVING -> WAITING_FOR_YES`` so the rep/agent
      can safely retry or confirm without losing ``draft_record``.
    """
    machine = DialogueStateMachine.load_from_session_state(session_state)
    if machine.current_step != DialogueStep.SAVING:
        return None

    committed = bool(session_state.get("committed"))
    commit_result = session_state.get("commit_result")

    if committed and commit_result is not None:
        machine.transition_to(
            DialogueStep.DONE, outcome=DialogueOutcome.COMMITTED
        )
        logger.info(
            "reconcile_resumed_saving: session_id=%s already committed; "
            "completed SAVING -> DONE",
            session_id,
        )
        return dict(commit_result)

    machine.transition_to(DialogueStep.WAITING_FOR_YES)
    logger.info(
        "reconcile_resumed_saving: session_id=%s had unconfirmed SAVING; "
        "fell back SAVING -> WAITING_FOR_YES",
        session_id,
    )
    return None


async def submit_visit_notes(
    event_type: str,
    executive_summary: str,
    raw_transcript_backup: str,
    topics: list[DiscussionTopic],
    tool_context: ToolContext,
) -> dict:
    """Submit extracted visit notes to advance the dialogue state machine.

    Call this after the rep finishes dictating, or when applying a correction
    or answering a planned-topic reminder.

    Args:
        event_type: Interaction type ("Meeting", "On-site visit", or "Phone Call").
        executive_summary: A condensed 2-sentence summary of the entire call.
        raw_transcript_backup: Full verbatim transcript of the dictation.
        topics: Planned topics discussed (or off-plan subjects). Each entry has
            ``topic``, ``disposition_code`` (from the registry, including 99),
            ``executive_summary``, ``discussed``, and ``needs_manual_review``.
    """
    session_id = _session_id_from_context(tool_context)

    try:
        machine = DialogueStateMachine.load_from_session_state(
            tool_context.state
        )

        if machine.current_step == DialogueStep.DONE:
            logger.warning(
                "submit_visit_notes refused: session_id=%s is in terminal DONE",
                session_id,
            )
            return {
                "status": "error",
                "error": "session_already_done",
                "instruction_for_model": (
                    "This session is already finished. Do not save or replay "
                    "previous notes. Ask the user to start a new session for "
                    "a new dictation."
                ),
            }

        if machine.current_step == DialogueStep.SAVING:
            reconciled = reconcile_resumed_saving(tool_context.state, session_id)
            if reconciled is not None:
                return {
                    "status": "error",
                    "error": "session_already_done",
                    "instruction_for_model": (
                        "This session was already saved and is finished. Ask "
                        "the user to start a new session for a new dictation."
                    ),
                }
            machine = DialogueStateMachine.load_from_session_state(
                tool_context.state
            )

        origin_step = machine.current_step
        if machine.current_step != DialogueStep.EXTRACTING:
            machine.transition_to(DialogueStep.EXTRACTING)

        # Clear prior save/cancel markers so a failed or refused dictation can
        # never report an earlier save, and require a fresh rep reply after staging.
        tool_context.state["committed"] = False
        tool_context.state["commit_result"] = None
        tool_context.state["pending_cancel"] = False
        clear_server_reply(session_id)

        topic_list = [_coerce_topic_dict(t) for t in (topics or [])]
        planned_topics = (
            tool_context.state.get(notes_workflow.STATE_PLANNED_TOPICS) or []
        )
        planned_labels = [p for p in planned_topics if str(p or "").strip()]

        if not topic_list and not planned_labels:
            _revert_from_extracting(machine, origin_step)
            problems = ["no discussion topics were provided"]
            logger.warning("submit_visit_notes incomplete topics: %s", problems)
            return {
                "status": "incomplete",
                "problems": problems,
                "instruction_for_model": (
                    "The topics were incomplete: no discussion topics were provided. "
                    "Call submit_visit_notes again with at least one topic entry "
                    "(including `topic`, `disposition_code` from: "
                    + ", ".join(str(c) for c in sorted(_VALID_DISPOSITION_CODES))
                    + ", and `executive_summary`)."
                ),
            }

        payload = {
            "event_type": event_type,
            "executive_summary": executive_summary,
            "raw_transcript_backup": raw_transcript_backup,
            "topics": topic_list,
        }

        validation_problems, config = notes_workflow.validate_payload(payload)
        if validation_problems:
            _revert_from_extracting(machine, origin_step)
            allowed_codes = [
                rule["code"] for rule in config["disposition_registry"]
            ]
            allowed_events = config["allowed_event_types"]
            logger.warning(
                "submit_visit_notes rejected by validation: %s",
                validation_problems,
            )
            return {
                "status": "rejected",
                "problems": validation_problems,
                "instruction_for_model": (
                    "The record was REJECTED and nothing was saved: "
                    + "; ".join(p for p in validation_problems if p)
                    + ". Only these event types are allowed: ["
                    + ", ".join(allowed_events)
                    + "] and only these disposition codes: ["
                    + ", ".join(str(c) for c in allowed_codes)
                    + "]. Re-map to the closest ALLOWED value and call "
                    "submit_visit_notes again. Never invent a code. If no allowed "
                    "code genuinely fits what the rep said, use 99 or ask the "
                    "rep out loud which outcome applies."
                ),
            }

        draft_record, summary_info = notes_workflow.prepare_draft(
            payload,
            previous_draft=machine.draft_record,
            planned_topics=list(planned_topics),
            session_id=session_id,
        )
        machine.update_draft_record(draft_record)

        if raw_transcript_backup:
            tool_context.state["transcript"] = raw_transcript_backup

        missing = summary_info.get("missing_topics") or []
        if missing:
            machine.transition_to(DialogueStep.ASKING_ABOUT_TOPIC)
            instruction = (
                "Now speak the confirmation_text aloud to the user, verbatim and "
                "in full. It REMINDS them that these planned topics still need an "
                f"outcome: {', '.join(missing)}. Do NOT save yet. Wait for the "
                "rep's feedback, then call submit_visit_notes again with the full "
                "payload, adding a topic entry for each of these (discussed=true "
                "with a disposition_code if they give an outcome, or "
                "discussed=false with their reason if they skipped it)."
            )
        else:
            machine.transition_to(DialogueStep.READING_BACK)
            instruction = (
                "Now speak the confirmation_text aloud to the user, verbatim and in "
                "full (it includes your summary of what was captured). Do not stay "
                "silent. Then wait for them to either confirm saving or request a "
                "change."
            )

        return {
            "status": "staged",
            "session_id": summary_info["session_id"],
            "confirmation_text": summary_info["confirmation_text"],
            "missing_topics": missing,
            "all_topics_covered": summary_info.get("all_topics_covered", True),
            "dialogue_step": machine.current_step.value,
            "instruction_for_model": instruction,
        }
    except DialogueStateError as exc:
        logger.warning(
            "submit_visit_notes dialogue state error for session_id=%s: %s",
            session_id,
            exc,
        )
        return {
            "status": "error",
            "error": "invalid_dialogue_state",
            "instruction_for_model": (
                "Could not process notes in the current dialogue state. "
                "Ask the user to clarify or start a new session."
            ),
        }
    except Exception:  # noqa: BLE001 - must never break the live stream
        logger.exception(
            "submit_visit_notes raised for session_id=%s", session_id
        )
        return {
            "status": "error",
            "error": "Could not process the notes due to an internal error.",
            "instruction_for_model": (
                "Tell the user there was a temporary problem processing their "
                "notes and to try again in a moment."
            ),
            "ui_event": "tool_error",
        }


async def save_visit_notes(
    tool_context: ToolContext,
    user_reply: str = "",
) -> dict:
    """Confirm and save the current draft visit notes.

    Call this only after reading back the confirmation text and hearing the
    rep confirm (e.g. "save it", "yes", "that's correct").

    Args:
        user_reply: Optional summary of what the rep said (verified against
            the server-captured transcription).
    """
    session_id = _session_id_from_context(tool_context)

    try:
        machine = DialogueStateMachine.load_from_session_state(
            tool_context.state
        )

        # Terminal DONE handling
        if machine.current_step == DialogueStep.DONE:
            if (
                machine.dialogue_outcome == DialogueOutcome.COMMITTED.value
                and tool_context.state.get("committed")
                and tool_context.state.get("commit_result")
            ):
                logger.info(
                    "save_visit_notes: idempotent replay in DONE(committed) "
                    "for session_id=%s",
                    session_id,
                )
                stored_payload = dict(tool_context.state["commit_result"])
                closing = stored_payload.get(
                    "closing_statement", _CLOSING_STATEMENT
                )
                return {
                    "status": "success",
                    **stored_payload,
                    "dialogue_step": machine.current_step.value,
                    "dialogue_outcome": machine.dialogue_outcome,
                    "instruction_for_model": (
                        f'Say out loud to the user right now, verbatim: "{closing}". '
                        "Do not stay silent. You MUST speak this sentence aloud before ending."
                    ),
                }
            return {
                "status": "error",
                "error": "session_already_done",
                "instruction_for_model": (
                    "This session is already closed and cannot be saved. "
                    "Ask the user to start a new session."
                ),
            }

        # Resuming at SAVING: idempotent commit-check
        if machine.current_step == DialogueStep.SAVING:
            reconciled = reconcile_resumed_saving(tool_context.state, session_id)
            if reconciled is not None:
                closing = reconciled.get("closing_statement", _CLOSING_STATEMENT)
                return {
                    "status": "success",
                    **reconciled,
                    "dialogue_step": DialogueStep.DONE.value,
                    "dialogue_outcome": DialogueOutcome.COMMITTED.value,
                    "instruction_for_model": (
                        f'Say out loud to the user right now, verbatim: "{closing}". '
                        "Do not stay silent. You MUST speak this sentence aloud before ending."
                    ),
                }
            machine = DialogueStateMachine.load_from_session_state(
                tool_context.state
            )

        if not machine.draft_record:
            logger.warning("save_visit_notes called with no draft_record")
            return {
                "status": "error",
                "error": "no_staged_notes",
                "instruction_for_model": (
                    "There are no draft notes yet. Ask the user to dictate "
                    "their notes first."
                ),
            }

        if machine.current_step == DialogueStep.ASKING_ABOUT_TOPIC:
            missing = notes_workflow.compute_missing_topics(
                machine.draft_record.get(notes_workflow.STATE_PLANNED_TOPICS) or [],
                machine.draft_record.get("payload", {}).get("topics", []),
                allow_skips=machine.draft_record.get("allow_skips", True),
            )
            return {
                "status": "blocked",
                "error": "incomplete_coverage",
                "missing_topics": missing,
                "instruction_for_model": (
                    "NOTHING was saved. These planned topics still need an "
                    "outcome: " + ", ".join(missing) + ". Ask the rep what "
                    "happened with them and call submit_visit_notes first."
                ),
            }

        if machine.current_step not in (
            DialogueStep.READING_BACK,
            DialogueStep.WAITING_FOR_YES,
        ):
            return {
                "status": "error",
                "error": "not_awaiting_confirmation",
                "instruction_for_model": (
                    "Cannot save yet because the notes have not been read back "
                    "for confirmation."
                ),
            }

        # Enforce server-verified rep reply: never allow self-confirmation in the
        # same turn as submit_visit_notes, and never classify unverified model args.
        verified_reply = _SERVER_REPLIES.pop(session_id, "").strip()
        if not verified_reply:
            logger.warning(
                "save_visit_notes BLOCKED: no server-verified rep reply for session_id=%s",
                session_id,
            )
            return {
                "status": "error",
                "error": "no_reply_heard",
                "instruction_for_model": (
                    "Do not call save_visit_notes yet -- you have not heard a new "
                    "reply from the rep after reading back the summary. Read the "
                    "confirmation_text aloud and wait for their answer."
                ),
            }

        if machine.current_step == DialogueStep.READING_BACK:
            machine.transition_to(DialogueStep.WAITING_FOR_YES)

        try:
            intent_result = await resilient_interpret(
                verified_reply,
                timeout_s=CONFIRMATION_TIMEOUT_S,
            )
        except DependencyFailureError as exc:
            logger.warning(
                "save_visit_notes: resilient_interpret failed: session_id=%s exc=%s",
                session_id,
                type(exc).__name__,
            )
            return format_save_failure_response("interpret", exc)
        except Exception as exc:
            logger.warning(
                "Confirmation classification failed: session_id=%s exc=%s",
                session_id,
                type(exc).__name__,
            )
            intent_result = ConfirmationResult(
                intent="unclear",
                reasoning=f"Async classification failed: {type(exc).__name__}",
            )

        if intent_result.intent != "confirm":
            logger.warning(
                "save_visit_notes BLOCKED by intent classifier: session_id=%s intent=%s",
                session_id,
                intent_result.intent,
            )
            if intent_result.intent == "correction":
                detail = intent_result.correction_detail or verified_reply
                return {
                    "status": "blocked",
                    "error": "correction_requested",
                    "instruction_for_model": (
                        f"The user requested a correction: '{detail}'. Do NOT save. "
                        "Call submit_visit_notes with the updated fields and ask "
                        "for confirmation again."
                    ),
                }
            if intent_result.intent == "skip":
                tool_context.state["pending_cancel"] = True
                return {
                    "status": "confirm_cancel",
                    "error": "confirm_cancel_required",
                    "instruction_for_model": (
                        "The user may want to cancel or discard this note. "
                        "Do NOT discard yet. Ask out loud: 'Do you want me to "
                        "discard this note?' and wait for their confirmation "
                        "before calling cancel_visit_notes."
                    ),
                }
            return {
                "status": "error",
                "error": "unclear_confirmation",
                "instruction_for_model": (
                    "The rep's reply was unclear. Say out loud: 'Sorry, I "
                    "didn't quite catch that. Shall I go ahead and save your "
                    "visit notes?' and wait for their confirmation."
                ),
            }

        tool_context.state["pending_cancel"] = False
        machine.transition_to(DialogueStep.SAVING)

        try:
            # The draft is locked from READING_BACK on (the machine accepts
            # draft updates only in LISTENING/EXTRACTING), so the ``committed``
            # copy that commit_draft returns is deliberately not written back.
            # The outcome lives in state["committed"] / state["commit_result"],
            # which the DONE replay branch above reads; commit_draft's own
            # idempotency check serves direct callers of the pure function.
            result, _ = notes_workflow.commit_draft(
                session_id, machine.draft_record, confirmed=True
            )
        except notes_workflow.IncompleteCoverageError as exc:
            machine.transition_to(DialogueStep.WAITING_FOR_YES)
            logger.warning(
                "Save blocked -- uncovered planned topics: %s",
                exc.missing_topics,
            )
            return {
                "status": "blocked",
                "error": "incomplete_coverage",
                "missing_topics": exc.missing_topics,
                "instruction_for_model": (
                    "NOTHING was saved. These planned topics still have no "
                    "outcome: " + ", ".join(exc.missing_topics) + ". Ask the "
                    "rep what happened with them and call submit_visit_notes "
                    "before saving."
                ),
            }
        except Exception:  # noqa: BLE001 - must never break the live stream
            machine.transition_to(DialogueStep.WAITING_FOR_YES)
            logger.exception("commit_draft raised for session_id=%s", session_id)
            return {
                "status": "error",
                "error": "Could not commit the notes due to an internal error.",
                "instruction_for_model": (
                    "Tell the user there was a temporary problem saving and to "
                    "try again in a moment."
                ),
                "ui_event": "tool_error",
            }

        commit_payload = (
            result.model_dump(mode="json")
            if hasattr(result, "model_dump")
            else dict(result)
        )
        tool_context.state["commit_result"] = commit_payload
        tool_context.state["committed"] = True

        machine.transition_to(
            DialogueStep.DONE, outcome=DialogueOutcome.COMMITTED
        )
        closing = commit_payload.get("closing_statement", _CLOSING_STATEMENT)
        return {
            "status": "success",
            **commit_payload,
            "dialogue_step": machine.current_step.value,
            "dialogue_outcome": machine.dialogue_outcome,
            "instruction_for_model": (
                f'Say out loud to the user right now, verbatim: "{closing}". '
                "Do not stay silent. You MUST speak this sentence aloud before ending."
            ),
        }
    except DialogueStateError as exc:
        logger.warning(
            "save_visit_notes dialogue state error for session_id=%s: %s",
            session_id,
            exc,
        )
        return {
            "status": "error",
            "error": "invalid_dialogue_state",
            "instruction_for_model": (
                "Cannot save in the current dialogue state. Ask the user to "
                "clarify or start a new session."
            ),
        }
    except Exception:  # noqa: BLE001 - must never break the live stream
        logger.exception("save_visit_notes raised for session_id=%s", session_id)
        return {
            "status": "error",
            "error": "Could not save the notes due to an internal error.",
            "instruction_for_model": (
                "Tell the user there was a temporary problem saving and to "
                "try again in a moment."
            ),
            "ui_event": "tool_error",
        }


async def cancel_visit_notes(tool_context: ToolContext) -> dict:
    """Cancel the current dictation session after explicit rep confirmation.

    Requires a prior discard prompt (``pending_cancel``) and a server-verified
    rep confirmation before transitioning to ``DONE`` with
    ``DialogueOutcome.CANCELLED``.
    """
    session_id = _session_id_from_context(tool_context)
    try:
        machine = DialogueStateMachine.load_from_session_state(
            tool_context.state
        )
        if machine.current_step == DialogueStep.DONE:
            return {
                "status": "error",
                "error": "session_already_done",
                "instruction_for_model": (
                    "This session is already closed. Start a new session for a "
                    "new dictation."
                ),
            }
        if machine.current_step == DialogueStep.SAVING:
            reconciled = reconcile_resumed_saving(tool_context.state, session_id)
            if reconciled is not None:
                return {
                    "status": "error",
                    "error": "already_committed",
                    "instruction_for_model": (
                        "These notes were already saved and cannot be cancelled."
                    ),
                }
            machine = DialogueStateMachine.load_from_session_state(
                tool_context.state
            )

        if not tool_context.state.get("pending_cancel"):
            tool_context.state["pending_cancel"] = True
            clear_server_reply(session_id)
            return {
                "status": "confirm_cancel",
                "error": "confirm_cancel_required",
                "instruction_for_model": (
                    "Do NOT discard yet. Ask the user out loud: 'Do you want "
                    "me to discard this note?' and wait for their confirmation "
                    "before calling cancel_visit_notes again."
                ),
            }

        verified_reply = _SERVER_REPLIES.pop(session_id, "").strip()
        if not verified_reply:
            return {
                "status": "error",
                "error": "no_reply_heard",
                "instruction_for_model": (
                    "Ask the user out loud: 'Do you want me to discard this "
                    "note?' and wait for their confirmation."
                ),
            }

        try:
            intent_result = await resilient_interpret(
                verified_reply,
                timeout_s=CONFIRMATION_TIMEOUT_S,
            )
        except Exception:
            intent_result = ConfirmationResult(
                intent="unclear",
                reasoning="Cancel confirmation classification failed",
            )

        if intent_result.intent not in ("confirm", "skip"):
            tool_context.state["pending_cancel"] = False
            return {
                "status": "blocked",
                "error": "cancel_not_confirmed",
                "instruction_for_model": (
                    "The user did not confirm discarding the note. Keep the "
                    "notes active and ask what they would like to change or save."
                ),
            }

        tool_context.state["pending_cancel"] = False
        machine.transition_to(
            DialogueStep.DONE, outcome=DialogueOutcome.CANCELLED
        )
        tool_context.state["committed"] = False
        tool_context.state["commit_result"] = None
        return {
            "status": "cancelled",
            "dialogue_step": machine.current_step.value,
            "dialogue_outcome": machine.dialogue_outcome,
            "closing_statement": _CANCEL_STATEMENT,
            "instruction_for_model": (
                f'Say out loud to the user verbatim: "{_CANCEL_STATEMENT}"'
            ),
        }
    except DialogueStateError as exc:
        logger.warning(
            "cancel_visit_notes dialogue state error for session_id=%s: %s",
            session_id,
            exc,
        )
        return {
            "status": "error",
            "error": "invalid_dialogue_state",
            "instruction_for_model": "Could not cancel in the current state.",
        }
    except Exception:  # noqa: BLE001 - must never break the live stream
        logger.exception(
            "cancel_visit_notes raised for session_id=%s", session_id
        )
        return {
            "status": "error",
            "error": "Could not cancel the notes due to an internal error.",
            "instruction_for_model": (
                "Tell the user there was a temporary problem and to try again."
            ),
            "ui_event": "tool_error",
        }
