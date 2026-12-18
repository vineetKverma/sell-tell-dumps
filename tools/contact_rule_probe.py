"""Round 2: the contact rule reworded, with and without the summary lines of
AIML-3338 -- extract() and the judge. Nothing in the repo changes. Prints ids,
field ids and counts, never a note or a value.

    cd <repo>
    uv run python C:/tmp/contact_rule_probe.py --reference gs://<bucket>

Round 1 (in git): the contact rule and the summary lines each cost event type
about 3 points; the first rewording got the contact outcome back but wrote
unnamed people down and lost a contact reached by email.

Arms, each the prompt as it is except for:
  now              nothing
  contact 2        the contact rule reworded again
  + no summary     that, and without the lines on the rep's verb, links and timing
  + scoped         that, and those lines said to be about the summaries only
Every arm runs the golden set (--repeats, 3) and five made-up notes (4 times).
Each arm's scores go to evals/runs/arm-<name>-<time>/ (git-ignored).
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

sys.path.insert(0, os.getcwd())

from app.extraction import fields_for
from app.extraction.reference import load_reference, open_store
from evals.agent_eval.cases import load_priorities
from evals.agent_eval.judge import Judge
from evals.agent_eval.score import aggregate
from evals.extract_eval import run

ex = importlib.import_module("app.extraction.extract")
MODEL, THINKING, WORKERS, WRITTEN_REPEATS = "gemini-3.8-flash", "low", 8, 4
WATCHED = ("event type", "U-01", "U-02", "U-04", "U-09")

CONTACT_NOW = '''for each customer person the rep spoke with --
  in person, by phone or by email -- one item each, "; " between them ("Alex | | unknown;
  | store manager | orders"). A person the rep names but did not reach (out, at lunch, no
  longer there) is not a contact, unless the rep reached nobody: then the contact is the
  person the rep came for ("Dana was out today"). Leave'''
CONTACT_2 = '''for each customer person the rep talked
  with, in person, by phone or by email, one item each, "; " between them ("Alex | |
  unknown; | store manager | orders"). The front desk or another gatekeeper is not a
  contact, nor is a person the rep names but did not reach (out, at lunch, no longer
  there) -- but when that leaves nobody, the contact is the person the rep came for ("Dana
  was out today"). Someone the rep gives neither a name nor a role for is not written
  here, but still counts as met for the event type and the contact outcome (U-02). Leave'''
SUMMARY_NOW = ''' Keep the rep's own verb for the contact ("spoke with" stays
  "spoke with", not "met"); do not link two facts with "because" or "so" unless the rep
  does; do not say when something happened (such as during the visit) unless the rep does.'''
SUMMARY_SCOPED = ''' In the summaries, keep the rep's own verb for the
  contact ("spoke with" stays "spoke with", not "met"), do not link two facts with
  "because" or "so" unless the rep does, and do not say when something happened (such as
  during the visit) unless the rep does. That is about wording only: it changes neither
  the event type nor any field.'''


def swap(rules: str, old: str, new: str) -> str:
    if rules.count(old) != 1:
        raise SystemExit("the prompt is not the one this probe was written for")
    return rules.replace(old, new)


def arms() -> dict[str, str]:
    now = ex.RULES
    contact = swap(now, CONTACT_NOW, CONTACT_2)
    return {"now": now, "contact 2": contact, "+ no summary": swap(contact, SUMMARY_NOW, ""),
            "+ scoped": swap(contact, SUMMARY_NOW, SUMMARY_SCOPED)}


TOPIC = "Hand Dryer Upgrade"
# (name, note, right names in U-01, event type)
WRITTEN = [
    ("two met, one out", "Met Priya and Tomas at the clinic and went over the new hand dryer models. Wen was out today.",
     ["Priya", "Tomas"], "Meeting"),
    ("nobody reached", "Stopped by the clinic for Ravi, who was in training all day. Will try again.",
     ["Ravi"], "On-site visit"),
    ("front desk only", "Talked to the front desk at the clinic. Ravi, the facilities lead, was not in.",
     ["Ravi"], "On-site visit"),
    ("no name given", "Went over the new hand dryer models and answered their questions on noise.", [], "Meeting"),
    ("one by email", "Met Priya at the clinic about the new hand dryer models and answered Tomas by email on prices.",
     ["Priya", "Tomas"], "Meeting"),
]


def names(value) -> list[str]:
    return sorted(i.split("|")[0].strip() for i in str(value).split(";")) if value else []


def wrongs(rows: list[dict]) -> dict:
    """part -> case id -> wrong answers over the repeats (missed, invented or a wrong value)."""
    out: dict = defaultdict(lambda: defaultdict(int))
    for s in (r["score"] for r in rows if r["score"]):
        if s["event_type"]:
            out["event type"][s["id"]] += not s["event_type"]["ok"]
        for f in s["fields"]:
            if f["field"] in WATCHED:
                out[f["field"]][s["id"]] += f["outcome"] in ("FN", "FP") or f.get("value_ok") is False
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
    cases, client, judge = run.set_cases("golden"), run._client("global"), Judge()
    stamp, bad, written = datetime.now().strftime("%Y%m%d-%H%M%S"), {}, {}
    print(f"reference {ref.versions} | key {run.key_sha256('golden')[:12]} | {args.repeats} repeats | arms-{stamp}\n")
    head = ("event type", "topic status", "disposition", "recall P1", "value P1", "U-01 right", "U-02 right",
            "faithful", "invented", "errors")
    print("| arm | " + " | ".join(head) + " |\n|" + "---|" * (len(head) + 1))
    for name, rules in variants.items():
        ex.RULES = rules                        # build_prompt reads it on every call
        reps = [run.run_once(cases, ref.catalog, client, MODEL, ref.registry, judge, THINKING, ref.dispositions,
                             event_types=ref.event_types, versions=ref.versions) for _ in range(args.repeats)]

        def one(note, rules_at_call=rules):
            assert ex.RULES == rules_at_call
            res = run.extract(note, [TOPIC], "HL", fields_for(ref.catalog, "HL"), client=client, model=MODEL,
                              event_types=ref.event_types, versions=ref.versions, dispositions=ref.dispositions,
                              thinking=THINKING)
            return res.record

        with ThreadPoolExecutor(WORKERS) as pool:
            got = list(pool.map(one, [w[1] for w in WRITTEN for _ in range(WRITTEN_REPEATS)]))
        written[name] = []
        for i, (_, _, want, event) in enumerate(WRITTEN):
            mine = [r for r in got[i * WRITTEN_REPEATS:(i + 1) * WRITTEN_REPEATS] if r]
            written[name].append(f"{sum(names(r['must_capture'].get('U-01')) == sorted(want) for r in mine)}"
                                 f"+{sum(r['event_type'] == event for r in mine)}")
        rows = [r for rep in reps for r in rep]
        bad[name] = wrongs(rows)
        scored = [r["score"] for r in rows if r["score"]]
        folder = run.RUNS / f"arm-{name.replace('+ ', 'contact-2-').replace(' ', '-')}-{stamp}"
        folder.mkdir(parents=True)
        (folder / "scores_golden.json").write_text(
            json.dumps({"cases": [[r["score"] for r in rep] for rep in reps]}, default=str), encoding="utf-8")
        (folder / "summary.json").write_text(
            json.dumps({"model": MODEL, "thinking": THINKING, "arm": name,
                        "sets": {"golden": {"key_sha256": run.key_sha256("golden")}}}), encoding="utf-8")
        a = aggregate(scored, priorities)["all"] if scored else None
        errors = [r["error"].splitlines()[0] for r in rows if r["error"]]
        stated = {f: sum(g["field"] == f and g["outcome"] != "TN" for s in scored for g in s["fields"])
                  for f in ("U-01", "U-02")}
        right = {f: stated[f] - sum(bad[name][f].values()) for f in stated}
        print(f"| {name} | " + (" | ".join([
            pct(a["event_type"]), pct(a["topic_status"]), pct(a["disposition"]),
            *(f"{100 * v:.1f}" if v is not None else "n/a"
              for v in (a["fields"]["P1"]["recall"], a["fields"]["P1"]["value_accuracy"])),
            f"{right['U-01']}/{stated['U-01']}", f"{right['U-02']}/{stated['U-02']}",
            pct(a["faithfulness"]), str(a["fields"]["all"]["fp"])]) if a else "no answers")
            + f" | {len(errors)} |", flush=True)
        for text in sorted({e[:160] for e in errors})[:3]:
            print(f"    error: {text}")
    print(f"\nMade-up notes, right contact + right event type (each of {WRITTEN_REPEATS}):")
    for i, (what, *_rest) in enumerate(WRITTEN):
        print(f"  {what:18} " + " | ".join(f"{name} {written[name][i]}" for name in variants))
    print(f"\nCases whose wrong answers differ between arms by {min(2, args.repeats)} or more (wrong of {args.repeats}):")
    print("  order: " + " | ".join(variants))
    for part in WATCHED:
        print(f"  == {part}")
        for cid in sorted({c for arm in bad.values() for c in arm[part]}):
            counts = [bad[name][part][cid] for name in variants]
            if max(counts) - min(counts) >= min(2, args.repeats):
                print(f"    {cid}: " + " ".join(map(str, counts)))


if __name__ == "__main__":
    main()
