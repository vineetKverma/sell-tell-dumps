"""Topics the key says are 99 that one saved extract run gives a real code,
against earlier runs -- read-only, no model calls. Prints case ids, topic
numbers and codes, never a note, a title or a value. The runs must be scored
on the same key.

    cd <repo>
    uv run python C:/tmp/codes_moved.py evals/runs/<after> evals/runs/<before> [evals/runs/<before> ...]
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.getcwd())

from evals.extract_eval.run import set_cases

NONE_FITS = 99


def codes(run: Path, planned: dict) -> dict:
    """(case, topic number) -> (key code, [the model's codes over the repeats])"""
    out: dict = {}
    for raw in sorted(run.glob("raw_golden_r*.jsonl")):
        for line in raw.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            s, rec = row.get("score"), row.get("record") or {}
            if not s:
                continue
            got = {t["topic"]: t.get("disposition_code") for t in rec.get("topics", [])}
            for t in s["topics"]:
                if "code_ok" in t:
                    key = (row["id"], planned[row["id"]].index(t["topic"]) + 1)
                    out.setdefault(key, (t["expected_code"], []))[1].append(got.get(t["topic"]))
    return out


def main() -> None:
    runs = [Path(a) for a in sys.argv[1:]]
    if len(runs) < 2:  # noqa: PLR2004
        raise SystemExit(__doc__)
    keys = {r.name: json.loads((r / "summary.json").read_text(encoding="utf-8"))["sets"]["golden"]["key_sha256"]
            for r in runs}
    if len(set(keys.values())) != 1:
        raise SystemExit(f"runs scored on different keys: {keys}")
    planned = {c.id: list(c.planned_topics) for c in set_cases("golden")}
    after, before = codes(runs[0], planned), [codes(r, planned) for r in runs[1:]]
    print(f"key {next(iter(keys.values()))[:12]} | after {runs[0].name} | before "
          + ", ".join(r.name for r in runs[1:]) + "\n")
    for label, want in (("key 99, given a real code in the after run", True),
                        ("key 99, given a real code only before", False)):
        print(label + " (case, topic number: codes after | codes before, per run):")
        n = 0
        for key in sorted(after):
            code, cs = after[key]
            if code != NONE_FITS:
                continue
            real_after = any(c != NONE_FITS for c in cs)
            real_before = any(c != NONE_FITS for b in before for c in b.get(key, (0, []))[1])
            if real_after if want else (real_before and not real_after):
                n += 1
                print(f"  {key[0]} t{key[1]}: {','.join(map(str, cs))} | "
                      + " | ".join(",".join(map(str, b.get(key, (0, []))[1])) for b in before))
        print(f"  {n} topics\n")
    for name, run in (("after", after), *((r.name, b) for r, b in zip(runs[1:], before, strict=True))):
        k99 = [c == NONE_FITS for k, cs in run.values() if k == NONE_FITS for c in cs]
        real = [c == k for k, cs in run.values() if k != NONE_FITS for c in cs]
        print(f"{name}: key 99 right {sum(k99)}/{len(k99)}, real code right {sum(real)}/{len(real)}")


if __name__ == "__main__":
    main()
