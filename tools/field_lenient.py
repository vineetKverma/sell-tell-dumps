"""Which values the scorer counts as RIGHT, and how: the same text, or one
text found inside the other. Read-only, no model calls. For the five fields
of AIML-3346 (U-01, U-04, U-06, U-07, U-09).

    cd <repo>
    uv run python C:/tmp/field_lenient.py <run>            ids and counts only
    uv run python C:/tmp/field_lenient.py <run> --values   + the values of the
                                                           flagged rows (screen only)

Needs field_causes.py in the same folder.

Every right value gets one match class, after the scorer's own cleaning:
  same text                    the two values are equal
  model's value inside key's   the model said less than the key
  key's value inside model's   the model said more than the key

and, where they hold, these flags (a right value can have several):
  a key slot missing           a slot the key fills (U-01's "unknown" counts as
                               empty) has content words the model's value lacks
  orders/approves differs      U-01: the key says orders, approves or neither,
                               and the model's value says another of those or none
  model adds words not in the note
                               the model's value has content words the note lacks
Flagged rows are the ones a stricter scorer could turn wrong. --values prints
the key's value and the model's value for each of them; nothing else.
"""

from __future__ import annotations

import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, os.getcwd())
import field_causes as fc  # noqa: E402
from evals.agent_eval.score import _DIMENSION, _same_number, _within  # noqa: E402

MATCH = ("same text", "model's value inside key's", "key's value inside model's")
FLAGS = ("a key slot missing", "orders/approves differs", "model adds words not in the note")
HEADS = ("right", "flagged", "no flag", "run", "repeats")


def clean(v) -> str:
    a = _same_number(_DIMENSION.sub(r"\1x", fc.norm(v)))
    return re.sub(r"[^\w$%./-]+", " ", a).strip()


def match_class(want, got) -> str:
    a, b = clean(want), clean(got)
    if a == b:
        return MATCH[0]
    if _within(b, a):
        return MATCH[1]
    return MATCH[2]


def third_in_text(v) -> str:
    """orders / approves / neither as said anywhere in the value, or none."""
    ws = fc.words(v)
    found = [w for w in fc.THIRD if fc._w(w) in ws or fc._w(w[:-1]) in ws]
    return found[0] if len(found) == 1 else ("several" if found else "none")


def flags(fid: str, want, got, note: set[str]) -> list[str]:
    out = []
    ks = fc.slots(want)
    if len(ks) > 1:
        filled = [s for i, s in enumerate(ks) if fc._key_fills(fid, i, s)
                  and not (fid == "U-01" and i == 2)]
        gw = fc.words(got)
        if any(not fc.within(fc.content(fid, s), gw) for s in filled):
            out.append(FLAGS[0])
        if fid == "U-01" and len(ks) >= 3 and fc._key_fills(fid, 2, ks[2]):
            if fc.third_word(ks[2]) != third_in_text(got):
                out.append(FLAGS[1])
    if not fc.within(fc.content(fid, got), note):
        out.append(FLAGS[2])
    return out


def _safe(text: str, run: str) -> str:
    rest = text.replace(run, " ")
    for s in sorted(MATCH + FLAGS + HEADS, key=len, reverse=True):
        rest = rest.replace(s, " ")
    rest = re.sub(r"\b(?:[A-Z]{2}-\d{3}|U-\d{2})\b", " ", rest)
    rest = re.sub(r"\bx\d+\b", " ", rest)
    if re.sub(r"[\d\s=:;,()+]", "", rest):
        raise SystemExit("internal: a line outside the fixed vocabulary; stopped without printing it")
    return text


def main(argv: list[str]) -> None:
    args = [a for a in argv if a != "--values"]
    if not args:
        raise SystemExit(__doc__)
    run = args[0]
    notes = {c.id: fc.words(c.note) for c in fc.load_cases(fc.EVALSET, strict=False)}
    reps = fc.load_run(run)
    by_match: dict[str, Counter] = defaultdict(Counter)
    by_flag: dict[str, Counter] = defaultdict(Counter)
    right: Counter = Counter()
    flagged_cases: dict[tuple[str, str], Counter] = defaultdict(Counter)
    values: dict[tuple[str, str], dict] = {}
    for rep in reps:
        for s in rep:
            if not s:
                continue
            for f in s.get("fields") or []:
                fid = f["field"]
                if fid not in fc.FIELDS or f["outcome"] != "TP" or not f.get("value_ok"):
                    continue
                right[fid] += 1
                m = match_class(f["expected"], f["actual"])
                by_match[fid][m] += 1
                fl = flags(fid, f["expected"], f["actual"], notes[s["id"]])
                for x in fl:
                    by_flag[fid][x] += 1
                if fl:
                    label = "; ".join(fl)
                    flagged_cases[(fid, s["id"])][label] += 1
                    v = values.setdefault((fid, s["id"]), {"key": f["expected"], "got": Counter()})
                    v["got"][f["actual"]] += 1
                else:
                    by_flag[fid]["no flag"] += 1

    print(_safe(f"run {run}: {len(reps)} repeats", run))
    for fid in fc.FIELDS:
        print(_safe(f"\n== {fid}: right {right[fid]} ==", run))
        print(_safe("  " + ", ".join(f"{m} {by_match[fid][m]}" for m in MATCH), run))
        print(_safe("  " + ", ".join(f"{x} {by_flag[fid][x]}" for x in FLAGS + ("no flag",)), run))
        for (f2, cid), c in sorted(flagged_cases.items()):
            if f2 == fid:
                print(_safe(f"  {cid}: " + "; ".join(f"{lab} x{k}" for lab, k in sorted(c.items())), run))

    if "--values" in argv:
        print("\n-- values of the flagged rows (screen only) --")
        for n, ((fid, cid), v) in enumerate(sorted(values.items()), 1):
            print(f"{n:2d}. {cid} {fid}\n    key  : {v['key']}")
            for got, k in v["got"].most_common():
                print(f"    model: {got}   (x{k})")


if __name__ == "__main__":
    main(sys.argv[1:])
