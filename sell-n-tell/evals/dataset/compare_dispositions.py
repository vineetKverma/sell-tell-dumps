"""Disposition codes, case by case, between two sets of runs (agent or
extract). Ids and codes only -- no note text.

    uv run python -m evals.dataset.compare_dispositions --old <run> ... --new <run> ...

A run is a folder under evals/runs/ holding scores.json (an agent run, or a
re-score folder such as baseline-r1/rescore-full) or scores_golden.json (an
extract run). Every repeat in the file counts as one run. For each set, per run on
average: codes scored and right; misses by (expected -> actual); the code-1
over-use the AIML-2928 cue change targeted (expected 99, chose 1); 99 chosen
where another code was right (the cost the 99 guidance could add); and the
topics that flipped right -> wrong or wrong -> right between the sets.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

RUNS = Path(__file__).resolve().parents[1] / "runs"


def repeats(run: str) -> list[list[tuple[str, str, object, object, bool]]]:
    """Per repeat: (case id, topic, expected code, actual code, right) for every scored code."""
    folder = RUNS / run
    path = next((folder / f for f in ("scores.json", "scores_golden.json") if (folder / f).exists()), None)
    if path is None:
        raise SystemExit(f"{run}: no scores.json or scores_golden.json")
    return [[(s["id"], t["topic"], t.get("expected_code"), t.get("actual_code"), bool(t["code_ok"]))
             for s in cases for t in s["topics"] if "code_ok" in t]
            for cases in json.loads(path.read_text(encoding="utf-8"))["cases"]]


def summarise(runs: list[str]):
    rows = [rep for run in runs for rep in repeats(run)]
    n = len(rows)
    if n == 0 or not any(rows):
        raise SystemExit(f"no scored codes in {', '.join(runs)} (an extract run needs --dispositions)")
    right, total = 0, 0
    misses, over_1, over_99 = Counter(), 0, 0
    per_topic: dict[tuple[str, str], list[bool]] = defaultdict(list)
    for rep in rows:
        for cid, topic, want, got, ok in rep:
            total += 1
            right += ok
            per_topic[(cid, topic)].append(ok)
            if not ok:
                misses[f"{want} -> {got}"] += 1
                over_1 += str(want) == "99" and str(got) == "1"
                over_99 += str(got) == "99" and str(want) != "99"
    return {"runs": n, "total": total / n, "right": right / n, "misses": misses, "n": n,
            "over_1": over_1 / n, "over_99": over_99 / n, "per_topic": per_topic}


def main() -> None:
    ap = argparse.ArgumentParser(description="Compare disposition codes between two sets of runs.")
    ap.add_argument("--old", nargs="+", required=True)
    ap.add_argument("--new", nargs="+", required=True)
    args = ap.parse_args()
    old, new = summarise(args.old), summarise(args.new)
    for label, s in (("old", old), ("new", new)):
        rate = s["right"] / s["total"] if s["total"] else 0
        print(f"{label}: {s['runs']} runs | per run: {s['right']:.1f} of {s['total']:.1f} codes right ({rate:.1%})"
              f" | 99 expected, chose 1: {s['over_1']:.1f} | chose 99, another was right: {s['over_99']:.1f}")
        top = ", ".join(f"{k} x{v / s['n']:.1f}" for k, v in s["misses"].most_common(6))
        print(f"     misses per run (expected -> chosen): {top}")
    def majority(v):
        return sum(v) * 2 > len(v)
    shared = set(old["per_topic"]) & set(new["per_topic"])
    fixed = sorted(k for k in shared if not majority(old["per_topic"][k]) and majority(new["per_topic"][k]))
    broke = sorted(k for k in shared if majority(old["per_topic"][k]) and not majority(new["per_topic"][k]))
    print(f"\nright in most new runs, wrong in most old ({len(fixed)}): " + "; ".join(f"{c} {t}" for c, t in fixed))
    print(f"wrong in most new runs, right in most old ({len(broke)}): " + "; ".join(f"{c} {t}" for c, t in broke))


if __name__ == "__main__":
    main()
