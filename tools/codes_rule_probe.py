"""AIML-3338 review: which outcome-code sentence moved topics off 99, and the
review's prompt lines -- extract() only, no judge. Nothing in the repo
changes. Prints ids, topic numbers, codes and counts, never a note, a title
or a value.

    cd <repo>
    uv run python C:/tmp/codes_rule_probe.py --reference gs://<bucket>

Arms (the prompt as the repo has it is "review"):
  PR                    the prompt as in the PR (contact and code rules before the review)
  PR, no catch-all      that, without "a refusal with no reason that fits a code is code 3"
  PR, no sign-up        that, without "A program or rebate sign-up is code 3"
  review                the review's lines: the person the rep came for only when nobody
                        at all was reached; a later order is not code 2; the sign-up
                        sentence before the refusal sentence
  review, no catch-all  that, without the catch-all
Every arm runs the golden set with codes (--repeats, 3) and three made-up notes
(4 times each).

Rule, fixed before the run:
- The catch-all goes if, in "review, no catch-all" against "review", the
  topics the key says are 99 and the model gives a real code fall by more than
  the real-code answers lost; otherwise it stays, and its topics are named.
- The sign-up sentence stays either way (the business's answer); its topics
  are named.
- The review's contact and later-order lines are kept if TR-001's U-04 and
  code are wrong in no more repeats than in "PR", HS-003 is no worse, event
  type is within 1 point of "PR", and the made-up notes are right in "review".
"""

from __future__ import annotations

import argparse
import importlib
import os
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

sys.path.insert(0, os.getcwd())

from app.extraction import fields_for
from app.extraction.reference import load_reference, open_store
from evals.agent_eval.cases import load_priorities
from evals.agent_eval.score import aggregate
from evals.extract_eval import run

ex = importlib.import_module("app.extraction.extract")
MODEL, THINKING, WORKERS, WRITTEN_REPEATS, NONE_FITS, ORDER_PLACED = "gemini-3.8-flash", "low", 8, 4, 99, 2
WATCHED = ("TR-001", "HS-003")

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
CATCH_ALL = ''', and a refusal with no reason that fits a
  code is code 3.'''
CATCH_ALL_PR = ''', and a refusal with no reason that fits a
  code is code 3. A'''
SIGN_UP_PR = ''' A program or rebate sign-up is code 3. When'''


