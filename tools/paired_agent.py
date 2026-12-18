"""extract() against the agent, item by item on the same key -- read-only, no
model calls. Prints case ids, topic numbers and counts only.

    cd <repo>
    uv run python C:/tmp/paired_agent.py --agent <rescore folder> ... --extract <run> ...

A run folder holds scores.json (agent) or scores_golden.json (extract). For
event type, topic status, disposition and faithfulness: the share right over
all repeats, then each item counted once, right when more than half of its
repeats are, and an exact two-sided sign test on the items where the two
differ. Must-capture fields: the agent fills none, so only extract()'s are given.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from math import comb
from pathlib import Path

RUNS = Path("evals") / "runs"
PARTS = ("event type", "topic status", "disposition", "faithfulness")


def repeats(run: str) -> list[list[dict]]:
    folder = Path(run) if Path(run).exists() else RUNS / run
    path = next((folder / f for f in ("scores.json", "scores_golden.json") if (folder / f).exists()), None)
    if path is None:
        raise SystemExit(f"{run}: no scores.json or scores_golden.json")
    return json.loads(path.read_text(encoding="utf-8"))["cases"]


def key_of(run: str) -> str:
    folder = Path(run) if Path(run).exists() else RUNS / run
    final = folder / "final_scores.json"
    if final.exists():
        return json.loads(final.read_text(encoding="utf-8"))["dataset_sha256"]
    return json.loads((folder / "summary.json").read_text(encoding="utf-8"))["sets"]["golden"]["key_sha256"]


def collect(runs: list[str]) -> dict:
    out: dict = {p: defaultdict(list) for p in PARTS}
    for run in runs:
        for cases in repeats(run):
            for s in filter(None, cases):
                if s["event_type"]:
                    out["event type"][s["id"]].append(bool(s["event_type"]["ok"]))
                if s.get("faithful") is not None:
                    out["faithfulness"][s["id"]].append(bool(s["faithful"]))
                for n, t in enumerate(s["topics"], 1):
                    out["topic status"][f"{s['id']} t{n}"].append(bool(t["status_ok"]))
                    if "code_ok" in t:
                        out["disposition"][f"{s['id']} t{n}"].append(bool(t["code_ok"]))
    return out


def sign_test(b: int, c: int) -> float:
    n, k = b + c, min(b, c)
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def share(items: dict) -> str:
    flat = [ok for v in items.values() for ok in v]
    return f"{sum(flat)}/{len(flat)} = {100 * sum(flat) / len(flat):.1f}%" if flat else "n/a"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--agent", nargs="+", required=True)
    ap.add_argument("--extract", nargs="+", required=True)
    args = ap.parse_args()
    keys = {key_of(r) for r in args.agent + args.extract}
    if len(keys) > 1:
        raise SystemExit("the runs were scored on different keys; re-score them first")
    agent, extract = collect(args.agent), collect(args.extract)
    print(f"key {keys.pop()[:12]} | agent: {len(args.agent)} runs | extract(): {' '.join(args.extract)}\n")
    for part in PARTS:
        a, e = agent[part], extract[part]
        both = sorted(set(a) & set(e))
        right_a = {k: sum(a[k]) * 2 > len(a[k]) for k in both}
        right_e = {k: sum(e[k]) * 2 > len(e[k]) for k in both}
        only_e = [k for k in both if right_e[k] and not right_a[k]]
        only_a = [k for k in both if right_a[k] and not right_e[k]]
        print(f"== {part}: agent {share(a)} | extract() {share(e)}")
        print(f"   paired over {len(both)}: both right {sum(right_a[k] and right_e[k] for k in both)}, only extract() "
              f"{len(only_e)}, only the agent {len(only_a)}, neither "
              f"{sum(not right_a[k] and not right_e[k] for k in both)}; p = {sign_test(len(only_e), len(only_a)):.4f}")
        print(f"   only the agent right: {', '.join(only_a) or 'none'}")
        print(f"   only extract() right: {', '.join(only_e) or 'none'}")


if __name__ == "__main__":
    main()
