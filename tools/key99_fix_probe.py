"""Wording fixes for the key-99 drop key99_probe.py put on the prompt (IS-001
given code 1, IS-002 not discussed). extract() as the golden run calls it,
judge off. Nothing in the repo changes. Prints case ids, topic numbers, codes
and counts, never a golden note, a title or a value. Needs key99_probe.py in
the same folder.

    cd <repo>
    uv run python C:/tmp/key99_fix_probe.py --reference gs://<bucket>

Arms:
  final          the prompt in the working tree
  interest       final, plus "interest alone is code 99" after the quote rule
  refusal        interest, and "Codes 1 and 2 need the customer's positive response" taken
                 out: a refusal still wins over a quote, a positive word is no reason for code 1
  refusal+range  refusal, without "; a different product range still does not" (the
                 rule already says a related but different product does not count)
Every arm runs the golden notes with a coded topic (10 repeats) and nine
made-up notes (5 times each), one for each answer the wording could break.

Rule, fixed before the run. An arm passes when all hold:
- key 99 right in at least 143 of 160 (within 5 points of the 151 the prompt
  before the PR had in key99_probe.py);
- real codes right in at least 127 of 130 (final had 130);
- every made-up note is right in at least 4 of 5, or as often as with final where final
  has fewer.
Of the arms that pass, the one that changes least (the order above) is taken.
If none passes, the prompt stays and the cost is stated in the PR.
"""

from __future__ import annotations

import argparse
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

sys.path.insert(0, os.getcwd())

from key99_probe import MODEL, NONE_FITS, POSITIVE, THINKING, answers, ex, misses, share, swap

from app.extraction import fields_for
from app.extraction.reference import load_reference, open_store
from evals.extract_eval import run

WRITTEN_REPEATS, WORKERS = 5, 8
KEY_99_MIN, REAL_MIN, WRITTEN_MIN = 143 / 160, 127 / 130, 4      # shares: a failed call is left out
QUOTE_END = "the rep asking the customer to order, is not code 1."
INTEREST = (" Interest alone -- looking at a product,\n  liking it, asking about it, or taking it to someone "
            "else to decide -- is code 99.")
RANGE = "; a different product range still does not"
TOPIC, ABOUT = "Hand Dryer Upgrade", "Savings on wall-mounted electric hand dryers for restrooms."
# (what it checks, note, code; None: the topic is not discussed)
WRITTEN = [
    ("interest only", "Met with Dana about the hand dryers. She pulled one up on her phone and said it looked "
     "nice.", 99),
    ("will ask someone", "Went over the hand dryer savings with Dana. She will talk to her boss about it.", 99),
    ("liked, wants a quote", "Showed Dana the hand dryers. She liked them and asked me for a quote.", 1),
    ("quote, too expensive", "Gave Dana a quote on the hand dryers. She said they are too expensive.", 8),
    ("refused, no reason", "Offered Dana the hand dryers. She said no thanks.", 3),
    ("sign-up", "Dana signed up for the hand dryer rebate program while I was there.", 3),
    ("ordered", "Dana ordered four hand dryers while I was there.", 2),
    ("another range", "Met with Dana about floor mats. She wants to see more of them.", None),
    ("substitute models", "The usual hand dryers are out of stock, so Dana and I looked at two other hand dryer "
     "models.", 99),
]


