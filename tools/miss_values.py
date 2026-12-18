"""What the model wrote for every must-capture field it got wrong in most
repeats of an extract() golden run, one line each -- read-only, no model
calls. Prints values, so it is for the screen only: never save the output.

    cd <repo>
    uv run python C:/tmp/miss_values.py <run>

A missed field has no model value and is not listed.
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

WIDTH = 150


def rows(cases_by_repeat: list) -> list[str]:
    wrong, answers = Counter(), defaultdict(Counter)
    for cases in cases_by_repeat:
        for s in filter(None, cases):
            for f in s["fields"]:
                if f["outcome"] == "TN" or (f["outcome"] == "TP" and f["value_ok"]):
                    continue
                item = (f["field"], s["id"])
                wrong[item] += 1
                if f["outcome"] != "FN":
                    answers[item][" ".join(str(f["actual"]).split())] += 1
    out = []
    for item in sorted(answers):
        if wrong[item] * 2 > len(cases_by_repeat):
            for text, n in answers[item].most_common():
                cut = text if len(text) <= WIDTH else text[:WIDTH] + "..."
                out.append(f"{item[0]} {item[1]} x{n}: {cut}")
    return out


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    path = Path("evals") / "runs" / sys.argv[1] / "scores_golden.json"
    lines = rows(json.loads(path.read_text(encoding="utf-8"))["cases"])
    print("\n".join(lines))
    print(f"\n{len(lines)} lines")


if __name__ == "__main__":
    main()
