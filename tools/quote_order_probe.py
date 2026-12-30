"""Does "interest alone is code 99" override the quote rule above it, and is a
price shared read as a quote? extract() as the golden run calls it, judge off.
Nothing in the repo changes. Prints case ids, topic numbers, codes and counts,
never a golden note, a title or a value. Needs key99_probe.py in the same folder.

    cd <repo>
    uv run python C:/tmp/quote_order_probe.py --reference gs://<bucket>

Prompts:
  before       RULES and CODES_RULE of --before (origin/master)
  no interest  the prompt in the working tree without the interest sentence
  now          the prompt in the working tree
  quote line   now, plus "(a quote for the topic's products is still code 1)"
  price line   now, plus "Sharing a price or a price list is not a quote."
  both         now, plus both
Every prompt runs the made-up notes and, 30 times each, HS-004 (a price shared)
and IS-010 (a topic dropped). The last four also run every golden note with a
coded topic (10 repeats) and the other golden notes that mention a quote (5).

Rule, fixed before the run. A prompt passes when all hold:
- every scored made-up note is right in at least 8 of 10 (4 of 5);
- HS-004 has a wrong answer in at most 3 of 30;
- key 99 right in at least 143 of 160, and the real codes without IS-010 in at
  least 117 of 120 (first 10 repeats of each note);
- IS-010 is wrong at most 3 of 30 more often than with "before";
- no golden topic is wrong 3 of 10 (2 of 5) more often than with "now".
Of "now", "quote line", "price line", "both", the first that passes is taken: the
least change. If none passes, the prompt stays and the limits go in the PR.
"""

from __future__ import annotations

import argparse
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

sys.path.insert(0, os.getcwd())

from key99_probe import MODEL, NONE_FITS, THINKING, ex, rules_at, swap

from app.extraction import fields_for
from app.extraction.reference import load_reference, open_store
from evals.extract_eval import run

WORKERS, AT_ONCE = 8, 2
PRICE, DROPPED, FOCUS_REPEATS = "HS-004", "IS-010", 30
CODED_REPEATS, QUOTE_REPEATS = 10, 5
INTEREST = (" Interest alone -- looking at a product,\n  liking it, asking about it, or taking it to someone "
            "else to decide -- is code 99.")
QUOTE_LINE = " (a quote for the topic's products is still code 1)"
PRICE_LINE = " Sharing a price or a price list is not a quote."
TOPIC, ABOUT = "Hand Dryer Upgrade", "Savings on wall-mounted electric hand dryers for restrooms."
MET = "Met with Dana about the hand dryers. "
# (what it checks, note, code or None for not discussed, repeats, scored)
WRITTEN = [
    ("asks for a quote", MET + "She asked for a quote.", 1, 10, True),
    ("quote, owner decides", MET + "I gave her a quote and she will take it to the owner.", 1, 10, True),
    ("quote, manager approves", MET + "I sent her a quote for four and it is waiting on her manager's approval.",
     1, 10, True),
    ("quoted a price", MET + "I quoted her $300 each for four of them.", 1, 10, True),
    ("quote, no reaction", MET + "I gave her a quote.", 1, 10, True),
    ("went over prices", "Went over hand dryer prices with Dana.", 99, 10, True),
    ("left a price list", MET + "I left her the price list.", 99, 10, True),
    ("asks a question", MET + "She asked how loud they are.", 99, 10, True),
    ("asks what they cost", MET + "She asked what they would cost.", 1, 10, False),
    ("come back to it", "Needs help with a billing question.\nCome back to hand dryers.", 3, 10, False),
    ("interest only", MET + "She pulled one up on her phone and said it looked nice.", 99, 5, True),
    ("will ask someone", "Went over the hand dryer savings with Dana. She will talk to her boss about it.", 99, 5,
     True),
    ("liked, wants a quote", "Showed Dana the hand dryers. She liked them and asked me for a quote.", 1, 5, True),
    ("quote, too expensive", "Gave Dana a quote on the hand dryers. She said they are too expensive.", 8, 5, True),
    ("refused, no reason", "Offered Dana the hand dryers. She said no thanks.", 3, 5, True),
    ("sign-up", "Dana signed up for the hand dryer rebate program while I was there.", 3, 5, True),
    ("ordered", "Dana ordered four hand dryers while I was there.", 2, 5, True),
    ("another range", "Met with Dana about floor mats. She wants to see more of them.", None, 5, True),
]


