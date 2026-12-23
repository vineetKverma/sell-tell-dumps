"""Is the drop on topics the key says are 99 spread, or the prompt? The same
call as the golden run (run_once: schema, fields, descriptions, one note per
call), judge off, same day, more repeats. Nothing in the repo changes. Prints
case ids, topic numbers, codes and sentence numbers, never a note, a title or
a value.

    cd <repo>
    uv run python C:/tmp/key99_probe.py --reference gs://<bucket>

Arms:
  before            RULES and CODES_RULE of --before (origin/master)
  final             the prompt in the working tree
  final RULES only  final RULES with the before CODES_RULE
  final CODES only  before RULES with the final CODES_RULE
  no catch-all      final without "a refusal with no reason that fits a code is code 3"
  no positive line  final without "Codes 1 and 2 need the customer's positive response"
The first two run every note with a coded topic; the others only the notes
with a topic the key says is 99.

Rule, fixed before the run:
- The drop is spread if final is within 5 points (the harness's band) of
  before on key 99; beyond that it is the prompt's.
- A topic is worse when final has it wrong in at least 3 more of 10 repeats
  than before (the same share for other --repeats). A sentence is behind it
  when taking the sentence out removes at least half of those extra misses.
"""

from __future__ import annotations

import argparse
import ast
import importlib
import os
import subprocess
import sys
from datetime import datetime

sys.path.insert(0, os.getcwd())

from app.extraction.reference import load_reference, open_store
from evals.extract_eval import run

ex = importlib.import_module("app.extraction.extract")
MODEL, THINKING, NONE_FITS, BAND, WORSE = "gemini-3.8-flash", "low", 99, 5.0, 0.3
FILE = "./app/extraction/extract.py"
CATCH_ALL = ''', and a refusal with no reason that fits a
  code is code 3.'''
POSITIVE = '''Codes 1 and 2 need the customer's positive
  response: when the customer'''


