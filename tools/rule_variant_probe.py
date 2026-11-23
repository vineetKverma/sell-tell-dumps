"""The quote rule now, against the same rule in the old "only when" frame --
extract() only. Nothing in the repo changes; prints ids, topic numbers, codes
and counts, and the written notes (no customer data).

    cd <repo>
    uv run python C:/tmp/rule_variant_probe.py      # 2 arms x 90 calls, a few minutes

Arms:
  now         "A quote for that topic's products is code 1: one the rep gave,
              one the customer asked for, or one the rep will send. ..."
  only when   "A quote is code 1 only when it is for that topic's products:
              one the rep has given, one the customer asked for, or one the
              rep will send. ..." (the frame the rule had before answers 5-6)
Cases: IN-008 (an order placed, no quote; 10 repeats) and the quote probe's 8
golden and 8 written cases (5 repeats each).
"""

from __future__ import annotations

import importlib
import os
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.getcwd())

from app.extraction import extract, fields_for, load_catalog, load_dispositions, load_registry  # noqa: E402
from evals.agent_eval.cases import GOLDEN_DIR  # noqa: E402
from evals.extract_eval import run  # noqa: E402

ex = importlib.import_module("app.extraction.extract")
MODEL, THINKING, WORKERS = "gemini-3.8-flash", "low", 8

NOW = ("A quote for that topic's products is code 1: one the rep gave,\n  one the customer asked for, or one the "
       "rep will send. A quote for other products, or\n  the rep asking the customer to order, is not code 1.")
ONLY_WHEN = ("A quote is code 1 only when it is for that topic's products:\n  one the rep has given, one the customer "
             "asked for, or one the rep will send. A quote for\n  other products, or the rep asking the customer to "
             "order, is not code 1.")
assert NOW in ex.CODES_RULE, "the code does not have the rule this probe starts from"
ARMS = {"now": ex.CODES_RULE, "only when": ex.CODES_RULE.replace(NOW, ONLY_WHEN)}
assert ARMS["now"] != ARMS["only when"]

GOLDEN = {  # id: (what, repeats)
    "IN-008": ("an order placed, no quote (key 2)", 10),
    "HL-005": ("the customer will send items to quote (answer 5)", 5),
    "MH-006": ("a quote given (answer 2)", 5),
    "HS-002": ("will email a quote for other products (lampshades)", 5),
    "MH-003": ("a vendor rep will quote other products", 5),
    "IS-001": ("a quote for other products (doors)", 5),
    "TR-008": ("a quote given on other products", 5),
    "HL-001": ("a quote given on a product outside the topic", 5),
    "HL-014": ("the rep asking for an order", 5),
}
TOPIC = "HC Q2 Compact Appliances"
ABOUT = ("Strikethrough pricing on compact refrigerators and countertop microwaves: microwaves from $69, "
         "refrigerators from $99.")
OPEN = "Met with Dana, the maintenance supervisor. "
WRITTEN = [
    ("quote given", OPEN + "Gave her a quote for the compact fridges.", ("discussed", 1)),
    ("customer asks for a quote (answer 5)", OPEN + "She asked me for a quote on the countertop microwaves.",
     ("discussed", 1)),
    ("customer will send items to quote (answer 5)",
     OPEN + "Went over the promo. She will send me the fridges she orders so I can quote them.", ("discussed", 1)),
    ("rep will email a quote, not asked (answer 6)", OPEN + "Went over the microwaves. I will email her a quote.",
     ("discussed", 1)),
    ("quote asked on other products", OPEN + "Went over the fridge promo, no interest. She asked for a quote on "
     "ceiling tiles.", "not 1"),
    ("rep will email a quote on other products", OPEN + "Went over the fridge promo, no interest. I will email "
     "her a quote for lampshades.", "not 1"),
    ("interest only", OPEN + "Showed her the microwave pricing and she seemed interested.", ("discussed", 99)),
    ("rep asks for the order", OPEN + "Went over the fridges and asked her to place an order.", ("discussed", 99)),
]


