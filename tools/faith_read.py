"""Why the judge flags a case's summaries, in every repeat -- read-only, no
model calls. Prints case ids, repeat and statement numbers, and counts only:
no note text, no summary, no statement (unless --show, for reading on the
dev screen; never in a screenshot).

    cd <repo>/sell-n-tell
    uv run python C:/tmp/faith_read.py <run> [CASE ...] [--show]

With no CASE: every case the judge flagged in all repeats. For each
statement the judge called unsupported:
  words     its content words (three letters or more, common words left out)
  in note   the share of those words the note has
  new       how many it has that the note does not
  where     the summary it comes from: exec (the visit summary) or topic N,
            by the most words shared; "?" when neither shares any
  reading   "note states it" (in note >= 90%: likely the judge's call),
            "adds words" (new >= 2: likely the summary's overreach),
            else "read it"
"""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

RUNS = Path("evals") / "runs"
COMMON = frozenset("the and for with that this they them their was were are has have had not but from "
                   "about will would can could all any its our out off also into over than then there "
                   "when what who which said says she her his him you your".split())


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9$']+", (text or "").lower()) if len(w) >= 3 and w not in COMMON}


def main(argv: list[str]) -> int:
    show = "--show" in argv
    args = [a for a in argv if a != "--show"]
    if not args:
        raise SystemExit(__doc__)
    folder = Path(args[0]) if Path(args[0]).exists() else RUNS / args[0]
    sys.path.insert(0, ".")
    from evals.agent_eval.cases import load_cases
    notes = {c.id: c.note for c in load_cases(strict=False)}
    rows = defaultdict(dict)                     # id -> repeat -> row
    for raw in sorted(folder.glob("raw_golden_r*.jsonl")):
        rep = int(re.search(r"_r(\d+)\.jsonl$", raw.name).group(1))
        for line in raw.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            rows[row["id"]][rep] = row
    reps = max((len(r) for r in rows.values()), default=0)
    wanted = args[1:] or sorted(i for i, r in rows.items() if len(r) == reps and all(
        (x.get("score") or {}).get("faithful") is False for x in r.values()))
    print(f"{folder.name}: {reps} repeats; cases: {', '.join(wanted) or 'none'}")
    for cid in wanted:
        note = words(notes.get(cid, ""))
        flagged = sum((x.get("score") or {}).get("faithful") is False for x in rows[cid].values())
        print(f"\n{cid}: flagged {flagged}/{len(rows[cid])}")
        for rep, row in sorted(rows[cid].items()):
            rec = row.get("record") or {}
            parts = [("exec", rec.get("executive_summary"))] + [
                (f"topic {n}", t.get("summary")) for n, t in enumerate(rec.get("topics") or [], 1)]
            for k, claim in enumerate((row.get("score") or {}).get("unsupported") or [], 1):
                w = words(claim)
                inside = len(w & note) / len(w) if w else 1.0
                new = w - note
                best = max(parts, key=lambda p: len(w & words(p[1])), default=("?", ""))
                where = best[0] if w & words(best[1]) else "?"
                reading = ("note states it" if inside >= 0.9 else "adds words" if len(new) >= 2 else "read it")
                print(f"  r{rep} #{k}  words={len(w):2}  in note={inside:4.0%}  new={len(new)}  "
                      f"where={where:8}  {reading}")
                if show:
                    print(f"      statement: {claim}\n      new words: {', '.join(sorted(new))}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
