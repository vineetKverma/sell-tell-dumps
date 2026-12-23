"""What the saved extract runs cited for each topic the key says is 99 and the
run did not answer 99 -- read-only, no model calls. Prints case ids, topic
numbers, codes and sentence numbers, never a note, a title or a value.

    cd <repo>
    uv run python C:/tmp/key99_why.py evals/runs/<run> [evals/runs/<run> ...]

One line per wrong answer: the topic's status, the code, outcome_lines and
evidence_lines, and what the code check refused (``rejected``), if anything.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.getcwd())

from evals.extract_eval.run import set_cases

NONE_FITS = 99


def main() -> None:
    runs = [Path(a) for a in sys.argv[1:]]
    if not runs:
        raise SystemExit(__doc__)
    planned = {c.id: list(c.planned_topics) for c in set_cases("golden")}
    for run in runs:
        key = json.loads((run / "summary.json").read_text(encoding="utf-8"))["sets"]["golden"]["key_sha256"][:12]
        right, real, lines = [], [], []
        for n, raw in enumerate(sorted(run.glob("raw_golden_r*.jsonl")), 1):
            for text in raw.read_text(encoding="utf-8").splitlines():
                row = json.loads(text)
                if not row.get("score"):
                    continue
                got = {t["topic"]: t for t in (row.get("record") or {}).get("topics", [])}
                for t in row["score"]["topics"]:
                    if "code_ok" not in t:
                        continue
                    if t["expected_code"] != NONE_FITS:
                        real.append(t["code_ok"])
                        continue
                    right.append(t["code_ok"])
                    if t["code_ok"]:
                        continue
                    g = got.get(t["topic"], {})
                    refused = (row.get("rejected") or {}).get(t["topic"])
                    lines.append(f"  {row['id']} t{planned[row['id']].index(t['topic']) + 1} r{n}: "
                                 f"{g.get('status')}, code {g.get('disposition_code')}, "
                                 f"outcome_lines {g.get('outcome_lines')}, evidence_lines {g.get('evidence_lines')}, "
                                 f"rejected {refused}")
        print(f"{run.name} | key {key} | key 99 right {sum(right)}/{len(right)}, "
              f"real code right {sum(real)}/{len(real)}")
        print("\n".join(sorted(lines)) + "\n")


if __name__ == "__main__":
    main()
