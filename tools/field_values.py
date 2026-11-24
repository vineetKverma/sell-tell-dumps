"""The values behind every "needs reading" row of field_causes.py: for each
case and field, the key's value and each distinct model value with the
repeats that gave it. Read-only, no model calls. It prints values, so its
output is for the screen only: never saved into the repo or any document.

    cd <repo>
    uv run python C:/tmp/field_values.py <run>

Needs field_causes.py in the same folder.
"""

from __future__ import annotations

import os
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, os.getcwd())
import field_causes as fc  # noqa: E402


def main(argv: list[str]) -> None:
    if not argv:
        raise SystemExit(__doc__)
    notes = {c.id: fc.words(c.note) for c in fc.load_cases(fc.EVALSET, strict=False)}
    rows: dict[tuple[str, str], dict] = {}
    for rep in fc.load_run(argv[0]):
        for s in rep:
            if not s:
                continue
            for f in s.get("fields") or []:
                fid, o = f["field"], f["outcome"]
                if fid not in fc.FIELDS or o == "TN" or (o == "TP" and f.get("value_ok")):
                    continue
                rule, facts = fc.judge(fid, o, f["expected"], f["actual"], notes[s["id"]])
                if not rule.startswith(fc.READ):
                    continue
                r = rows.setdefault((fid, s["id"]), {"key": f["expected"], "got": defaultdict(int)})
                r["got"][f["actual"]] += 1
    n = 0
    for (fid, cid), r in sorted(rows.items()):
        n += 1
        print(f"{n:2d}. {cid} {fid}")
        print(f"    key  : {r['key']}")
        for got, k in sorted(r["got"].items(), key=lambda x: -x[1]):
            print(f"    model: {got}   (x{k})")
    print(f"\n{n} case and field pairs, {sum(sum(r['got'].values()) for r in rows.values())} rows")


if __name__ == "__main__":
    main(sys.argv[1:])
