"""Two things from saved agent runs, read-only, no model calls; ids, codes,
scores and counts only (no note text, no summaries, no topic titles):

  1. each named run's verdict, problems, connection errors and its table
     against the committed baseline (from final_scores.json);
  2. from the 18 golden notes that mention a quote, only the topics where the
     key is 1 or some run saved code 1 (the rows Suresh asked about).

    cd <repo>
    uv run python C:/tmp/agent_results.py full-A full-B -- dev=full-C branch=full-D ... new=full-A new=full-B

Needs C:/tmp/quote_cases.py next to it.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import quote_cases as qc  # noqa: E402


def verdicts(names: list[str]) -> None:
    for name in names:
        folder = Path(name) if Path(name).exists() else qc.RUNS / name
        f = json.loads((folder / "final_scores.json").read_text(encoding="utf-8"))
        print(f"\n== {name}: VERDICT {f['verdict']} ==")
        print(f"  scored {f['scored']} of {f['cases']}; connection errors: {', '.join(f['connection_errors']) or 'none'};"
              f" no reply: {', '.join(f['no_reply']) or 'none'}; unjudged summaries: {f['unjudged_summaries']}")
        for p in f["problems"]:
            print(f"  problem: {p}")
        if f["regressed"]:
            print(f"  regressed: {', '.join(f['regressed'])}")
        for m, why in (f.get("excluded_from_verdict") or {}).items():
            print(f"  not in the verdict: {m} ({why})")
        print(f"  baseline: {f.get('baseline_run')}")
        for line in f.get("comparison") or []:
            print(f"  {line}")


def quote_rows(argv: list[str]) -> None:
    runs = []
    for a in argv:
        label, name = a.split("=", 1)
        runs.append((label, name, *qc.load(name)))
    print("\n== quote notes: topics where the key is 1 or a run saved code 1 ==")
    for n, (label, name, _, _) in enumerate(runs, 1):
        print(f"  r{n} {label:7} {name}")
    print(f"\n{'case':7} {'topic':>5} {'key':>4}  " + " ".join(f"r{n:<3}" for n in range(1, len(runs) + 1)))
    false1, true1, want1 = [0] * len(runs), [0] * len(runs), 0
    for cid in qc.CASES:
        first = next((s[cid] for _, _, s, _ in runs if cid in s), None)
        if first is None:
            continue
        for i in range(len(first.get("topics") or [])):
            key = qc.key_of(first, i)
            got = [qc.saved(s.get(cid), raw, cid, i) for _, _, s, raw in runs]
            want1 += key == "1"
            for r, g in enumerate(got):
                false1[r] += g == "1" and key != "1"
                true1[r] += g == "1" and key == "1"
            if key == "1" or "1" in got:
                print(f"{cid:7} {i + 1:>5} {key:>4}  " + " ".join(f"{g:<4}" for g in got))
    print(f"\nper run (topics with key 1: {want1}):")
    for n, (label, _, _, _) in enumerate(runs):
        print(f"  r{n + 1} {label:7} code 1 where the key is not 1: {false1[n]}; where the key is 1: {true1[n]}")


def main(argv: list[str]) -> None:
    if "--" not in argv:
        raise SystemExit(__doc__)
    cut = argv.index("--")
    verdicts(argv[:cut])
    quote_rows(argv[cut + 1:])


if __name__ == "__main__":
    main(sys.argv[1:])
