"""AIML-3338 review: is the new contact clause behind the event-type changes
between the PR's run and the review's run? extract() only, no judge, only
the cases whose event type changed. Nothing in the repo changes. Prints case
ids, labels and counts, never a note or a value.

    cd <repo>
    uv run python C:/tmp/event_cases_probe.py --reference gs://<bucket>

Arms (the prompt as the repo has it is "review"):
  PR                    the prompt as in the PR
  review, PR contact    the review's prompt with the PR's contact clause
  review                the review's prompt
Rule, fixed before the run: if "review" is right on IN-011 and TR-004 (key
On-site visit, nobody named) in fewer repeats than "review, PR contact" by 4
or more of the 12, the contact clause is the cause and is reworded; otherwise
the changes are spread.
"""

from __future__ import annotations

import argparse
import importlib
import os
import sys

sys.path.insert(0, os.getcwd())

from app.extraction.reference import load_reference, open_store
from evals.extract_eval import run

ex = importlib.import_module("app.extraction.extract")
MODEL, THINKING = "gemini-3.8-flash", "low"
CASES = ("IN-003", "IN-009", "IN-011", "IS-005", "IS-007", "IS-008", "IS-010", "IS-014", "MH-006", "MH-013",
         "TR-004", "TR-011")
NOBODY_NAMED = ("IN-011", "TR-004")

CONTACT_REVIEW = '''there) -- but when the rep reached nobody at all, not even someone left unnamed, the
  contact is the person the rep came for ("Dana was out today"). Someone the rep gives
  neither a name nor a role for is not written here, but still counts as met for the
  event type and the contact outcome (U-02). Leave'''
CONTACT_PR = '''there) -- but when that leaves nobody, the contact is the person the rep came for ("Dana
  was out today"). Someone the rep gives neither a name nor a role for is not written
  here, but still counts as met for the event type and the contact outcome (U-02). Leave'''
ORDERS_REVIEW = '''code 2; one placed before it is code 10; one the customer will place later is not code
  2. A program or rebate sign-up is code 3. Codes 1 and 2 need the customer's positive
  response: when the customer refuses or objects, the reason's code wins over a quote or
  anything the rep did (too expensive is code 8), and a refusal with no reason that fits a
  code is code 3. When the rep states several positive outcomes, code 2 wins over code 1.'''
ORDERS_PR = '''code 2; one placed before it is code 10. Codes 1 and 2 need the customer's positive
  response: when the customer refuses or objects, the reason's code wins over a quote or
  anything the rep did (too expensive is code 8), and a refusal with no reason that fits a
  code is code 3. A program or rebate sign-up is code 3. When the rep states several
  positive outcomes, code 2 wins over code 1.'''


def swap(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise SystemExit("the prompt is not the one this probe was written for")
    return text.replace(old, new)


def arms() -> dict[str, tuple[str, str]]:
    rules, codes = ex.RULES, ex.CODES_RULE
    pr_rules = swap(rules, CONTACT_REVIEW, CONTACT_PR)
    return {"PR": (pr_rules, swap(codes, ORDERS_REVIEW, ORDERS_PR)),
            "review, PR contact": (pr_rules, codes),
            "review": (rules, codes)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reference", default=run.REFERENCE, help="gs://<bucket> or a folder")
    ap.add_argument("--repeats", type=int, default=6)
    args = ap.parse_args()
    if not args.reference:
        ap.error("pass --reference gs://<bucket>")
    variants = arms()
    ref = load_reference(open_store(args.reference))
    run._stop_on_other_codes(ref)
    cases = [c for c in run.set_cases("golden") if c.id in CASES]
    client = run._client("global")
    print(f"reference {ref.versions} | key {run.key_sha256('golden')[:12]} | {len(cases)} cases | "
          f"{args.repeats} repeats\n")
    right: dict = {}
    labels: dict = {}
    for name, (rules, codes) in variants.items():
        ex.RULES, ex.CODES_RULE = rules, codes      # build_prompt reads both on every call
        rows = [r for _ in range(args.repeats)
                for r in run.run_once(cases, ref.catalog, client, MODEL, ref.registry, None, THINKING,
                                      ref.dispositions, event_types=ref.event_types, versions=ref.versions)]
        for r in rows:
            s = r["score"]
            if s and s["event_type"]:
                right.setdefault((name, r["id"]), []).append(s["event_type"]["ok"])
                labels.setdefault((name, r["id"]), []).append((r["record"] or {}).get("event_type"))
        print(f"{name}: errors {sum(bool(r['error']) for r in rows)}", flush=True)
    print(f"\nEvent type right of {args.repeats}, per case (arm order: {' | '.join(variants)}):")
    for cid in CASES:
        counts = [sum(right.get((n, cid), [])) for n in variants]
        given = {lab for n in variants for lab in labels.get((n, cid), [])}
        print(f"  {cid}: " + " | ".join(map(str, counts)) + f"   labels given: {sorted(map(str, given))}")
    for n in variants:
        print(f"{n}: nobody-named cases right {sum(sum(right.get((n, c), [])) for c in NOBODY_NAMED)}"
              f"/{len(NOBODY_NAMED) * args.repeats}, all {sum(sum(v) for (a, _), v in right.items() if a == n)}"
              f"/{sum(len(v) for (a, _), v in right.items() if a == n)}")


if __name__ == "__main__":
    main()
