"""Whether two scorings of the same golden run give every item the same
verdict -- read-only, no model calls. Prints counts and case ids only.

    cd <repo>
    uv run python C:/tmp/same_scores.py <run folder> <copy re-scored with new code>

Compares, repeat by repeat and case by case: the event type, each topic's
status and code, and each field's outcome and value verdict.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def verdicts(folder: str) -> dict:
    out = {}
    cases = json.loads((Path(folder) / "scores_golden.json").read_text(encoding="utf-8"))["cases"]
    for r, rep in enumerate(cases):
        for s in filter(None, rep):
            e = s.get("event_type") or {}
            out[(r, s["id"], "event")] = e.get("ok")
            for n, t in enumerate(s["topics"], 1):
                out[(r, s["id"], f"topic {n}")] = (t["status_ok"], t.get("code_ok"))
            for f in s["fields"]:
                out[(r, s["id"], f["field"])] = (f["outcome"], f.get("value_ok"))
    return out


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    a, b = verdicts(sys.argv[1]), verdicts(sys.argv[2])
    keys = set(a) | set(b)
    differ = sorted(k for k in keys if a.get(k) != b.get(k))
    print(f"{len(keys)} items, {len(differ)} differ")
    for r, cid, part in differ:
        print(f"  repeat {r + 1} {cid} {part}")


if __name__ == "__main__":
    main()