def swap(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise SystemExit("the prompt is not the one this probe was written for")
    return text.replace(old, new)


def rules_at(ref: str) -> tuple[str, str]:
    """RULES and CODES_RULE as a git ref has them, read from the source, not run."""
    source = subprocess.run(["git", "show", f"{ref}:{FILE}"], capture_output=True, check=True).stdout.decode("utf-8")
    found = {t.id: ast.literal_eval(node.value) for node in ast.parse(source).body if isinstance(node, ast.Assign)
             for t in node.targets if isinstance(t, ast.Name) and t.id in ("RULES", "CODES_RULE", "RULES_INTRO")}
    if found.get("RULES_INTRO") != ex.RULES_INTRO:
        raise SystemExit(f"{ref}: RULES_INTRO differs, the arms would not be comparable")
    if found["CODES_RULE"] == ex.CODES_RULE:
        raise SystemExit(f"{ref} already has this CODES_RULE: not the prompt before the PR")
    return found["RULES"].replace("\r\n", "\n"), found["CODES_RULE"].replace("\r\n", "\n")


def answers(rows: list[dict], planned: dict, n: int, out: dict) -> None:
    """(case, topic number) -> (key code, [(right, code or status, outcome lines, repeat)])"""
    for row in rows:
        if not row["score"]:
            continue
        got = {t["topic"]: t for t in (row["record"] or {}).get("topics", [])}
        for t in row["score"]["topics"]:
            if "code_ok" in t:
                g = got.get(t["topic"], {})
                code = g.get("disposition_code")
                item = (row["id"], planned[row["id"]].index(t["topic"]) + 1)
                out.setdefault(item, (t["expected_code"], []))[1].append(
                    (t["code_ok"], g.get("status") if code is None else code, g.get("outcome_lines"), n))


def share(arm: dict, want_99: bool) -> tuple[int, int]:
    oks = [a[0] for code, got in arm.values() if (code == NONE_FITS) == want_99 for a in got]
    return sum(oks), len(oks)


def misses(arm: dict, item: tuple) -> float:
    got = arm.get(item, (None, []))[1]
    return sum(not a[0] for a in got) / len(got) if got else 0.0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reference", default=run.REFERENCE, help="gs://<bucket> or a folder")
    ap.add_argument("--before", default="origin/master", help="the git ref with the prompt before the PR")
    ap.add_argument("--repeats", type=int, default=10)
    args = ap.parse_args()
    if not args.reference:
        ap.error("pass --reference gs://<bucket>")
    old_rules, old_codes = rules_at(args.before)
    new_rules, new_codes = ex.RULES, ex.CODES_RULE
    arms = {"before": (old_rules, old_codes), "final": (new_rules, new_codes),
            "final RULES only": (new_rules, old_codes), "final CODES only": (old_rules, new_codes),
            "no catch-all": (new_rules, swap(new_codes, CATCH_ALL, ".")),
            "no positive line": (new_rules, swap(new_codes, POSITIVE, "When the customer"))}
    ref = load_reference(open_store(args.reference))
    run._stop_on_other_codes(ref)
    golden, client = run.set_cases("golden"), run._client("global")
    planned = {c.id: list(c.planned_topics) for c in golden}
    # which notes have a coded topic, by the scorer's own rule, not a second reading of the key
    coded = {c.id: [t["expected_code"] for t in run.score_row(c, None, True)["topics"] if "code_ok" in t]
             for c in golden}
    all_coded = [c for c in golden if coded[c.id]]
    only_99 = [c for c in golden if NONE_FITS in coded[c.id]]
    print(f"key99-{datetime.now():%Y%m%d-%H%M%S} | reference {ref.versions} | key {run.key_sha256('golden')[:12]} | "
          f"before {args.before} | {args.repeats} repeats | {len(all_coded)} notes with a coded topic, "
          f"{len(only_99)} with a key-99 topic\n")
    print("| arm | key 99 right | real code right | errors |\n|---|---|---|---|")
    result: dict = {}
    for name, (rules, codes) in arms.items():
        ex.RULES, ex.CODES_RULE = rules, codes      # build_prompt reads both on every call
        cases, out, errors = all_coded if name in ("before", "final") else only_99, {}, 0
        calls = 0
        for n in range(1, args.repeats + 1):
            rows = run.run_once(cases, ref.catalog, client, MODEL, ref.registry, None, THINKING, ref.dispositions,
                                event_types=ref.event_types, versions=ref.versions)
            errors += sum(bool(r["error"]) for r in rows)
            calls += len(rows)
            answers(rows, planned, n, out)
        result[name] = out
        (a, b), (c, d) = share(out, True), share(out, False)
        real = f"{c}/{d}" if name in ("before", "final") else "-"
        print(f"| {name} | {a}/{b} ({100 * a / max(b, 1):.1f}%) | {real} | {errors} |", flush=True)
        if errors > run.MAX_ERROR_RATE * calls:
            first = next((r["error"] for r in rows if r["error"]), "").split(":")[0]
            raise SystemExit(f"INVALID: {errors} of {calls} calls failed in '{name}' (last kind: {first}); no verdict")
    before, final = result["before"], result["final"]
    (a, b), (c, d) = share(before, True), share(final, True)
    drop = 100 * a / max(b, 1) - 100 * c / max(d, 1)
    print(f"\nKey 99, before minus final: {drop:.1f} points -> {'the prompt' if drop > BAND else 'spread'} "
          f"(band {BAND:.0f})")
    # what a 3-repeat run of the final prompt can show: each block of 3 repeats on its own
    for name in ("before", "final"):
        blocks = [sum(x[0] for code, got in result[name].values() if code == NONE_FITS for x in got
                      if lo <= x[3] < lo + 3) for lo in range(1, args.repeats - 1, 3)]
        print(f"  {name}, key 99 right in each block of 3 repeats: {blocks}")
    print("\nTopics not right in every repeat of some arm: misses per arm (code or status x times)")
    for item in sorted(set(before) | set(final)):
        shown = []
        for name, arm in result.items():
            wrong = [x for x in arm.get(item, (None, []))[1] if not x[0]]
            kinds = sorted({str(x[1]) for x in wrong})
            shown.append(f"{name} " + (", ".join(f"{k} x{sum(str(x[1]) == k for x in wrong)}" for k in kinds) or "0")
                         if item in arm else f"{name} -")
        if any(misses(arm, item) for arm in result.values()):
            code = (final.get(item) or before.get(item))[0]
            extra = misses(final, item) - misses(before, item)
            behind = ""
            if code == NONE_FITS and extra >= WORSE - 1e-9:
                out_of = [n for n in ("final RULES only", "final CODES only", "no catch-all", "no positive line")
                          if misses(final, item) - misses(result[n], item) >= extra / 2 - 1e-9]
                behind = f" | WORSE; gone or halved in: {', '.join(out_of) or 'none'}"
            print(f"  {item[0]} t{item[1]} key {code}: " + " | ".join(shown) + behind)
    print("\nOutcome lines cited for a wrong code on a key-99 topic (arm: code from sentences, times)")
    for name in ("before", "final"):
        for item, (code, got) in sorted(result[name].items()):
            if code == NONE_FITS:
                cites = [f"{x[1]} from {x[2]}" for x in got if not x[0]]
                for c_ in sorted(set(cites)):
                    print(f"  {name} {item[0]} t{item[1]}: {c_} x{cites.count(c_)}")


if __name__ == "__main__":
    main()
