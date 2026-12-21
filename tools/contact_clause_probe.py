"""AIML-3338 review, round 2 on the contact clause: the PR's wording against
one that settles Suresh's case at the end of the unnamed-person sentence
instead of in the fallback. extract() only, no judge: the 12 cases whose event
type changed, and made-up notes. Nothing in the repo changes. Prints case ids,
labels and counts, never a note or a value.

    cd <repo>
    uv run python C:/tmp/contact_clause_probe.py --reference gs://<bucket>

Arms, each the review's prompt (code lines as reviewed) with:
  PR contact   the PR's contact wording
  contact 3    that, plus "; when such a person was met, the contact is not
               the person the rep came for" after "... the contact outcome (U-02)"
Rule, fixed before the run: "contact 3" is taken if it is right on the
nobody-named cases (IN-011, TR-004) in 10 or more of 12, on all 12 cases
within 3 of "PR contact", and on "unnamed met, target out" in 5 or more of 6.
Otherwise the PR's wording stays and Suresh's case is a stated limit.
"""

from __future__ import annotations

import argparse
import importlib
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.getcwd())

from app.extraction import fields_for
from app.extraction.reference import load_reference, open_store
from evals.extract_eval import run

ex = importlib.import_module("app.extraction.extract")
MODEL, THINKING, WORKERS = "gemini-3.8-flash", "low", 8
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
CONTACT_3 = '''there) -- but when that leaves nobody, the contact is the person the rep came for ("Dana
  was out today"). Someone the rep gives neither a name nor a role for is not written
  here, but still counts as met for the event type and the contact outcome (U-02); when
  such a person was met, the contact is not the person the rep came for. Leave'''

TOPIC = "Hand Dryer Upgrade"
# (name, note, right names in U-01, event type)
WRITTEN = [
    ("unnamed met, target out", "Stopped by the clinic for Ravi, who was out today. Went over the new hand "
     "dryer models with someone in the break room, who liked the quieter one.", [], "Meeting"),
    ("nobody reached", "Stopped by the clinic for Ravi, who was in training all day. Will try again.",
     ["Ravi"], "On-site visit"),
    ("two met, one out", "Met Priya and Tomas at the clinic and went over the new hand dryer models. Wen was "
     "out today.", ["Priya", "Tomas"], "Meeting"),
]


def swap(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise SystemExit("the prompt is not the one this probe was written for")
    return text.replace(old, new)


def arms() -> dict[str, str]:
    return {"PR contact": swap(ex.RULES, CONTACT_REVIEW, CONTACT_PR),
            "contact 3": swap(ex.RULES, CONTACT_REVIEW, CONTACT_3)}


def names(value) -> list[str]:
    return sorted(i.split("|")[0].strip() for i in str(value).split(";")) if value else []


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
    written: dict = {}
    for name, rules in variants.items():
        ex.RULES = rules                        # build_prompt reads it on every call
        rows = [r for _ in range(args.repeats)
                for r in run.run_once(cases, ref.catalog, client, MODEL, ref.registry, None, THINKING,
                                      ref.dispositions, event_types=ref.event_types, versions=ref.versions)]
        for r in rows:
            s = r["score"]
            if s and s["event_type"]:
                right.setdefault((name, r["id"]), []).append(s["event_type"]["ok"])

        def one(note, at_call=rules):
            assert at_call == ex.RULES
            return run.extract(note, [TOPIC], "HL", fields_for(ref.catalog, "HL"), client=client, model=MODEL,
                               event_types=ref.event_types, versions=ref.versions,
                               dispositions=ref.dispositions, thinking=THINKING).record

        with ThreadPoolExecutor(WORKERS) as pool:
            got = list(pool.map(one, [w[1] for w in WRITTEN for _ in range(args.repeats)]))
        written[name] = [sum(bool(r) and names(r["must_capture"].get("U-01")) == sorted(w[2])
                             and r["event_type"] == w[3] for r in got[i * args.repeats:(i + 1) * args.repeats])
                         for i, w in enumerate(WRITTEN)]
        print(f"{name}: errors {sum(bool(r['error']) for r in rows)}", flush=True)
    print(f"\nEvent type right of {args.repeats}, per case (arm order: {' | '.join(variants)}):")
    for cid in CASES:
        print(f"  {cid}: " + " | ".join(str(sum(right.get((n, cid), []))) for n in variants))
    for n in variants:
        print(f"{n}: nobody-named right {sum(sum(right.get((n, c), [])) for c in NOBODY_NAMED)}"
              f"/{len(NOBODY_NAMED) * args.repeats}, all {sum(sum(v) for (a, _), v in right.items() if a == n)}"
              f"/{sum(len(v) for (a, _), v in right.items() if a == n)}; made-up right (contact + event type, "
              f"of {args.repeats}): " + ", ".join(f"{w[0]} {k}" for w, k in zip(WRITTEN, written[n], strict=True)))


if __name__ == "__main__":
    main()
