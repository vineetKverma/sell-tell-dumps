"""Every miss of an extract() golden run beside earlier runs scored on the same
key -- read-only, no model calls. Prints case ids, field ids, topic numbers,
codes, event-type labels and counts only: never a note, a title or a value.

    cd <repo>
    uv run python C:/tmp/miss_table.py --new <run> --old <run> [<run> ...]

Per part (event type, topic status, disposition, each must-capture field): the
share right in each set, then a line per case that is not right in every
repeat of the new run, or that differs from the old runs. "NEW" marks a case
wrong in most new repeats and right in most old ones; "FIXED" the other way.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

RUNS = Path("evals") / "runs"
KIND = {"FN": "missed", "FP": "invented"}


def folder(run: str) -> Path:
    path = Path(run) if Path(run).exists() else RUNS / run
    if not (path / "scores_golden.json").exists():
        raise SystemExit(f"{run}: no scores_golden.json")
    return path


def key_of(run: str) -> str:
    return json.loads((folder(run) / "summary.json").read_text(encoding="utf-8"))["sets"]["golden"]["key_sha256"]


def answers(runs: list[str]) -> dict:
    """part -> item -> [right?, what was answered] over every repeat of the runs."""
    out: dict = defaultdict(lambda: defaultdict(list))
    for run in runs:
        for cases in json.loads((folder(run) / "scores_golden.json").read_text(encoding="utf-8"))["cases"]:
            for s in filter(None, cases):
                if s["event_type"]:
                    e = s["event_type"]
                    out["event type"][s["id"]].append((e["ok"], f"key {e['expected']}, got {e['actual']}"))
                for n, t in enumerate(s["topics"], 1):
                    item = f"{s['id']} topic {n}"
                    out["topic status"][item].append((t["status_ok"], f"key {t['expected']}, got {t['actual']}"))
                    if "code_ok" in t:
                        out["disposition"][item].append(
                            (t["code_ok"], f"key {t['expected_code']}, got {t.get('actual_code')}"))
                for f in s["fields"]:
                    if f["outcome"] != "TN":
                        wrong = KIND.get(f["outcome"], "wrong value")
                        out[f["field"]][s["id"]].append((f["outcome"] == "TP" and bool(f["value_ok"]), wrong))
                    else:                      # nothing stated, nothing given: right, not listed
                        out[f["field"]][s["id"]].append((None, ""))
    return out


def tally(rows: list) -> tuple[int, int]:
    scored = [ok for ok, _ in rows if ok is not None]
    return sum(scored), len(scored)


def wrongs(rows: list) -> str:
    got = Counter(what for ok, what in rows if ok is False)
    return "; ".join(f"{what} x{n}" for what, n in got.most_common()) or "all right"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--new", nargs="+", required=True)
    ap.add_argument("--old", nargs="+", required=True)
    args = ap.parse_args()
    keys = {key_of(r) for r in args.new + args.old}
    if len(keys) > 1:
        raise SystemExit("the runs were scored on different keys; re-score copies of them first")
    new, old = answers(args.new), answers(args.old)
    print(f"key {keys.pop()[:12]} | new {' '.join(args.new)} | old {' '.join(args.old)}")
    order = ["event type", "topic status", "disposition"]
    for part in order + sorted((set(new) | set(old)) - set(order)):
        n, o = ([r for rows in side[part].values() for r in rows] for side in (new, old))
        if all(tally(side)[0] == tally(side)[1] for side in (n, o)):      # nothing scored, or all right
            continue
        kinds = ""
        if part not in order:
            kinds = " | " + " | ".join(
                f"{name}: " + ", ".join(f"{k} {Counter(w for ok, w in rows if ok is False)[k]}"
                                        for k in ("missed", "invented", "wrong value"))
                for name, rows in (("new", n), ("old", o)))
        (nr, nn), (or_, on) = tally(n), tally(o)
        print(f"\n== {part}: new {nr}/{nn}, old {or_}/{on}{kinds}")
        for item in sorted(set(new[part]) | set(old[part])):
            a, b = new[part][item], old[part][item]
            bad_a, bad_b = (sum(ok is False for ok, _ in r) for r in (a, b))
            most_a, most_b = bad_a * 2 > len(a), bad_b * 2 > len(b)
            if bad_a or most_b:
                mark = "NEW  " if most_a and not most_b else "FIXED" if most_b and not most_a else "     "
                print(f"  {mark} {item}: new wrong {bad_a}/{len(a)} ({wrongs(a)}) | "
                      f"old wrong {bad_b}/{len(b)} ({wrongs(b)})")


if __name__ == "__main__":
    main()