def prompts(before: str) -> dict[str, tuple[str, str]]:
    now = ex.CODES_RULE
    end = INTEREST[:-1]
    quote = swap(now, end, end + QUOTE_LINE)
    return {"before": rules_at(before), "no interest": (ex.RULES, swap(now, INTEREST, "")), "now": (ex.RULES, now),
            "quote line": (ex.RULES, quote), "price line": (ex.RULES, swap(now, INTEREST, PRICE_LINE + INTEREST)),
            "both": (ex.RULES, swap(quote, end, PRICE_LINE + end))}


def answer(t: dict) -> str:
    """The code, or the status when the topic has none."""
    code = t.get("actual_code", t.get("disposition_code"))
    return str(t.get("actual", t.get("status")) if code is None else code)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reference", default=run.REFERENCE, help="gs://<bucket> or a folder")
    ap.add_argument("--before", default="origin/master", help="the git ref with the prompt before the PR")
    args = ap.parse_args()
    if not args.reference:
        ap.error("pass --reference gs://<bucket>")
    variants = prompts(args.before)
    ref = load_reference(open_store(args.reference))
    run._stop_on_other_codes(ref)
    golden, client = run.set_cases("golden"), run._client("global")
    by_id = {c.id: c for c in golden}
    planned = {c.id: list(c.planned_topics) for c in golden}
    coded = [c for c in golden if any("code_ok" in t for t in run.score_row(c, None, True)["topics"])]
    ids = {c.id for c in coded}
    quotes = [c for c in golden if "quot" in c.note.lower() and c.id not in ids]
    print(f"quoteorder-{datetime.now():%Y%m%d-%H%M%S} | reference {ref.versions} | "
          f"key {run.key_sha256('golden')[:12]} | before {args.before} | {len(coded)} coded notes x {CODED_REPEATS}, "
          f"{len(quotes)} other quote notes x {QUOTE_REPEATS}, {len(WRITTEN)} made-up\n")
    print("| prompt | key 99 | real codes | real without IS-010 | HS-004 wrong | IS-010 wrong | errors |\n"
          "|---|---|---|---|---|---|---|", flush=True)

    def once(cases):
        return run.run_once(cases, ref.catalog, client, MODEL, ref.registry, None, THINKING, ref.dispositions,
                            event_types=ref.event_types, versions=ref.versions)

    def one(note):
        return run.extract(note, [TOPIC], "HL", fields_for(ref.catalog, "HL"), client=client, model=MODEL,
                           event_types=ref.event_types, versions=ref.versions, descriptions={TOPIC: ABOUT},
                           dispositions=ref.dispositions, thinking=THINKING)

    golden_got, made_got, stats = {}, {}, {}
    for name, (rules, codes) in variants.items():
        ex.RULES, ex.CODES_RULE = rules, codes      # build_prompt reads both on every call
        full = name not in ("before", "no interest")
        focus = [by_id[PRICE], by_id[DROPPED]]
        extra = FOCUS_REPEATS - CODED_REPEATS if full else FOCUS_REPEATS
        # the coded notes first: the counts use the first 10 repeats of each
        passes = ([coded] * CODED_REPEATS + [quotes] * QUOTE_REPEATS if full else []) + [focus * 5] * (extra // 5)
        with ThreadPoolExecutor(AT_ONCE) as pool:
            rows = [r for got in pool.map(once, passes) for r in got]
        with ThreadPoolExecutor(WORKERS * AT_ONCE) as pool:
            made = list(pool.map(one, [w[1] for w in WRITTEN for _ in range(w[3])]))
        failed = [r["error"] for r in rows if r["error"]] + [g.error for g in made if g.error]
        if len(failed) > run.MAX_ERROR_RATE * (len(rows) + len(made)):
            raise SystemExit(f"INVALID: {len(failed)} of {len(rows) + len(made)} calls failed in '{name}' "
                             f"(first kind: {failed[0].split(':')[0]}); no verdict")
        out: dict = {}      # (case, topic number) -> [key code or None, [(right, answer)]]
        for r in rows:
            for t in (r["score"] or {}).get("topics", []):
                item = (r["id"], planned[r["id"]].index(t["topic"]) + 1)
                out.setdefault(item, [t.get("expected_code"), []])[1].append(
                    (t["code_ok"] if "code_ok" in t else t["status_ok"], answer(t)))
        golden_got[name] = out
        done, made_got[name] = iter(made), []
        for _, _, want, repeats, _ in WRITTEN:
            got = [next(done) for _ in range(repeats)]
            topics = [g.record["topics"][0] for g in got if g.record]
            made_got[name].append([("not_discussed" if want is None else str(want)) == answer(t) or answer(t)
                                   for t in topics])

        def wrong(case, out=out):
            got = [a for (c, _), (_, answers) in out.items() if c == case for a in answers]
            return sum(not ok for ok, _ in got), len(got)

        def right(keep, out=out):
            got = [ok for (c, _), (code, answers) in out.items() if code is not None and keep(c, code)
                   for ok, _ in answers[:CODED_REPEATS]]
            return sum(got), len(got)

        s = {"99": right(lambda c, code: code == NONE_FITS), "real": right(lambda c, code: code != NONE_FITS),
             "rest": right(lambda c, code: code != NONE_FITS and c != DROPPED), "price": wrong(PRICE),
             "dropped": wrong(DROPPED)}
        stats[name] = s
        cells = [f"{a}/{b}" if full or k in ("price", "dropped") else "-" for k, (a, b) in s.items()]
        print(f"| {name} | " + " | ".join(cells) + f" | {len(failed)} |", flush=True)

    def rate(pair):
        return pair[0] / max(pair[1], 1)

    print("\nMade-up notes: right / answered, then the wrong answers")
    for i, (what, _, want, _, scored) in enumerate(WRITTEN):
        cells = []
        for name in variants:
            got = made_got[name][i]
            bad = [g for g in got if g is not True]
            cells.append(f"{name} {len(got) - len(bad)}/{len(got)}"
                         + (" (" + ", ".join(f"{b} x{bad.count(b)}" for b in sorted(set(bad))) + ")" if bad else ""))
        print(f"  {what} (want {'not discussed' if want is None else want}{'' if scored else '; shown only'}): "
              + " | ".join(cells))

    def miss(name, item):
        got = golden_got[name].get(item, [None, []])[1]
        return sum(not ok for ok, _ in got) / len(got) if got else 0.0

    items = sorted({k for out in golden_got.values() for k in out})
    print("\nGolden topics wrong with some prompt: the wrong answers (- not run)")
    for item in items:
        if not any(miss(n, item) for n in variants):
            continue
        cells, key = [], next(out[item][0] for out in golden_got.values() if item in out)
        for name, out in golden_got.items():
            bad = [a for ok, a in out.get(item, [None, []])[1] if not ok]
            cells.append(f"{name} " + ("-" if item not in out else (", ".join(
                f"{b} x{bad.count(b)}" for b in sorted(set(bad))) or "0") + f" of {len(out[item][1])}"))
        print(f"  {item[0]} t{item[1]} key {'not discussed' if key is None else key}: " + " | ".join(cells))

    print("\nVerdict, by the rule in the docstring:")
    taken = None
    for name in ("now", "quote line", "price line", "both"):
        s, why = stats[name], []
        for (what, _, _, _, scored), got in zip(WRITTEN, made_got[name], strict=True):
            if scored and sum(g is True for g in got) < 0.8 * len(got) - 1e-9 or not got:
                why.append(f"made-up '{what}'")
        if rate(s["price"]) > 3 / 30 + 1e-9:
            why.append(f"{PRICE} {s['price'][0]} of {s['price'][1]}")
        if rate(s["99"]) < 143 / 160 - 1e-9:
            why.append("key 99")
        if rate(s["rest"]) < 117 / 120 - 1e-9:
            why.append("real codes")
        if rate(s["dropped"]) - rate(stats["before"]["dropped"]) > 3 / 30 + 1e-9:
            why.append(f"{DROPPED} {s['dropped'][0]} of {s['dropped'][1]}")
        why += [f"{i[0]} t{i[1]} worse than now" for i in items
                if miss(name, i) - miss("now", i) >= (0.3 if golden_got["now"][i][0] is not None else 0.4) - 1e-9]
        taken = taken or (None if why else name)
        print(f"  {name}: " + ("passes" if not why else "fails: " + "; ".join(why)))
    print(f"Taken: {taken or 'none passes, the prompt stays'}")


if __name__ == "__main__":
    main()
