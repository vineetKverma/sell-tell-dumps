"""How often a captured U-01 / U-04 / U-07 / U-09 value lists more items
("; ") than the key, on saved runs, all repeats. Read-only, no model calls.
Prints case ids, repeats, fields and counts -- never a key value or a model
value.

    cd <repo>
    uv run python C:/tmp/extra_items.py <run> [<run> ...]
"""

from __future__ import annotations

import json
import os
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, os.getcwd())
from evals.agent_eval.cases import load_cases  # noqa: E402
from evals.agent_eval.score import score_case  # noqa: E402


def main() -> None:
    cases = {c.id: c for c in load_cases(strict=False)}
    for run in sys.argv[1:]:
        count, right, scored, rows = Counter(), Counter(), Counter(), []
        for raw in sorted(Path(run).glob("raw_golden_r*.jsonl")):
            rep = raw.stem.rsplit("_r", 1)[1]
            for line in raw.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                row = json.loads(line)
                case, rec = cases.get(row.get("id")), row.get("record")
                if case is None or rec is None:
                    continue
                for f in score_case(case, rec)["fields"]:
                    if "extra_items" not in f:
                        continue
                    scored[f["field"]] += 1
                    if f["extra_items"]:
                        count[f["field"]] += 1
                        right[f["field"]] += bool(f["value_ok"])
                        rows.append(f"{f['field']} {case.id} r{rep}: +{f['extra_items']} item(s), "
                                    f"{'right' if f['value_ok'] else 'wrong'}")
        print(f"== {Path(run).name}: captured values with more items than the key ==")
        for fid in sorted(scored):
            print(f"   {fid}: {count[fid]} of {scored[fid]} ({right[fid]} scored right)")
        for r in sorted(rows):
            print("   " + r)


if __name__ == "__main__":
    main()
