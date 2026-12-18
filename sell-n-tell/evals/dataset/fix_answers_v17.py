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
IS-005 and TR-004 stay as they are (no interaction mentioned). A Meeting with
no contact outcome (U-02) is "spoke with contact" since v1.3
(fix_contact_outcome.py), so IS-010, IS-011 and IS-014 get it too; MH-013's
is contested.

Fields (D-108, D-127):
- IS-014 U-06: the key kept the note's misspelling; the model spells it
  right, so the same objection never matched (as HS-005 in v1.6).
- IN-011, MH-002 U-06: the note states an objection the key left out.
- TR-001 U-09: the key kept a date relative to another sentence ("the week
  before that"); the date the note gives, resolved.
- IN-001 U-07: the only category key written as a comma list; "; " between
  items, as every other several-item key.

The product manager's later answers (D-144, D-148, D-154):
- An order placed before the visit has no commercial outcome (U-04) and its
  topic is code 10: IN-008 (code 2 and "order placed" before). HL-009, HS-012
  and HS-014 already leave U-04 blank.
- TR-001's "start to order" is an agreement to order from now on, not an
  order placed in the visit: no U-04.
- The contact (U-01) is every customer person the rep spoke with, one item
  each. Six keys joined two or more names in one item; four left out a person
  the rep met or spoke with. No name is written in this file: a joined item is
  split from the key's own value, and a missing person is read from the note
  at a fixed place, each checked against a sha256 of the reviewed text.
- A quote plus a contract elsewhere (code 4) or a refusal: no key note has
  one, so no key change.

- When the rep reached nobody, the contact is the person the visit was for:
  HL-007, HS-006, HS-010, HS-013, IS-004, IS-007, TR-003 and TR-015 already
  say so, so no key change.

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
LABELS = {2: "Order Placed", 5: "Buying from preferred vendor already",
          7: "Does not meet brand/property guidelines", 10: "Customer recently purchased related item(s)",
          99: "Outcome not covered - needs manual review"}
# (id, campaign, (discussed, code) was, (discussed, code) becomes, why)
TOPICS = [
    ("MH-002", "2026 Q2 MF Season Refrigerators", (True, 7), (True, 5),
     "answer 7: another brand chosen by the owners is code 5"),
    ("IN-013", "IN Priority Essentials", (False, None), (True, 99),
     "answer 8: other products, the usual ones unavailable, count as discussed; no code fits"),
    ("IN-008", "2026 Q2 Everyday Essentials - IND", (True, 2), (True, 10),
     "an order placed before the visit is code 10, not 2"),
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
    ("IN-008", "U-04", None, "order placed", None, "the order was placed before the visit: its topic is code 10"),
    ("TR-001", "U-04", None, "order placed", None, "an agreement to start ordering, not an order placed in the visit"),
    *((cid, "U-02", None, None, "spoke with contact", "now a Meeting: the v1.3 rule for a Meeting with no outcome")
      for cid in ("IS-010", "IS-011", "IS-014")),
]
# U-01, one item per person the rep spoke with. (id, sha256[:12] of the v1.6
# value, why): the value's names, joined by "," or "and", become one item each.
SPLIT = [
    ("HL-003", "e0444636e5d5", "two people the rep spoke with, one item"),
    ("HL-004", "0fe28002404a", "two people the rep spoke with, one item"),
    ("IN-010", "3bf29c7b3f97", "seven people the rep met, one item"),
    ("MH-012", "a8eb752b4820", "two people the rep spoke with, one item"),
    ("MH-014", "48907877139b", "two people the rep met, one item"),
    ("TR-006", "3f892b3a2291", "two people the rep met, one item"),
]
# (id, sha256[:12] of the v1.6 value, (start, end) of the name in the note,
# sha256[:12] of that name, role, authority, why): a person added as an item.
ADD = [
    ("HS-005", "c30f00c5a673", (19, 24), "626928c4f868", "", "unknown", "the rep met both"),
    ("MH-015", "713255faf103", (22, 26), "11607c3b3c59", "pm", "unknown", "the rep met both"),
    ("MH-004", "5b191b0ef809", (33, 37), "8b49a459569b", "regional Maintenance Supervisor", "unknown",
     "called the rep about the program"),
    ("MH-011", "813a49dbe5dd", (180, 186), "b1f6d1241c57", "", "orders", "gave the rep the PO"),
]
RULE = ("Answers 3 and 7: another brand or vendor preferred, by the customer or its owners, is code 5; code 7 only "
        "for a stated brand or property guideline. Answer 8: other products of the campaign's own kind, talked "
        "about because the usual ones are unavailable, are discussed. Event type: Meeting if the rep mentions "
        "interacting with anyone, named or not. An order placed before the visit: no U-04, code 10. U-01: every "
        "customer person the rep spoke with, one item each; the person the visit was for when the rep reached nobody. "
        "Field values in the shape the prompt and scorer use.")


def _norm_sha(raw: bytes) -> str:
    return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()


def _word(word: str) -> str:
    return r"(?<!\w)" + re.escape(word) + r"(?!\w)"


def _sha12(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _contact(name: str, role: str, authority: str) -> str:
    return f"{name} |{' ' + role if role else ''} | {authority}"


_NAMES = re.compile(r"\s*,\s*(?:and\s+)?|\s+and\s+")


def _split(value: str) -> str:
    """ "A, B and C | role | authority" -> one item per name, the same role and
    authority on each."""
    names, role, authority = (part.strip() for part in value.split("|"))
    return "; ".join(_contact(n, role, authority) for n in _NAMES.split(names) if n)


def _note(case: dict) -> str:
    return case["conversation"][0]["user_content"]["parts"][0]["text"]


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


def _contact_problems(by_id: dict) -> list[str]:
    out = []
    for cid, sha, _why in SPLIT:
        if cid not in by_id:
            continue
        value = (stage_args(by_id[cid]).get("must_capture") or {}).get("U-01")
        if not isinstance(value, str) or _sha12(value) != sha:
            out.append(f"{cid} U-01: not the reviewed value")
        elif value.count("|") != 2 or len(_split(value).split("; ")) < 2:  # noqa: PLR2004 - three parts
            out.append(f"{cid} U-01: not several names in one item")
    for cid, sha, (start, end), name_sha, _role, _auth, _why in ADD:
        if cid not in by_id:
            continue
        value = (stage_args(by_id[cid]).get("must_capture") or {}).get("U-01")
        if not isinstance(value, str) or _sha12(value) != sha:
            out.append(f"{cid} U-01: not the reviewed value")
        if _sha12(_note(by_id[cid])[start:end]) != name_sha:
            out.append(f"{cid}: the note is not the reviewed one")
    return out


def check(data: dict) -> list[str]:
    """Every reason not to apply, before anything is changed."""
    if data.get("eval_set_id") != SOURCE_SET_ID:
        return [f"expected {SOURCE_SET_ID}, got {data.get('eval_set_id')!r}: reviewed against v1.6 only"]
    by_id = {c["eval_id"]: c for c in data["eval_cases"]}
    ids = {row[0] for rows in (TOPICS, EVENTS, FIELDS, SPLIT, ADD) for row in rows}
    return ([f"{cid}: not in the set" for cid in sorted(ids - set(by_id))]
            + _topic_problems(by_id) + _event_problems(by_id) + _field_problems(by_id)
            + _contact_problems(by_id))


def apply(data: dict) -> dict:
    problems = check(data)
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
    for cid, _sha, _why in SPLIT:
        fields = stage_args(by_id[cid])["must_capture"]
        fields["U-01"] = _split(fields["U-01"])
    for cid, _sha, (start, end), _name_sha, role, authority, _why in ADD:
        fields = stage_args(by_id[cid])["must_capture"]
        fields["U-01"] += "; " + _contact(_note(by_id[cid])[start:end], role, authority)
    data["eval_set_id"] = f"sellntell_golden_{VERSION}"
    data["name"] = f"SellNTell golden set {VERSION}"
    data["description"] = (data.get("description", "") + f" {VERSION}: the business's last answers and the key "
                           "errors the field analysis found (see the manifest).").strip()
    return data


def _u01(data: dict, cid: str) -> str:
    return next(stage_args(c)["must_capture"]["U-01"] for c in data["eval_cases"] if c["eval_id"] == cid)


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
        "contacts": [{"id": c, "was_sha256_12": h, "becomes": _u01(data, c), "why": y}
                     for c, h, *_, y in (*SPLIT, *ADD)],
        "made_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    (args.out / f"golden_{VERSION}.manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(f"written: {out}  ({len(TOPICS)} topics, {len(EVENTS)} event types, {len(FIELDS)} field values, "
          f"{len(SPLIT) + len(ADD)} contacts)")
    print(f"sha256 (line endings normalised): {manifest['sha256']}")


if __name__ == "__main__":
    main()
