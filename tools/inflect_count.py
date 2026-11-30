"""Would development's free-worded U-04 / U-07 answers score differently if
the scorer read a category's inflected forms ("backordered", "damaged",
"mispicked", "placed an order", "created a quote")? Read-only, no model
calls. Prints case ids, repeats, the field and the inflected catalog form
found -- never a key value or a model value.

    cd <repo>
    uv run python C:/tmp/inflect_count.py <run> [<run> ...]

For each value scored wrong (key and answer both stated), the answer's
inflected forms are rewritten to the category ("door damaged" -> "door
damage") and the value is scored again with the same scorer. Also counts
answers of any field that start with "no," and score wrong (the internal
review's interjection case).
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, os.getcwd())
from evals.agent_eval.cases import DERIVED_FIELDS, load_cases  # noqa: E402
from evals.agent_eval.score import _stated, field_value_agrees  # noqa: E402

# inflected form -> the category it would be
FORMS = [
    (re.compile(r"\bback[\s-]?order(?:ed|ing)\b", re.I), "backorder", "backordered"),
    (re.compile(r"\bdamag(?:ed|ing)\b", re.I), "damage", "damaged"),
    (re.compile(r"\bmis[\s-]?pick(?:ed|ing)\b", re.I), "mispick", "mispicked"),
    (re.compile(r"\b(?:placed|placing|place)\s+(?:an?\s+|the\s+|their\s+|his\s+|her\s+)?orders?\b", re.I),
     "order placed", "placed an order"),
    (re.compile(r"\b(?:created|creating|create|sent|gave)\s+(?:an?\s+|the\s+)?quotes?\b", re.I),
     "quote created", "created a quote"),
]


def main() -> None:
    cases = {c.id: c for c in load_cases(strict=False)}
    for run in sys.argv[1:]:
        found, moves, nos = [], Counter(), []
        wrong = Counter()
        for raw in sorted(Path(run).glob("raw_golden_r*.jsonl")):
            rep = raw.stem.rsplit("_r", 1)[1]
            for line in raw.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                row = json.loads(line)
                case, rec = cases.get(row.get("id")), row.get("record")
                if case is None or rec is None:
                    continue
                got_fields = rec.get("must_capture") or {}
                for fid, want in case.fields.items():
                    if fid in DERIVED_FIELDS or fid in case.contested:
                        continue
                    got = got_fields.get(fid)
                    if not (_stated(want) and _stated(got)) or field_value_agrees(fid, want, got):
                        continue
                    if re.match(r"\s*no\s*,", str(got), re.I):
                        nos.append(f"{fid} {case.id} r{rep}")
                    if fid not in ("U-04", "U-07"):
                        continue
                    wrong[fid] += 1
                    forms, text = [], str(got)
                    for pattern, cat, label in FORMS:
                        if pattern.search(text):
                            forms.append(label)
                            text = pattern.sub(cat, text)
                    if forms:
                        now = field_value_agrees(fid, want, text)
                        moves[(fid, now)] += 1
                        found.append(f"{fid} {case.id} r{rep}: {', '.join(forms)} -> "
                                     f"{'would be right' if now else 'still wrong'}")
        print(f"== {Path(run).name}: wrong U-04 {wrong['U-04']}, U-07 {wrong['U-07']}; "
              f"{len(found)} hold an inflected category ==")
        for f in found:
            print("   " + f)
        for fid in ("U-04", "U-07"):
            print(f"   {fid}: would be right {moves[(fid, True)]}, still wrong {moves[(fid, False)]}")
        print(f"   answers starting 'no,' scored wrong: {len(nos)}" + (f" ({', '.join(nos)})" if nos else ""))


if __name__ == "__main__":
    main()
