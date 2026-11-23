"""The quote rule as the code now has it (the business's answers 2, 5 and 6: a
quote for that topic's products is code 1, given, asked for or to be sent; a
quote for other products, or asking for an order, is not) -- extract() only,
5 repeats per case. Nothing in the repo changes.

    cd <repo>
    uv run python C:/tmp/quote_probe.py --dry      # check the script, no calls
    uv run python C:/tmp/quote_probe.py            # 80 calls, a few minutes

Golden cases: scored against the key on disk; only ids, topic numbers, codes
and counts are printed, never note text. Written cases: short notes with no
customer data, whose answer is set by how they are written.
Results go to evals/runs/probe-<time>/results.json (git-ignored).
"""

from __future__ import annotations

import json
import os
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

sys.path.insert(0, os.getcwd())

import importlib  # noqa: E402

from app.extraction import extract, fields_for, load_catalog, load_dispositions, load_registry  # noqa: E402
from evals.agent_eval.cases import GOLDEN_DIR  # noqa: E402
from evals.extract_eval import run  # noqa: E402

ex = importlib.import_module("app.extraction.extract")   # the module, not the function
MODEL, THINKING, WORKERS, REPEATS = "gemini-3.8-flash", "low", 8, 5
CALLS = Counter()

RULE = ("A quote for that topic's products is code 1: one the rep gave, one the customer asked for, "
        "or one the rep will send. A quote for other products, or the rep asking the customer to order, "
        "is not code 1.")
assert RULE in " ".join(ex.CODES_RULE.split()), "the code does not have the rule this probe is for"

GOLDEN = {
    "HL-005": "the customer will send items to quote (answer 5)",
    "MH-006": "a quote given (answer 2)",
    "HS-002": "will email a quote for other products (lampshades)",
    "MH-003": "a vendor rep will quote other products (Moen parts)",
    "IS-001": "a quote for other products (doors)",
    "TR-008": "a quote given on other products",
    "HL-001": "a quote given on a product outside the topic (full-size refrigerator)",
    "HL-014": "the rep asking for an order",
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


class FakeClient:
    """--dry: every planned topic discussed on the last sentence with code 99."""

    def __init__(self) -> None:
        class Models:
            def generate_content(self, *, model, contents, config):
                topic = config.response_schema.model_fields["topics"].annotation.__args__[0]
                labels = getattr(topic.model_fields["topic"].annotation, "__args__", ())
                reply = {"event_type": "Meeting", "executive_summary": "x", "must_capture": {},
                         "topics": [{"topic": lab, "status": "discussed", "evidence_lines": [1],
                                     "summary": "x", "outcome_lines": [1], "disposition_code": "99"}
                                    for lab in labels]}
                return type("R", (), {"text": json.dumps(reply)})()
        self.models = Models()


def _code(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def matches(answer, want) -> bool:
    if answer is None:
        return False
    if want == "not 1":
        return answer[1] != 1
    return tuple(answer) == want


def tally(results) -> str:
    c = Counter("error" if r is None else (f"{r[0]} {r[1]}" if r[1] is not None else r[0]) for r in results)
    return ", ".join(f"{k} x{n}" for k, n in c.most_common())


def main() -> None:
    dry = "--dry" in sys.argv[1:]
    catalog, registry, codes = load_catalog(GOLDEN_DIR), load_registry(run.REGISTRY), load_dispositions()
    client = FakeClient() if dry else run._client("global")

    def topics(note, planned, vertical, descriptions=None):
        CALLS["extract"] += 1
        known = registry.descriptions(planned, vertical)
        res = extract(note, planned, vertical, fields_for(catalog, vertical), client=client, model=MODEL,
                      thinking=THINKING, dispositions=codes, descriptions={**known, **(descriptions or {})})
        if res.record is None:
            CALLS[f"extract error ({res.error_kind})"] += 1
            return None
        return {t["topic"]: (t.get("status"), _code(t.get("disposition_code"))) for t in res.record["topics"]}

    cases = {c.id: c for c in run.set_cases("golden") if c.id in GOLDEN}
    missing = sorted(set(GOLDEN) - set(cases))
    if missing:
        raise SystemExit(f"not in the golden set on disk: {', '.join(missing)}")
    jobs = [("golden", cid) for cid in GOLDEN for _ in range(REPEATS)]
    jobs += [("written", i) for i in range(len(WRITTEN)) for _ in range(REPEATS)]

    def one(job):
        kind, ref = job
        if kind == "golden":
            c = cases[ref]
            return topics(c.note, c.planned_topics, c.vertical)
        got = topics(WRITTEN[ref][1], [TOPIC], "HL", {TOPIC: ABOUT})
        return None if got is None else {TOPIC: got.get(TOPIC)}

    with ThreadPoolExecutor(WORKERS) as pool:
        got = list(pool.map(one, jobs))
    rows = [{"kind": k, "ref": r, "topics": g} for (k, r), g in zip(jobs, got)]

    print(f"model {MODEL}, thinking {THINKING}, {REPEATS} repeats per case")
    print("\n== golden (key on disk; ids, topic numbers and codes only) ==")
    for cid, what in GOLDEN.items():
        c = cases[cid]
        print(f"\n{cid}: {what}")
        for n, t in enumerate(c.topics, 1):
            want = ("discussed", t.get("disposition_code")) if t.get("discussed") else ("not_discussed", None)
            answers = [None if r["topics"] is None else r["topics"].get(t["topic"])
                       for r in rows if r["kind"] == "golden" and r["ref"] == cid]
            right = sum(matches(a, want) for a in answers)
            print(f"  topic {n} -- key {want[0]}{'' if want[1] is None else ' ' + str(want[1])}: "
                  f"right {right}/{len(answers)}   {tally(answers)}")

    print("\n== written notes ==")
    for i, (what, note, want) in enumerate(WRITTEN):
        answers = [None if r["topics"] is None else r["topics"].get(TOPIC)
                   for r in rows if r["kind"] == "written" and r["ref"] == i]
        shown = want if want == "not 1" else f"{want[0]} {want[1]}"
        print(f"  {what}: want {shown}; right {sum(matches(a, want) for a in answers)}/{len(answers)}   "
              f"{tally(answers)}")

    print("\ncalls: " + ", ".join(f"{k} {v}" for k, v in sorted(CALLS.items())))
    if not dry:
        folder = run.RUNS / f"probe-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        folder.mkdir(parents=True)
        (folder / "results.json").write_text(json.dumps({"model": MODEL, "rows": rows}, indent=1), encoding="utf-8")
        print(f"written: {folder}")


if __name__ == "__main__":
    main()
