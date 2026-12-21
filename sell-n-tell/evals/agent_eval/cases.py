"""Load the golden eval set and the must-capture field priorities.

All three live in one folder, kept outside the repo (customer data) and
fetched to ``evals/v1/`` or pointed to by SELLNTELL_EVAL_DATA -- see
evals/README.md:

  golden_v1.evalset.json   90 ADK EvalCases (the note, the session state, and
                           the expected submit_visit_notes arguments)
  universal_fields.csv     the 11 universal fields, with priority 1-3
  vertical_fields.csv      the 9 fields of each of the six verticals

Nothing here needs ADK: the eval set is read as plain JSON, so the harness runs
on any ADK version and the same file still loads into ``adk eval`` later.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path

# The golden data holds customer notes, so it may live outside the repo: set
# SELLNTELL_EVAL_DATA to its folder. Default: evals/v1 next to this package.
GOLDEN_DIR = Path(os.environ.get("SELLNTELL_EVAL_DATA") or Path(__file__).resolve().parents[1] / "v1")
EVALSET = GOLDEN_DIR / "golden_v1.evalset.json"
EXPECTED_CASES = 90
QUICK_PER_VERTICAL = 3   # quick mode: the first 3 cases of each vertical, 18 in all

# U-03 restates the topic outcomes, which are scored as topics. Scoring it as a
# field too would count every topic answer twice.
DERIVED_FIELDS = frozenset({"U-03"})


@dataclass(frozen=True)
class Case:
    id: str
    vertical: str
    note: str
    planned_topics: list[str]
    event_type: str | None                 # None = the note gives no clue
    topics: list[dict]                     # [{topic, discussed, disposition_code}]
    fields: dict[str, str | None]          # field id -> value, None = not stated
    contested: frozenset[str] = field(default_factory=frozenset)


def dataset_sha256(path: Path = EVALSET) -> str:
    """Checksum of the eval set, the same on every OS: line endings are
    normalised first, so a CRLF checkout (Windows autocrlf) and an LF one
    (Linux, CI) agree with the baseline."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def load_priorities(golden_dir: Path = GOLDEN_DIR) -> dict[str, int]:
    """Field id -> priority (1, 2 or 3), read with the app's own catalog
    loader (one reader per file, AIML-3195). The priorities that score the
    golden set are the catalog kept with it."""
    from app.extraction.catalog import load_catalog  # noqa: PLC0415
    return {f.id: f.priority for f in load_catalog(golden_dir)}


def _case(raw: dict) -> Case:
    turn = raw["conversation"][0]
    note = "".join(p.get("text", "") for p in turn["user_content"]["parts"])
    call = next(t for t in turn["intermediate_data"]["tool_uses"]
                if t["name"] in ("submit_visit_notes", "stage_visit_notes"))
    args = call["args"]
    state = raw["session_input"]["state"]
    return Case(
        id=raw["eval_id"],
        vertical=state["vertical"],
        note=note,
        planned_topics=list(state["planned_topics"]),
        event_type=args.get("event_type"),
        topics=list(args.get("topics") or []),
        fields=dict(args.get("must_capture") or {}),
        contested=frozenset(args.get("contested") or []),
    )


def load_cases(path: Path = EVALSET, strict: bool = True) -> list[Case]:
    """All cases in the eval set. ``strict`` refuses a set that is not the
    full golden_v1 (wrong count, duplicate ids, a case with no expected call)
    so a partial or edited file can never produce a baseline."""
    if not path.exists():
        raise SystemExit(
            f"Golden eval data not found: {path}\n"
            "Get the golden set folder (see evals/README.md) and either place it at "
            "evals/v1/ or set SELLNTELL_EVAL_DATA to its path."
        )
    data = json.loads(path.read_text(encoding="utf-8"))
    cases = [_case(c) for c in data["eval_cases"]]
    ids = [c.id for c in cases]
    if not ids or len(set(ids)) != len(ids):
        raise SystemExit(f"{path.name}: empty or duplicate case ids.")
    if strict:
        if len(ids) != EXPECTED_CASES:
            raise SystemExit(
                f"{path.name}: expected {EXPECTED_CASES} unique cases, found "
                f"{len(ids)} ({len(set(ids))} unique). Not the golden_v1 set."
            )
    return cases


def quick_subset(cases: list[Case], per_vertical: int = QUICK_PER_VERTICAL) -> list[Case]:
    """A fixed, repeatable subset for fast regression checks: the first
    ``per_vertical`` case ids of each vertical. Always the same cases, so a
    quick run compares like with like against the quick baseline."""
    picked: list[Case] = []
    for vertical in sorted({c.vertical for c in cases}):
        picked += sorted((c for c in cases if c.vertical == vertical), key=lambda c: c.id)[:per_vertical]
    return picked