def swap(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise SystemExit("the prompt is not the one this probe was written for")
    return text.replace(old, new)


def arms() -> dict[str, tuple[str, str]]:
    """name -> (RULES, CODES_RULE)"""
    rules, codes = ex.RULES, ex.CODES_RULE
    pr_rules, pr_codes = swap(rules, CONTACT_REVIEW, CONTACT_PR), swap(codes, ORDERS_REVIEW, ORDERS_PR)
    return {"PR": (pr_rules, pr_codes),
            "PR, no catch-all": (pr_rules, swap(pr_codes, CATCH_ALL_PR, ". A")),
            "PR, no sign-up": (pr_rules, swap(pr_codes, SIGN_UP_PR, " When")),
            "review": (rules, codes),
            "review, no catch-all": (rules, swap(codes, CATCH_ALL, "."))}


TOPIC = "Hand Dryer Upgrade"
# (name, note, right names in U-01, event type, U-04 must be null, code 2 is wrong)
WRITTEN = [
    ("unnamed met, target out", "Stopped by the clinic for Ravi, who was out today. Went over the new hand "
     "dryer models with someone in the break room, who liked the quieter one.", [], "Meeting", False, False),
    ("nobody reached", "Stopped by the clinic for Ravi, who was in training all day. Will try again.",
     ["Ravi"], "On-site visit", False, False),
    ("later order", "Met Priya at the clinic about the new hand dryer models. She liked them and will place "
     "an order next month.", ["Priya"], "Meeting", True, True),
]


def names(value) -> list[str]:
    return sorted(i.split("|")[0].strip() for i in str(value).split(";")) if value else []


def written_right(rec: dict, want: list, event: str, u04_null: bool, not_2: bool) -> bool:
    if names(rec["must_capture"].get("U-01")) != sorted(want) or rec["event_type"] != event:
        return False
    if u04_null and rec["must_capture"].get("U-04"):
        return False
    return not (not_2 and any(t.get("disposition_code") == ORDER_PLACED for t in rec.get("topics", [])))


def topic_codes(rows: list[dict], planned: dict) -> dict:
    """(case, topic number) -> (key code, [model codes over the repeats])"""
    out: dict = {}
    for row in rows:
        s, rec = row["score"], row["record"] or {}
        if not s:
            continue
        got = {t["topic"]: t.get("disposition_code") for t in rec.get("topics", [])}
        for t in s["topics"]:
            if "code_ok" in t:          # the key says discussed
                key = (row["id"], planned[row["id"]].index(t["topic"]) + 1)
                out.setdefault(key, (t["expected_code"], []))[1].append(got.get(t["topic"]))
    return out


def pct(a: dict) -> str:
    return "n/a" if a.get("rate") is None else f"{100 * a['rate']:.1f}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reference", default=run.REFERENCE, help="gs://<bucket> or a folder")
    ap.add_argument("--repeats", type=int, default=3)
    args = ap.parse_args()
    if not args.reference:
        ap.error("pass --reference gs://<bucket>")
    variants = arms()
    ref, priorities = load_reference(open_store(args.reference)), load_priorities()
    run._stop_on_other_codes(ref)
    cases, client = run.set_cases("golden"), run._client("global")
    planned = {c.id: list(c.planned_topics) for c in cases}
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    print(f"reference {ref.versions} | key {run.key_sha256('golden')[:12]} | {args.repeats} repeats | "
          f"codes-{stamp}\n")
    head = ("event type", "disposition", "key 99 right", "real code right", "U-01 wrong", "U-02 wrong",
            "TR-001 U-04/code wrong", "HS-003 U-04/code wrong", "made-up right", "errors")
    print("| arm | " + " | ".join(head) + " |\n|" + "---|" * (len(head) + 1))
    codes_by_arm, written = {}, {}
    for name, (rules, codes) in variants.items():
        ex.RULES, ex.CODES_RULE = rules, codes      # build_prompt reads both on every call
        reps = [run.run_once(cases, ref.catalog, client, MODEL, ref.registry, None, THINKING, ref.dispositions,
                             event_types=ref.event_types, versions=ref.versions) for _ in range(args.repeats)]

        def one(note, at_call=(rules, codes)):
            assert (ex.RULES, ex.CODES_RULE) == at_call
            return run.extract(note, [TOPIC], "HL", fields_for(ref.catalog, "HL"), client=client, model=MODEL,
                               event_types=ref.event_types, versions=ref.versions,
                               dispositions=ref.dispositions, thinking=THINKING).record

        with ThreadPoolExecutor(WORKERS) as pool:
            got = list(pool.map(one, [w[1] for w in WRITTEN for _ in range(WRITTEN_REPEATS)]))
        written[name] = [sum(bool(r) and written_right(r, *w[2:])
                             for r in got[i * WRITTEN_REPEATS:(i + 1) * WRITTEN_REPEATS])
                         for i, w in enumerate(WRITTEN)]
        rows = [r for rep in reps for r in rep]
        codes_by_arm[name] = topic_codes(rows, planned)
        scored = [r["score"] for r in rows if r["score"]]
        a = aggregate(scored, priorities)["all"] if scored else None
        errors = sum(bool(r["error"]) for r in rows)
        tally = codes_by_arm[name].values()
        k99 = [(c == NONE_FITS) for k, cs in tally if k == NONE_FITS for c in cs]
        real = [(c == k) for k, cs in tally if k != NONE_FITS for c in cs]
        wrong = defaultdict(int)
        watched = defaultdict(int)
        for s in scored:
            for f in s["fields"]:
                bad = f["outcome"] in ("FN", "FP") or f.get("value_ok") is False
                if f["field"] in ("U-01", "U-02"):
                    wrong[f["field"]] += bad
                if f["field"] == "U-04" and s["id"] in WATCHED:
                    watched[s["id"]] += bad
            if s["id"] in WATCHED:
                watched[s["id"]] += sum(not t["code_ok"] for t in s["topics"] if "code_ok" in t)
        print(f"| {name} | " + (" | ".join([
            pct(a["event_type"]), pct(a["disposition"]), f"{sum(k99)}/{len(k99)}", f"{sum(real)}/{len(real)}",
            str(wrong["U-01"]), str(wrong["U-02"]), str(watched["TR-001"]), str(watched["HS-003"]),
            " ".join(f"{n}/{WRITTEN_REPEATS}" for n in written[name])]) if a else "no answers")
            + f" | {errors} |", flush=True)
    print("\nMade-up notes (right of 4 each, in arm order): " + "; ".join(w[0] for w in WRITTEN))
    print("\nTopics the key says are 99 and some arm codes otherwise, then real-code topics that differ")
    print("(case, topic number, key code: the model's codes over the repeats, per arm)")
    print("  order: " + " | ".join(variants))
    keys = sorted({k for arm in codes_by_arm.values() for k in arm})
    for want_99 in (True, False):
        for key in keys:
            per = [codes_by_arm[n].get(key, (None, []))[1] for n in variants]
            code = next(codes_by_arm[n][key][0] for n in variants if key in codes_by_arm[n])
            if (code == NONE_FITS) != want_99:
                continue
            moved = any(c != NONE_FITS for cs in per for c in cs) if want_99 else \
                len({sum(c == code for c in cs) for cs in per}) > 1
            if moved:
                print(f"  {key[0]} t{key[1]} key {code}: " + " | ".join(",".join(map(str, cs)) for cs in per))


if __name__ == "__main__":
    main()