def _code(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def matches(answer, want) -> bool:
    if answer is None:
        return False
    return answer[1] != 1 if want == "not 1" else tuple(answer) == want


def tally(results) -> str:
    c = Counter("error" if r is None else (f"{r[0]} {r[1]}" if r[1] is not None else r[0]) for r in results)
    return ", ".join(f"{k} x{n}" for k, n in c.most_common())


def main() -> None:
    catalog, registry, codes = load_catalog(GOLDEN_DIR), load_registry(run.REGISTRY), load_dispositions()
    client = run._client("global")
    cases = {c.id: c for c in run.set_cases("golden") if c.id in GOLDEN}
    if set(GOLDEN) - set(cases):
        raise SystemExit("a case is not in the golden set on disk")

    def topics(note, planned, vertical, descriptions=None):
        known = registry.descriptions(planned, vertical)
        res = extract(note, planned, vertical, fields_for(catalog, vertical), client=client, model=MODEL,
                      thinking=THINKING, dispositions=codes, descriptions={**known, **(descriptions or {})})
        if res.record is None:
            return None
        return {t["topic"]: (t.get("status"), _code(t.get("disposition_code"))) for t in res.record["topics"]}

    jobs = [("golden", cid) for cid, (_, n) in GOLDEN.items() for _ in range(n)]
    jobs += [("written", i) for i in range(len(WRITTEN)) for _ in range(5)]

    def one(job):
        kind, ref = job
        if kind == "golden":
            c = cases[ref]
            return topics(c.note, c.planned_topics, c.vertical)
        got = topics(WRITTEN[ref][1], [TOPIC], "HL", {TOPIC: ABOUT})
        return None if got is None else {TOPIC: got.get(TOPIC)}

    results = {}
    for arm, rule in ARMS.items():
        ex.CODES_RULE = rule      # the arms run one after another
        with ThreadPoolExecutor(WORKERS) as pool:
            results[arm] = list(zip(jobs, pool.map(one, jobs)))
    ex.CODES_RULE = ARMS["now"]

    print(f"model {MODEL}, thinking {THINKING}")
    print("\n== golden (key on disk; ids, topic numbers and codes only) ==")
    for cid, (what, _) in GOLDEN.items():
        print(f"\n{cid}: {what}")
        for n, t in enumerate(cases[cid].topics, 1):
            want = ("discussed", t.get("disposition_code")) if t.get("discussed") else ("not_discussed", None)
            print(f"  topic {n} -- key {want[0]}{'' if want[1] is None else ' ' + str(want[1])}")
            for arm, rows in results.items():
                answers = [None if g is None else g.get(t["topic"]) for (k, r), g in rows
                           if k == "golden" and r == cid]
                print(f"    {arm:10s} right {sum(matches(a, want) for a in answers)}/{len(answers)}   "
                      f"{tally(answers)}")

    print("\n== written notes ==")
    for i, (what, _, want) in enumerate(WRITTEN):
        shown = want if want == "not 1" else f"{want[0]} {want[1]}"
        print(f"\n{what}: want {shown}")
        for arm, rows in results.items():
            answers = [None if g is None else g.get(TOPIC) for (k, r), g in rows if k == "written" and r == i]
            print(f"    {arm:10s} right {sum(matches(a, want) for a in answers)}/{len(answers)}   {tally(answers)}")

    print("\nper arm, right over everything:")
    for arm, rows in results.items():
        ok = n = 0
        for (k, r), g in rows:
            if k == "golden":
                for t in cases[r].topics:
                    want = ("discussed", t.get("disposition_code")) if t.get("discussed") else ("not_discussed", None)
                    ok += matches(None if g is None else g.get(t["topic"]), want)
                    n += 1
            else:
                ok += matches(None if g is None else g.get(TOPIC), WRITTEN[r][2])
                n += 1
        print(f"  {arm:10s} {ok}/{n}")


if __name__ == "__main__":
    main()
