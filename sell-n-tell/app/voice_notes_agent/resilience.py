"""Resilience and Failure-Handling Engine for SellNTell (AIML-3013).

Provides unified retry-with-backoff for external dependencies:
  1. extract() - Gemini Flash fact extraction
  2. interpret() - Confirmation intent classification

Acceptance Criteria Enforced:
  - Each failing dependency has one retry with backoff, then a typed error to the
    client and a fixed spoken line ("I couldn't save that, your notes are kept.").
  - The transcript and draft stay in session state after a failure so the rep can
    retry the save.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
import concurrent.futures
import logging
import os
import random
from typing import Any, TypeVar

try:
    import google.api_core.exceptions as gexc

    _TRANSIENT_GCP_EXCEPTIONS: tuple[type[Exception], ...] = (
        gexc.ServiceUnavailable,
        gexc.DeadlineExceeded,
        gexc.ResourceExhausted,
        gexc.InternalServerError,
    )
except ImportError:
    _TRANSIENT_GCP_EXCEPTIONS = ()

try:
    import google.genai.errors as genai_errors
except ImportError:
    genai_errors = None

logger = logging.getLogger(__name__)

# Mandatory spoken fallback specified in AIML-3013
FALLBACK_SPOKEN_LINE = "I couldn't save that, your notes are kept."

# Default retry budget: 1 retry (2 total attempts)
DEFAULT_MAX_RETRIES = max(0, int(os.getenv("DEPENDENCY_MAX_RETRIES", "1")))
DEFAULT_INITIAL_BACKOFF_S = float(os.getenv("DEPENDENCY_INITIAL_BACKOFF_S", "0.2"))
DEFAULT_BACKOFF_FACTOR = float(os.getenv("DEPENDENCY_BACKOFF_FACTOR", "2.0"))
DEFAULT_TIMEOUT_S = float(os.getenv("DEPENDENCY_TIMEOUT_S", "5.0"))

DEFAULT_RETRYABLE_EXCEPTIONS: tuple[type[Exception], ...] = (
    TimeoutError,
    ConnectionError,
    asyncio.TimeoutError,
    concurrent.futures.TimeoutError,
    *_TRANSIENT_GCP_EXCEPTIONS,
)

T = TypeVar("T")


class DependencyFailureError(Exception):
    """Raised when an external dependency fails after all retry attempts are exhausted."""

    def __init__(
        self,
        service_name: str,
        attempts: int,
        original_error: Exception | None = None,
    ) -> None:
        self.service_name = service_name
        self.attempts = attempts
        self.original_error = original_error
        err_type = type(original_error).__name__ if original_error else "UnknownError"
        msg = f"Dependency '{service_name}' failed after {attempts} attempt(s): {err_type}"
        super().__init__(msg)


class PermanentDependencyError(Exception):
    """Raised when a dependency encounters an unretryable failure."""


def is_transient_error(exc: Exception) -> bool:
    """Determine whether an exception is transient and eligible for retry."""
    if isinstance(exc, DEFAULT_RETRYABLE_EXCEPTIONS):
        return True

    if genai_errors is not None:
        if isinstance(exc, genai_errors.ServerError):
            return True
        if isinstance(exc, genai_errors.ClientError) and getattr(exc, "code", None) == 429:
            return True
        if isinstance(exc, genai_errors.APIError) and getattr(exc, "code", None) in (429, 500, 502, 503, 504):
            return True

    return False


async def with_retry_backoff(
    operation: Callable[[], Awaitable[T]],
    service_name: str,
    max_retries: int = DEFAULT_MAX_RETRIES,
    initial_backoff_s: float = DEFAULT_INITIAL_BACKOFF_S,
    backoff_factor: float = DEFAULT_BACKOFF_FACTOR,
    timeout_s: float | None = None,
    retryable_exceptions: tuple[type[Exception], ...] | None = None,
    retryable_predicate: Callable[[Exception], bool] | None = None,
) -> T:
    """Execute an async operation with exponential backoff on transient failure.

    Args:
        operation: Zero-argument callable returning an Awaitable.
        service_name: Identifier for logs and telemetry (e.g. 'extract', 'interpret').
        max_retries: Number of retries beyond the initial attempt (clamped >= 0).
        initial_backoff_s: Delay in seconds before the first retry (default: 0.2s).
        backoff_factor: Multiplier for subsequent backoffs (default: 2.0).
        timeout_s: Optional per-attempt timeout in seconds.
        retryable_exceptions: Optional explicit tuple of exception types eligible for retry.
        retryable_predicate: Optional callable returning True if the exception should be retried.
            Defaults to is_transient_error(exc).

    Returns:
        The result of the operation if successful.

    Raises:
        DependencyFailureError: If all attempts fail or a permanent error occurs.
    """
    effective_retries = max(0, max_retries)
    total_attempts = effective_retries + 1
    current_backoff = initial_backoff_s
    last_exception: Exception | None = None

    for attempt in range(1, total_attempts + 1):
        try:
            if timeout_s is not None and timeout_s > 0:
                return await asyncio.wait_for(operation(), timeout=timeout_s)
            return await operation()
        except Exception as exc:
            # Check if this exception is retryable
            is_retryable = False
            if retryable_predicate is not None:
                is_retryable = retryable_predicate(exc)
            elif retryable_exceptions is not None:
                is_retryable = isinstance(exc, retryable_exceptions)
            else:
                is_retryable = is_transient_error(exc)

            if not is_retryable:
                logger.error(
                    "Dependency '%s' encountered permanent error on attempt %d/%d (%s); failing fast",
                    service_name,
                    attempt,
                    total_attempts,
                    type(exc).__name__,
                )
                raise DependencyFailureError(
                    service_name=service_name,
                    attempts=attempt,
                    original_error=exc,
                ) from exc

            last_exception = exc
            exc_type = type(exc).__name__
            if attempt < total_attempts:
                jittered_backoff = current_backoff * random.uniform(0.5, 1.5)
                logger.warning(
                    "Dependency '%s' failed on attempt %d/%d (%s); retrying in %.2fs...",
                    service_name,
                    attempt,
                    total_attempts,
                    exc_type,
                    jittered_backoff,
                )
                await asyncio.sleep(jittered_backoff)
                current_backoff *= backoff_factor
            else:
                logger.error(
                    "Dependency '%s' failed on final attempt %d/%d (%s); retry budget exhausted",
                    service_name,
                    attempt,
                    total_attempts,
                    exc_type,
                )

    raise DependencyFailureError(
        service_name=service_name,
        attempts=total_attempts,
        original_error=last_exception,
    )


def format_save_failure_response(
    service_name: str,
    exc: Exception | None = None,
    error_code: str = "save_failed",
) -> dict[str, Any]:
    """Generate the standardized typed error and spoken fallback line (AIML-3013).

    Ensures the model instruction commands the exact required spoken phrase:
    "I couldn't save that, your notes are kept."
    Never exposes internal infrastructure paths or sensitive credentials in detail.
    """
    if exc is not None:
        if getattr(exc, "original_error", None) is not None:
            exc_type = type(exc.original_error).__name__
        else:
            exc_type = type(exc).__name__
    else:
        exc_type = None
    return {
        "status": "error",
        "error": error_code,
        "service": service_name,
        "spoken_fallback": FALLBACK_SPOKEN_LINE,
        "instruction_for_model": (
            f'Say out loud to the user right now, verbatim: "{FALLBACK_SPOKEN_LINE}". '
            "Do NOT alter or omit this line. Confirm to the rep that their notes remain kept in draft."
        ),
        "ui_event": "save_failed",
        "detail": exc_type,
    }


# ---------------------------------------------------------------------------
# Dependency Wrappers
# ---------------------------------------------------------------------------


async def resilient_interpret(
    user_reply: str,
    *,
    client: Any = None,
    timeout_s: float = 4.0,
    max_retries: int = DEFAULT_MAX_RETRIES,
    initial_backoff_s: float = DEFAULT_INITIAL_BACKOFF_S,
    fallback_to_unclear: bool = False,
) -> Any:
    """Classify confirmation intent with retry and exponential backoff."""
    from .confirmation import ConfirmationResult, fast_prefilter, interpret_async

    # 0ms fast-filter: non-speech or trivial noise needs no retry/LLM call
    pre = fast_prefilter(user_reply)
    if pre is not None:
        return pre

    async def _call():
        return await interpret_async(
            user_reply, client=client, raise_on_error=True
        )

    try:
        return await with_retry_backoff(
            _call,
            service_name="interpret",
            max_retries=max_retries,
            initial_backoff_s=initial_backoff_s,
            timeout_s=timeout_s,
        )
    except DependencyFailureError as exc:
        if fallback_to_unclear:
            logger.warning(
                "Resilient interpret exhausted retries: %s; falling back to unclear intent",
                type(exc).__name__,
            )
            return ConfirmationResult(
                intent="unclear",
                reasoning="Confirmation classification failed after retries",
            )
        raise


async def resilient_extract(
    note: str,
    planned: list[str],
    vertical: str,
    fields: list[Any],
    *,
    client: Any,
    event_types: Any,
    versions: dict[str, str],
    model: str = "gemini-3.8-flash",
    descriptions: dict[str, str] | None = None,
    dispositions: dict[int, str] | None = None,
    max_retries: int = DEFAULT_MAX_RETRIES,
    initial_backoff_s: float = DEFAULT_INITIAL_BACKOFF_S,
    timeout_s: float = DEFAULT_TIMEOUT_S,
) -> Any:
    """Execute Gemini Flash text extraction with retry and exponential backoff.

    ``event_types``, ``fields``, ``descriptions`` and ``dispositions`` come
    from the reference data loaded at startup, ``versions`` its version ids,
    required so no record goes out without them (app.extraction.reference,
    AIML-3195)."""
    from app.extraction.extract import extract

    async def _call():
        res = await asyncio.to_thread(
            extract,
            note,
            planned,
            vertical,
            fields,
            client=client,
            model=model,
            event_types=event_types,
            descriptions=descriptions,
            dispositions=dispositions,
            versions=versions,
        )
        if getattr(res, "error", None):
            error_kind = getattr(res, "error_kind", "call")
            if error_kind == "call":
                # Network, quota, auth, and connection errors are transient candidates
                raise ConnectionError(f"extract() call failed: {res.error}")
            # 'reply', 'internal', and 'input' fail fast without retrying
            raise PermanentDependencyError(
                f"extract() permanent failure [{error_kind}]: {res.error}"
            )
        return res

    return await with_retry_backoff(
        _call,
        service_name="extract",
        max_retries=max_retries,
        initial_backoff_s=initial_backoff_s,
        timeout_s=timeout_s,
    )
