"""Every extract() miss in a golden run, by kind -- read-only, no model calls.
Prints case ids, topic numbers, category labels (event types, codes) and
counts only: no note text, no field values, no summaries.

    cd <repo>
    uv run python C:/tmp/gap_check.py <branch run> [<development run>]

For each kind of score, the cases the branch run gets wrong in any repeat,
with how many repeats, and (with a second run) the same case on development:
  1. event type: expected and given types
  2. topic status: over-claimed (key not discussed) and missed (key discussed)
  3. disposition: expected and given codes
  4. faithfulness: cases the judge flagged
  5. fields: per field id, missed (FN), invented (FP), wrong value (TP but
     not agreeing) -- counts only
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

RUNS = Path("evals") / "runs"


def load(run: str) -> list[list[dict]]:
    folder = Path(run) if Path(run).exists() else RUNS / run
    path = folder / "scores_golden.json"
    if not path.exists():
        raise SystemExit(f"{run}: no scores_golden.json")
    return json.loads(path.read_text(encoding="utf-8"))["cases"]


def per_case(reps: list[list[dict]]) -> dict[str, list[dict]]:
    out = defaultdict(list)
    for rep in reps:
        for s in rep:
            if s:
                out[s["id"]].append(s)
    return out


def event_misses(cases):
    rows = {}
    for cid, reps in cases.items():
        ev = [s["event_type"] for s in reps if s.get("event_type")]
        wrong = [e for e in ev if not e["ok"]]
        if wrong:
            rows[cid] = (ev[0]["expected"], Counter(str(e["actual"]) for e in ev), len(wrong), len(ev))
    return rows


def topic_misses(cases):
    rows = {}
    for cid, reps in cases.items():
        for s in reps:
            for i, t in enumerate(s["topics"], 1):
                key = (cid, i)
                r = rows.setdefault(key, {"expected": t["expected"], "status": Counter(), "codes": Counter(),
                                          "want_code": t.get("expected_code"), "n": 0, "status_bad": 0,
                                          "code_bad": 0})
                r["n"] += 1
                r["status"][t["actual"]] += 1
                if not t["status_ok"]:
                    r["status_bad"] += 1
                if "code_ok" in t:
                    r["codes"][str(t.get("actual_code"))] += 1
                    if not t["code_ok"]:
                        r["code_bad"] += 1
    return rows


def show(label, branch, dev, fmt):
    print(f"\n== {label}: {len(branch)} on the branch ==")
    for key in sorted(branch):
        line = fmt(key, branch[key])
        if dev is not None:
            line += "   | development: " + (fmt(key, dev[key], short=True) if key in dev else "right")
        print("  " + line)
    if dev is not None:
        only_dev = sorted(set(dev) - set(branch))
        print(f"  wrong on development only: {len(only_dev)}")
        for key in only_dev:
            print("    " + fmt(key, dev[key]))


def main(args: list[str]) -> None:
    if not args:
        raise SystemExit(__doc__)
    b = per_case(load(args[0]))
    d = per_case(load(args[1])) if len(args) > 1 else None
    print(f"branch run {args[0]}: {len(b)} cases" + (f"; development run {args[1]}: {len(d)} cases" if d else ""))

    def ev_fmt(cid, r, short=False):
        want, got, bad, n = r
        return (f"{bad}/{n} wrong" if short else
                f"{cid}: key {want}; given {dict(got)} ({bad} of {n} wrong)")
    show("event type", event_misses(b), event_misses(d) if d else None, ev_fmt)

    tb, td = topic_misses(b), (topic_misses(d) if d else None)
    st_b = {k: r for k, r in tb.items() if r["status_bad"]}
    st_d = {k: r for k, r in td.items() if r["status_bad"]} if td else None

    def st_fmt(key, r, short=False):
        kind = "over-claimed" if r["expected"] == "not discussed" else "missed"
        return (f"{r['status_bad']}/{r['n']} wrong" if short else
                f"{key[0]} topic {key[1]}: {kind}; key {r['expected']}; given {dict(r['status'])}")
    show("topic status", st_b, st_d, st_fmt)

    co_b = {k: r for k, r in tb.items() if r["code_bad"]}
    co_d = {k: r for k, r in td.items() if r["code_bad"]} if td else None

    def co_fmt(key, r, short=False):
        return (f"{r['code_bad']}/{r['n']} wrong" if short else
                f"{key[0]} topic {key[1]}: key {r['want_code']}; given {dict(r['codes'])}")
    show("disposition", co_b, co_d, co_fmt)

    def faith(cases):
        out = {}
        for cid, reps in cases.items():
            j = [s.get("faithful") for s in reps if s.get("faithful") is not None]
            bad = sum(1 for x in j if not x)
            if bad:
                out[cid] = (bad, len(j))
        return out
    show("faithfulness (flagged by the judge)", faith(b), faith(d) if d else None,
         lambda cid, r, short=False: f"{r[0]}/{r[1]} flagged" if short else f"{cid}: {r[0]} of {r[1]} repeats flagged")

    def fields(cases):
        c = defaultdict(Counter)
        for reps in cases.values():
            for s in reps:
                for f in s.get("fields") or []:
                    o = f["outcome"]
                    if o == "TP" and f.get("value_ok") is False:
                        o = "TP wrong value"
                    c[f["field"]][o] += 1
        return c
    fb, fd = fields(b), (fields(d) if d else None)
    print("\n== fields (counts over all repeats; FN missed, FP invented) ==")
    for fid in sorted(fb):
        c = fb[fid]
        if c["FN"] or c["FP"] or c["TP wrong value"]:
            line = f"  {fid}: FN {c['FN']}, FP {c['FP']}, wrong value {c['TP wrong value']}, right {c['TP']}"
            if fd is not None:
                e = fd.get(fid, Counter())
                line += f"   | development: FN {e['FN']}, FP {e['FP']}, wrong value {e['TP wrong value']}"
            print(line)


if __name__ == "__main__":
    main(sys.argv[1:])
