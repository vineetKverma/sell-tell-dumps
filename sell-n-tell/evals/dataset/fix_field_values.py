"""Golden set v1.5 -> v1.6: the must-capture values the field analysis found
wrong in the key, in the shape the prompt and the scorer now use.

    uv run python -m evals.dataset.fix_field_values <golden_v1.5 evalset.json> <out folder>

Every U-01, U-04, U-06, U-07 and U-09 miss of the last extract() run was read
against its note. Most were the model's or the scorer's; these are the key's:

- HS-007 U-01: the role the key gives is that of the person spoken to at the
  front desk, not the contact's.
- HL-003, HS-015 U-09: the rep does the next step with the subject left out
  ("Will call credit"): the owner is "rep", as the key already has it on
  HL-004, MH-005 and TR-013.
- HL-010, HS-009 U-07: the category in its own word, the detail after a colon.
- HL-015, MH-011 U-04: the note states two outcomes; the field holds both,
  "; " between them.
- HS-005 U-06: the key kept the note's misspelling ("prefered"); the model
  writes the word spelled right, so the same objection never matched.

HL-004, IS-009 and TR-008 state more than one next step; the key keeps the
one it has, and the scorer does not hold extra steps against an answer, so
the other steps are not checked on these three notes.

Only the listed part of each value changes, and only from the value it was
reviewed with: a key that differs is refused before anything is written. No
other case, field or part moves.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from evals.dataset.fix_event_types import stage_args

SOURCE_SET_ID = "sellntell_golden_v1.5"
VERSION = "v1.6"
# (id, field, part, was, becomes, why). part: the index of a "|"-separated
# part, None for the whole value, or WORD for one word inside the value (it
# must occur exactly once; the rest of the value is not stored here).
WORD = "word"
EDITS = [
    ("HS-007", "U-01", 1, "FD", "CE", "the role given was the front desk's, not the contact's"),
    ("HL-003", "U-09", 1, "", "rep", "the rep does it, the subject left out"),
    ("HS-015", "U-09", 1, "", "rep", "the rep does it, the subject left out"),
    ("HL-010", "U-07", None, "back order", "backorder", "the category's own word"),
    ("HS-009", "U-07", None, "thermostat on backorder", "backorder: thermostat", "the category, then the detail"),
    ("HL-015", "U-04", None, "order placed", "order placed; return/credit", "the note states both outcomes"),
    ("MH-011", "U-04", None, "order placed", "order placed; quote created", "the note states both outcomes"),
    ("HS-005", "U-06", WORD, "prefered", "preferred", "the word's spelling; the model writes it spelled right"),
]
RULE = ("U-01 is 'name | role | authority', U-06 'competitor | objection', U-09 'action | owner | date' with the "
        "owner 'rep' when the rep does it; U-04 and U-07 start with the category; several outcomes or next steps "
        "are all recorded, '; ' between them.")


def _norm_sha(raw: bytes) -> str:
    return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()


def _word(word: str) -> str:
    """The word on its own, not inside a longer word."""
    return r"(?<!\w)" + re.escape(word) + r"(?!\w)"


def _parts(value: str) -> list[str]:
    return [p.strip() for p in value.split("|")]


def apply(data: dict) -> dict:
    if data.get("eval_set_id") != SOURCE_SET_ID:
        raise SystemExit(f"expected {SOURCE_SET_ID}, got {data.get('eval_set_id')!r}: reviewed against v1.5 only")
    by_id = {c["eval_id"]: c for c in data["eval_cases"]}
    problems = []
    for cid, field, part, was, _new, _why in EDITS:
        if cid not in by_id:
            problems.append(f"{cid}: not in the set")
            continue
        value = (stage_args(by_id[cid]).get("must_capture") or {}).get(field)
        if not isinstance(value, str):
            problems.append(f"{cid} {field}: no value")
        elif part == WORD and len(re.findall(_word(was), value)) != 1:
            problems.append(f"{cid} {field}: the reviewed word is not in the value once")
        elif part is None and value != was:
            problems.append(f"{cid} {field}: not the reviewed value")
        elif isinstance(part, int) and (len(_parts(value)) != 3 or _parts(value)[part] != was):
            problems.append(f"{cid} {field}: part {part} is not the reviewed value")
    if problems:
        raise SystemExit("not applied:\n  " + "\n  ".join(problems))
    for cid, field, part, _was, new, _why in EDITS:
        fields = stage_args(by_id[cid])["must_capture"]
        if part is None:
            fields[field] = new
        elif part == WORD:
            fields[field] = re.sub(_word(_was), new, fields[field])
        else:
            parts = _parts(fields[field])
            parts[part] = new
            fields[field] = " | ".join(parts).rstrip()      # "call credit | rep |", as the key writes it
    data["eval_set_id"] = f"sellntell_golden_{VERSION}"
    data["name"] = f"SellNTell golden set {VERSION}"
    data["description"] = (data.get("description", "") + f" {VERSION}: must-capture values the field analysis "
                           "found wrong in the key (see the manifest).").strip()
    return data


def main() -> None:
    ap = argparse.ArgumentParser(description="Golden set v1.5 -> v1.6 (must-capture values).")
    ap.add_argument("evalset", type=Path, help="golden_v1.evalset.json (v1.5)")
    ap.add_argument("out", type=Path, help="folder to write golden_v1.evalset.json (v1.6) and its manifest")
    args = ap.parse_args()
    raw = args.evalset.read_bytes()
    data = apply(json.loads(raw.decode("utf-8")))
    args.out.mkdir(parents=True, exist_ok=True)
    out = args.out / "golden_v1.evalset.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    manifest = {
        "version": VERSION, "file": out.name, "sha256": _norm_sha(out.read_bytes()),
        "from": {"version": "v1.5", "sha256": _norm_sha(raw)},
        "rule": RULE,
        "edits": [{"id": cid, "field": field, "part": part, "was": was, "becomes": new, "why": why}
                  for cid, field, part, was, new, why in EDITS],
        "made_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    (args.out / f"golden_{VERSION}.manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(f"written: {out}  ({len(EDITS)} values: {', '.join(f'{c} {f}' for c, f, *_ in EDITS)})")
    print(f"sha256 (line endings normalised): {manifest['sha256']}")


if __name__ == "__main__":
    main()
