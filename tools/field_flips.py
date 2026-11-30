"""Which must-capture values changed verdict between the committed scorer and
the working copy's -- read-only, no model calls. Prints case ids, field ids,
repeat numbers and verdicts only: never a key value or a model value.

    cd <repo>
    uv run python C:/tmp/field_flips.py <run> [<run> ...] [--old <commit>]

The old scorer is evals/agent_eval/score.py at <commit> (default HEAD); the
new one is the file in the working copy. Each saved record (raw_golden_r*.jsonl)
is compared with the key in evals/v1 the way score_case does: only where both
state a value (TP), contested and derived fields skipped.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, os.getcwd())
from evals.agent_eval.cases import DERIVED_FIELDS, load_cases  # noqa: E402
from evals.agent_eval.score import _stated, field_value_agrees  # noqa: E402


def old_scorer(commit: str):
    src = subprocess.run(["git", "show", f"{commit}:./evals/agent_eval/score.py"],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    path = Path(tempfile.mkdtemp()) / "old_score.py"
    path.write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("old_score", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.field_value_agrees


def main() -> None:
    args = sys.argv[1:]
    commit = "HEAD"
    if "--old" in args:
        i = args.index("--old")
        commit = args[i + 1]
        del args[i:i + 2]
    old = old_scorer(commit)
    cases = {c.id: c for c in load_cases(strict=False)}
    for run in args:
        flips = []
        total = Counter()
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
                    if not (_stated(want) and _stated(got)):
                        continue
                    a, b = old(fid, want, got), field_value_agrees(fid, want, got)
                    if a != b:
                        flips.append((fid, case.id, rep, "right" if a else "wrong", "right" if b else "wrong"))
                        total[(fid, "now right" if b else "now wrong")] += 1
        print(f"== {Path(run).name}: {len(flips)} values changed verdict ==")
        for fid, cid, rep, a, b in sorted(flips):
            print(f"   {fid} {cid} r{rep}: {a} -> {b}")
        for (fid, what), n in sorted(total.items()):
            print(f"   {fid} {what}: {n}")


if __name__ == "__main__":
    main()
