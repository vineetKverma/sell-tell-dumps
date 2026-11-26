"""Which must-capture values changed verdict between two scorings of the SAME
extract() run (before and after a re-score) -- read-only, no model calls.

    cd <repo>
    uv run python C:/tmp/verdict_changes.py <run scored before> <the same run re-scored>
    uv run python C:/tmp/verdict_changes.py <before> <after> --values   + the key's and the model's
                                                                         values of the changed rows
                                                                         (screen only)

For the five fields of AIML-3346 (U-01, U-04, U-06, U-07, U-09), every case x
repeat row whose verdict differs:
  right -> wrong   the value counted right before, wrong now
  wrong -> right   the other way
  other            the outcome itself moved (the key's value went from stated to
                   not stated or back): missed / invented / right / wrong
Prints ids, counts and these fixed words only; --values adds the two values of
each changed row, for reading on screen, never to be saved or sent.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

FIELDS = ("U-01", "U-04", "U-06", "U-07", "U-09")
RUNS = Path("evals") / "runs"
WORDS = ("right -> wrong", "wrong -> right", "missed", "invented", "right", "wrong", "not stated",
         "changed", "rows", "before", "after", "repeats", "verdict", "of")


def load(run: str) -> list[list[dict]]:
    folder = Path(run) if Path(run).exists() else RUNS / run
    path = folder / "scores_golden.json"
    if not path.exists():
        raise SystemExit(f"{run}: no scores_golden.json")
    return json.loads(path.read_text(encoding="utf-8"))["cases"]


def verdict(f: dict | None) -> str:
    if f is None:
        return "not stated"
    if f["outcome"] == "TP":
        return "right" if f.get("value_ok") else "wrong"
    return {"FN": "missed", "FP": "invented"}.get(f["outcome"], "not stated")


def rows(reps) -> dict[tuple[int, str, str], dict]:
    out = {}
    for k, rep in enumerate(reps, 1):
        for s in rep:
            if not s:
                continue
            for f in s.get("fields") or []:
                if f["field"] in FIELDS:
                    out[(k, s["id"], f["field"])] = f
    return out


def _safe(text: str, names: tuple[str, ...]) -> str:
    rest = text
    for n in sorted(names, key=len, reverse=True):     # the longer name first: "<run>-v16" holds "<run>"
        rest = rest.replace(n, " ")
    for w in sorted(WORDS, key=len, reverse=True):
        rest = rest.replace(w, " ")
    rest = re.sub(r"\b(?:[A-Z]{2}-\d{3}|U-\d{2})\b", " ", rest)
    rest = re.sub(r"\b[rx]\d+\b", " ", rest)
    if re.sub(r"[\d\s=:;,()+|\-]", "", rest):
        raise SystemExit("internal: a line outside the fixed vocabulary; stopped without printing it")
    return text


def main(argv: list[str]) -> None:
    args = [a for a in argv if a != "--values"]
    if len(args) != 2:
        raise SystemExit(__doc__)
    names = tuple(args)
    before, after = load(args[0]), load(args[1])
    if len(before) != len(after):
        raise SystemExit("not the same run: the repeat counts differ")
    a, b = rows(before), rows(after)
    moves: dict[str, Counter] = defaultdict(Counter)
    by_case: dict[tuple[str, str, str], list[int]] = defaultdict(list)
    for key in sorted(set(a) | set(b)):
        va, vb = verdict(a.get(key)), verdict(b.get(key))
        if va != vb:
            k, cid, fid = key
            label = f"{va} -> {vb}"
            moves[fid][label] += 1
            by_case[(fid, cid, label)].append(k)
    print(_safe(f"before {args[0]}, after {args[1]}: {len(before)} repeats", names))
    for fid in FIELDS:
        total = sum(moves[fid].values())
        print(_safe(f"\n== {fid}: {total} rows changed verdict ==", names))
        for label, n in sorted(moves[fid].items()):
            print(_safe(f"  {label}: {n}", names))
        for (f2, cid, label), ks in sorted(by_case.items()):
            if f2 == fid:
                print(_safe(f"  {cid}: {label} x{len(ks)} (" + ", ".join(f"r{k}" for k in ks) + ")", names))
    if "--values" in argv:
        print("\n-- values of the changed rows (screen only) --")
        n = 0
        for (fid, cid, label), ks in sorted(by_case.items()):
            f = b.get((ks[0], cid, fid)) or a.get((ks[0], cid, fid))
            n += 1
            print(f"{n:2d}. {cid} {fid} {label}\n    key  : {f.get('expected')}")
            for k in ks:
                g = b.get((k, cid, fid)) or a.get((k, cid, fid))
                print(f"    model r{k}: {g.get('actual')}")


if __name__ == "__main__":
    main(sys.argv[1:])
