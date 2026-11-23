"""Does the quote rule's new wording move IN-008 (an order placed, key 2, no
quote in the note)? extract() only, 10 repeats with the rule before answers 5
and 6 and 10 with the rule as the code now has it. Nothing in the repo
changes; prints codes and counts only.

    cd <repo>
    uv run python C:/tmp/in008_probe.py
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
MODEL, THINKING, REPEATS, CASE = "gemini-3.8-flash", "low", 10, "IN-008"

NEW = ("A quote for that topic's products is code 1: one the rep gave,\n  one the customer asked for, or one the "
       "rep will send. A quote for other products, or\n  the rep asking the customer to order, is not code 1.")
OLD = ("A quote is code 1 only when the rep has already given the\n  customer a quote for that topic's products; "
       "a quote to be sent later, a quote for\n  other products, or the rep asking the customer to order is not "
       "code 1.")
assert NEW in ex.CODES_RULE, "the code does not have the new rule"
ARMS = {"rule before answers 5-6": ex.CODES_RULE.replace(NEW, OLD), "rule now": ex.CODES_RULE}
assert ARMS["rule before answers 5-6"] != ARMS["rule now"]


def main() -> None:
    catalog, registry, codes = load_catalog(GOLDEN_DIR), load_registry(run.REGISTRY), load_dispositions()
    client = run._client("global")
    case = next(c for c in run.set_cases("golden") if c.id == CASE)
    want = case.topics[0]

    def one(_):
        res = extract(case.note, case.planned_topics, case.vertical, fields_for(catalog, case.vertical),
                      client=client, model=MODEL, thinking=THINKING, dispositions=codes,
                      descriptions=registry.descriptions(case.planned_topics, case.vertical))
        if res.record is None:
            return "error"
        t = res.record["topics"][0]
        return f"{t.get('status')} {t.get('disposition_code')}"

    print(f"{CASE}: key {'discussed ' + str(want['disposition_code']) if want['discussed'] else 'not discussed'}; "
          f"{MODEL}, thinking {THINKING}, {REPEATS} repeats per arm")
    for arm, rule in ARMS.items():
        ex.CODES_RULE = rule
        with ThreadPoolExecutor(5) as pool:
            got = Counter(pool.map(one, range(REPEATS)))
        print(f"  {arm:24s} " + ", ".join(f"{k} x{n}" for k, n in got.most_common()))
    ex.CODES_RULE = ARMS["rule now"]


if __name__ == "__main__":
    main()