def arms() -> dict[str, tuple[str, str]]:
    interest = swap(ex.CODES_RULE, QUOTE_END, QUOTE_END + INTEREST)
    refusal = swap(interest, POSITIVE, "When the customer")
    return {"final": (ex.RULES, ex.CODES_RULE), "interest": (ex.RULES, interest), "refusal": (ex.RULES, refusal),
            "refusal+range": (swap(ex.RULES, RANGE, ""), refusal)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reference", default=run.REFERENCE, help="gs://<bucket> or a folder")
    args = ap.parse_args()
    if not args.reference:
        ap.error("pass --reference gs://<bucket>")
    repeats, variants = 10, arms()
    ref = load_reference(open_store(args.reference))
    run._stop_on_other_codes(ref)
    golden, client = run.set_cases("golden"), run._client("global")
    planned = {c.id: list(c.planned_topics) for c in golden}
    cases = [c for c in golden if any("code_ok" in t for t in run.score_row(c, None, True)["topics"])]
    print(f"key99fix-{datetime.now():%Y%m%d-%H%M%S} | reference {ref.versions} | "
          f"key {run.key_sha256('golden')[:12]} | {len(cases)} notes x {repeats}, {len(WRITTEN)} made-up x "
          f"{WRITTEN_REPEATS}\n")
    print("| arm | key 99 right | real code right | made-up right (of 5, in order) | errors | verdict |\n"
          "|---|---|---|---|---|---|", flush=True)
    result: dict = {}
    base: list[int] = []
    for name, (rules, codes) in variants.items():
        ex.RULES, ex.CODES_RULE = rules, codes      # build_prompt reads both on every call
        out, errors, calls = {}, 0, 0
        for n in range(1, repeats + 1):
            rows = run.run_once(cases, ref.catalog, client, MODEL, ref.registry, None, THINKING, ref.dispositions,
                                event_types=ref.event_types, versions=ref.versions)
            errors, calls = errors + sum(bool(r["error"]) for r in rows), calls + len(rows)
            answers(rows, planned, n, out)

        def one(note):
            return run.extract(note, [TOPIC], "HL", fields_for(ref.catalog, "HL"), client=client, model=MODEL,
                               event_types=ref.event_types, versions=ref.versions, descriptions={TOPIC: ABOUT},
                               dispositions=ref.dispositions, thinking=THINKING)

        with ThreadPoolExecutor(WORKERS) as pool:
            got = list(pool.map(one, [w[1] for w in WRITTEN for _ in range(WRITTEN_REPEATS)]))
        errors, calls = errors + sum(bool(g.error) for g in got), calls + len(got)
        made = []
        for i, (_, _, want) in enumerate(WRITTEN):
            topics = [g.record["topics"][0] if g.record else {"status": "failed", "disposition_code": None}
                      for g in got[i * WRITTEN_REPEATS:(i + 1) * WRITTEN_REPEATS]]
            made.append([t["status"] if t["disposition_code"] is None else t["disposition_code"] for t in topics
                         if t["status"] != ("discussed" if want else "not_discussed")
                         or t["disposition_code"] != want])
        result[name] = (out, made)
        if errors > run.MAX_ERROR_RATE * calls:
            print(f"INVALID: {errors} of {calls} calls failed in '{name}'; no verdict")
            raise SystemExit(2)
        (a, b), (c, d) = share(out, True), share(out, False)
        right = [WRITTEN_REPEATS - len(m) for m in made]
        base = base or right                        # final runs first
        ok = a / max(b, 1) >= KEY_99_MIN and c / max(d, 1) >= REAL_MIN and all(
            n >= min(WRITTEN_MIN, f) for n, f in zip(right, base, strict=True))
        print(f"| {name} | {a}/{b} | {c}/{d} | {' '.join(map(str, right))} | {errors} | "
              f"{'passes' if ok else 'fails'} |", flush=True)
    print("\nMade-up notes, in order, with the wrong answers per arm:")
    for i, (what, _, want) in enumerate(WRITTEN):
        print(f"  {what} (want {'not discussed' if want is None else want}): "
              + " | ".join(f"{n} {','.join(map(str, made[i])) or 'all right'}" for n, (_, made) in result.items()))
    print("\nGolden topics wrong in some arm: misses per arm (code or status x times)")
    for item in sorted({k for out, _ in result.values() for k in out}):
        if not any(misses(out, item) for out, _ in result.values()):
            continue
        shown = []
        for name, (out, _) in result.items():
            wrong = [str(x[1]) for x in out.get(item, (0, []))[1] if not x[0]]
            shown.append(f"{name} " + (", ".join(f"{k} x{wrong.count(k)}" for k in sorted(set(wrong))) or "0"))
        code = next(out[item][0] for out, _ in result.values() if item in out)
        print(f"  {item[0]} t{item[1]} key {code}{' (99)' if code == NONE_FITS else ''}: " + " | ".join(shown))


if __name__ == "__main__":
    main()
