"""Golden set v1.6 -> v1.7 (AIML-3338): the business's answers and every key
error the AIML-3346 field analysis found, in one version, so the key and the
baselines change once.

    uv run python -m evals.dataset.fix_answers_v17 <golden_v1.6 evalset.json> <out folder>

Topics (the product manager's answers 7 and 8, D-91):
- MH-002: "ownership wants a different brand" is another brand preferred,
  code 5, not 7 (brand/property guidelines).
- IN-013: other products talked about because the usual ones are unavailable
  count as discussing the campaign; discussed, code 99 (interest in other
  options has no code of its own).
U-03 (the topic outcomes as text, a derived field) follows both.

Event types (the confirmed rule, D-81: Meeting if the rep mentions
interacting with anyone, named or not): IS-010, IS-011, IS-014 and MH-013
record what the customer said or asked, and the review left them blank.
IS-005 and TR-004 stay as they are (no interaction mentioned).

Fields (D-108, D-127):
- IS-014 U-06: the key kept the note's misspelling; the model spells it
  right, so the same objection never matched (as HS-005 in v1.6).
- IN-011, MH-002 U-06: the note states an objection the key left out.
- TR-001 U-09: the key kept a date relative to another sentence ("the week
  before that"); the date the note gives, resolved.
- IN-001 U-07: the only category key written as a comma list; "; " between
  items, as every other several-item key.

Waiting on the product manager (added here before the script is run):
TR-001's U-04 (an outcome outside the four categories); orders placed before
the visit (HL-009, HS-012 and HS-014 against IN-008); U-01, if the answer is
every contact; a quote plus another outcome on one topic, if a key label
changes. PENDING lists them; the script refuses to run while it is not empty.

Only the listed values change, and only from the values they were reviewed
with: a key that differs is refused before anything is written.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from evals.dataset.fix_event_types import stage_args

SOURCE_SET_ID = "sellntell_golden_v1.6"
VERSION = "v1.7"
LABELS = {5: "Buying from preferred vendor already", 7: "Does not meet brand/property guidelines",
          99: "Outcome not covered - needs manual review"}
# (id, campaign, (discussed, code) was, (discussed, code) becomes, why)
TOPICS = [
    ("MH-002", "2026 Q2 MF Season Refrigerators", (True, 7), (True, 5),
     "answer 7: another brand chosen by the owners is code 5"),
    ("IN-013", "IN Priority Essentials", (False, None), (True, 99),
     "answer 8: other products, the usual ones unavailable, count as discussed; no code fits"),
]
# (id, was, becomes, why): the event type
EVENTS = [
    ("IS-010", None, "Meeting", "the note records what the customer said or asked"),
    ("IS-011", None, "Meeting", "the note records what the customer said or asked"),
    ("IS-014", None, "Meeting", "the note records what the customer said or asked"),
    ("MH-013", None, "Meeting", "the note records what the customer said or asked"),
]
# (id, field, part, was, becomes, why). part: None for the whole value, WORD
# for one word inside it (it must occur exactly once).
WORD = "word"
FIELDS = [
    ("IS-014", "U-06", WORD, "hesistant", "hesitant", "the word's spelling; the model writes it spelled right"),
    ("IN-011", "U-06", None, None, "| Not allowed to purchase from HD supply", "the note states the objection"),
    ("MH-002", "U-06", None, None, "| ownership wants a different brand", "the note states the objection"),
    ("TR-001", "U-09", None, "Teams Training | we | The week before that",
     "Teams Training | we | the week before the last week of July", "the date the note gives, resolved"),
    ("IN-001", "U-07", None, "missing items, miss picks, receiving items on different dates",
     "missing items; miss picks; receiving items on different dates", "several items, '; ' between them"),
]
# The product manager's open answers; each adds its edits above and leaves.
PENDING = [
    "TR-001 U-04: an outcome outside the four categories (kept in a few words, or empty)",
    "HL-009, HS-012, HS-014, IN-008 U-04: an order placed before the visit",
    "U-01: the main contact or every contact the note names",
    "a quote plus another outcome on one topic: which code wins",
]
RULE = ("Answers 3 and 7: another brand or vendor preferred, by the customer or its owners, is code 5; code 7 only "
        "for a stated brand or property guideline. Answer 8: other products of the campaign's own kind, talked "
        "about because the usual ones are unavailable, are discussed. Event type: Meeting if the rep mentions "
        "interacting with anyone, named or not. Field values in the shape the prompt and scorer use.")


def _norm_sha(raw: bytes) -> str:
    return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()


def _word(word: str) -> str:
    return r"(?<!\w)" + re.escape(word) + r"(?!\w)"


def _topic(args: dict, title: str) -> dict | None:
    return next((t for t in args.get("topics") or [] if t.get("topic") == title), None)


def _u03(title: str, discussed: bool, code: int | None) -> str:
    return f"{title}: discussed - {code} {LABELS[code]}" if discussed else f"{title}: not discussed"


def _topic_problems(by_id: dict) -> list[str]:
    out = []
    for cid, title, was, _new, _why in TOPICS:
        if cid not in by_id:
            continue
        args = stage_args(by_id[cid])
        t = _topic(args, title)
        if t is None:
            out.append(f"{cid}: no campaign {title!r}")
            continue
        if (bool(t.get("discussed")), t.get("disposition_code")) != was:
            out.append(f"{cid}: {title!r} is not discussed={was[0]} code={was[1]}")
        u03 = (args.get("must_capture") or {}).get("U-03")
        if not isinstance(u03, str) or _u03(title, *was) not in u03.split(" | "):
            out.append(f"{cid} U-03: the campaign's part is not the reviewed one")
    return out


def _event_problems(by_id: dict) -> list[str]:
    out = []
    for cid, was, _new, _why in EVENTS:
        if cid not in by_id:
            continue
        args = stage_args(by_id[cid])
        if args.get("event_type") != was:
            out.append(f"{cid}: event type is not {was!r}")
        if "event_type" in (args.get("contested") or []):
            out.append(f"{cid}: event type is contested")
    return out


def _field_problems(by_id: dict) -> list[str]:
    out = []
    for cid, field, part, was, _new, _why in FIELDS:
        if cid not in by_id:
            continue
        value = (stage_args(by_id[cid]).get("must_capture") or {}).get(field)
        if part == WORD:
            if not isinstance(value, str) or len(re.findall(_word(was), value)) != 1:
                out.append(f"{cid} {field}: the reviewed word is not in the value once")
        elif value != was:
            out.append(f"{cid} {field}: not the reviewed value")
    return out


def check(data: dict, pending: list[str] = PENDING) -> list[str]:
    """Every reason not to apply, before anything is changed."""
    if data.get("eval_set_id") != SOURCE_SET_ID:
        return [f"expected {SOURCE_SET_ID}, got {data.get('eval_set_id')!r}: reviewed against v1.6 only"]
    by_id = {c["eval_id"]: c for c in data["eval_cases"]}
    ids = {row[0] for rows in (TOPICS, EVENTS, FIELDS) for row in rows}
    return ([f"waiting on the product manager: {p}" for p in pending]
            + [f"{cid}: not in the set" for cid in sorted(ids - set(by_id))]
            + _topic_problems(by_id) + _event_problems(by_id) + _field_problems(by_id))


def apply(data: dict, pending: list[str] = PENDING) -> dict:
    problems = check(data, pending)
    if problems:
        raise SystemExit("not applied:\n  " + "\n  ".join(problems))
    by_id = {c["eval_id"]: c for c in data["eval_cases"]}
    for cid, title, was, (discussed, code), _why in TOPICS:
        args = stage_args(by_id[cid])
        t = _topic(args, title)
        t["discussed"], t["disposition_code"] = discussed, code
        fields = args["must_capture"]
        fields["U-03"] = " | ".join(_u03(title, discussed, code) if part == _u03(title, *was) else part
                                    for part in fields["U-03"].split(" | "))
    for cid, _was, new, _why in EVENTS:
        stage_args(by_id[cid])["event_type"] = new
    for cid, field, part, was, new, _why in FIELDS:
        fields = stage_args(by_id[cid]).setdefault("must_capture", {})
        fields[field] = re.sub(_word(was), new, fields[field]) if part == WORD else new
    data["eval_set_id"] = f"sellntell_golden_{VERSION}"
    data["name"] = f"SellNTell golden set {VERSION}"
    data["description"] = (data.get("description", "") + f" {VERSION}: the business's last answers and the key "
                           "errors the field analysis found (see the manifest).").strip()
    return data


def main() -> None:
    ap = argparse.ArgumentParser(description="Golden set v1.6 -> v1.7 (AIML-3338).")
    ap.add_argument("evalset", type=Path, help="golden_v1.evalset.json (v1.6)")
    ap.add_argument("out", type=Path, help="folder to write golden_v1.evalset.json (v1.7) and its manifest")
    args = ap.parse_args()
    raw = args.evalset.read_bytes()
    data = apply(json.loads(raw.decode("utf-8")))
    args.out.mkdir(parents=True, exist_ok=True)
    out = args.out / "golden_v1.evalset.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    manifest = {
        "version": VERSION, "file": out.name, "sha256": _norm_sha(out.read_bytes()),
        "from": {"version": "v1.6", "sha256": _norm_sha(raw)},
        "rule": RULE,
        "topics": [{"id": c, "campaign": t, "was": list(w), "becomes": list(n), "why": y} for c, t, w, n, y in TOPICS],
        "event_types": [{"id": c, "was": w, "becomes": n, "why": y} for c, w, n, y in EVENTS],
        "fields": [{"id": c, "field": f, "part": p, "was": w, "becomes": n, "why": y} for c, f, p, w, n, y in FIELDS],
        "made_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    (args.out / f"golden_{VERSION}.manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(f"written: {out}  ({len(TOPICS)} topics, {len(EVENTS)} event types, {len(FIELDS)} field values)")
    print(f"sha256 (line endings normalised): {manifest['sha256']}")


if __name__ == "__main__":
    main()
