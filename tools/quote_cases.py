"""What each agent run saved on every golden note that mentions a quote --
read-only, no model calls. Prints case ids, topic numbers, codes and counts
only: no note text, no summaries, no topic titles.

    cd <repo>
    uv run python C:/tmp/quote_cases.py dev=full-A norule=full-B norule=full-C branch=full-D ...

The 18 golden notes whose text has "quot" (quote, quoted, quoting). For each
of their topics: the key (a code, or ND for not discussed) and what each run
saved:
    a code   saved as discussed with that code
    ND       saved as not discussed
    --       left out of the record
    DUP      two rows;  NS  nothing staged;  ?  case not in the run
Then per run: code 1 where the key is not 1 (a false Create Opportunity: a
wrong code on a discussed topic, or a not-discussed topic claimed with code 1)
and code 1 where the key is 1, plus the run's disposition (right / scored) so
each run can be matched to its report.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RUNS = Path("evals") / "runs"
CASES = ("HL-001", "HL-005", "HL-012", "HS-002", "IN-007", "IS-001", "IS-007", "IS-009", "IS-013",
         "IS-014", "MH-003", "MH-006", "MH-010", "MH-011", "MH-013", "TR-004", "TR-008", "TR-012")
COVERAGE_REPLY = "I didn't get to that on this visit."


def norm(t):
    return " ".join(str(t or "").lower().split())


def load(run: str):
    folder = Path(run) if Path(run).exists() else RUNS / run
    scores = json.loads((folder / "scores.json").read_text(encoding="utf-8"))["cases"][0]
    raw = {}
    for line in (folder / "run1.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            raw[r["id"]] = r
    return {s["id"]: s for s in scores if s}, raw


def saved(score: dict | None, raw: dict, cid: str, i: int) -> str:
    if score is None:
        return "?"
    topics = score.get("topics") or []
    if i >= len(topics):
        return "?"
    t = topics[i]
    a = t["actual"]
    if a == "not staged":
        return "NS"
    if a == "duplicate rows":
        return "DUP"
    row = {}
    for r in ((raw.get(cid) or {}).get("final") or {}).get("topics") or []:
        if isinstance(r, dict) and norm(r.get("topic")) == norm(t["topic"]):
            row = r
    if a == "discussed":
        code = t.get("actual_code", row.get("disposition_code"))
        return str(code)
    return "ND" if row else "--"


def key_of(score: dict, i: int) -> str:
    t = score["topics"][i]
    return str(t["expected_code"]) if "expected_code" in t else "ND"


def coverage(raw: dict, cid: str) -> int:
    lines = (raw.get(cid) or {}).get("transcript") or []
    return sum(1 for who, text in lines if who == "rep (sent)" and str(text).startswith(COVERAGE_REPLY))


def main(argv: list[str]) -> None:
    if not argv or any("=" not in a for a in argv):
        raise SystemExit(__doc__)
    runs = []
    for a in argv:
        label, name = a.split("=", 1)
        runs.append((label, name, *load(name)))
    print("runs:")
    for n, (label, name, scores, _) in enumerate(runs, 1):
        disc = [t for s in scores.values() for t in s.get("topics") or [] if "code_ok" in t]
        print(f"  r{n} {label:7} {name}: disposition {sum(t['code_ok'] for t in disc)}/{len(disc)}")

    print(f"\n{'case':7} {'topic':>5} {'key':>4}  " + " ".join(f"r{n:<3}" for n in range(1, len(runs) + 1))
          + "  coverage replies")
    false1 = [0] * len(runs)
    true1 = [0] * len(runs)
    want1 = 0
    for cid in CASES:
        first = next((s[cid] for _, _, s, _ in runs if cid in s), None)
        if first is None:
            print(f"{cid:7} not in any run")
            continue
        for i in range(len(first.get("topics") or [])):
            key = key_of(first, i)
            got = [saved(s.get(cid), raw, cid, i) for _, _, s, raw in runs]
            want1 += key == "1"
            for r, g in enumerate(got):
                if g == "1" and key != "1":
                    false1[r] += 1
                if g == "1" and key == "1":
                    true1[r] += 1
            cov = "/".join(str(coverage(raw, cid)) for _, _, _, raw in runs)
            print(f"{cid:7} {i + 1:>5} {key:>4}  " + " ".join(f"{g:<4}" for g in got) + f"  {cov}")

    print(f"\nper run (topics with key 1 among these notes: {want1}):")
    for n, (label, name, _, _) in enumerate(runs):
        print(f"  r{n + 1} {label:7} code 1 where the key is not 1: {false1[n]}; code 1 where the key is 1: "
              f"{true1[n]} of {want1}")


if __name__ == "__main__":
    main(sys.argv[1:])
