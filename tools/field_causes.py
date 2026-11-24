"""The cause of every wrong, missed or invented must-capture value in a golden
run -- read-only, no model calls. For each miss it tests the real key value,
the real model value and the note against fixed rules, and prints only case
ids, field ids, rule names from a fixed list and counts: never a value or
note text.

    cd <repo>
    uv run python C:/tmp/field_causes.py <run> [--evalset <golden evalset.json>]

Each miss gets the first rule that holds, in this order. A miss no rule
decides is "needs reading", with the facts that held: the rules never guess.

missed (key has a value, model none)
  model: missed, the key's words are in the note
      every content word of the key's value is in the note
  needs reading: missed, key's words not all in the note

invented (model has a value, key none)
  model: invented, its words are not in the note
      fewer than half the content words of the model's value are in the note
  needs reading: invented, its words are in the note
      the note may state it and the key may have left it out

wrong (both have a value, the scorer says they differ)
  key: category named but not as the prefix
      U-04/U-07: the key's text holds a category word but does not start
      with it ("back order", "thermostat on backorder")
  Slot values ("a | b | c"; U-01 "name | role | orders or approves"). The
  key's "unknown" in U-01's third slot counts as empty. Each slot the key
  fills is compared on its own: U-01's third slot by its word (orders,
  approves, neither); any other slot agrees by the scorer's own rule, or
  when every content word of the key's slot is in the model's slot and every
  content word of the model's slot is in the note.
  needs reading: the model fills "orders or approves" where the key has none
      U-01: a claim the key does not make; it has to be read in the note
  scorer: every key slot agrees by the scorer's own rule
      same slots; each key slot agrees by the scorer's rule; no slot added
  scorer: each key slot's words are in the model's slot, the rest from the note
      same slots; each key slot agrees by the rule above; no slot added
  model (format): no slots, the key's slots are in its text
      the key has slots, the model's value has no "|", every content word of
      the key's filled slots is in the model's value, and every content word
      of the model's value is in the note
  Other values (no slots on either side, or U-04/U-07 categories):
  scorer: same category, the key's detail words are in the model's value
      U-04/U-07: both start with the same category, every content word of the
      key's detail is in the model's value, and every content word of the
      model's detail is in the note
  scorer: the key's words are in the model's value, the rest from the note
      no slots: every content word of the key's value is in the model's
      value, and every content word of the model's value is in the note
  needs reading (<facts>)
      anything else

Words: lower case, letters, digits, $ and %, two or more characters, a
short stop list removed, a final "s" dropped (so "doors" meets "door"). The
slot words "orders", "approves", "neither", "unknown" and the category words
are labels, not note words, so they are left out of the word checks.
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, os.getcwd())
from evals.agent_eval.cases import EVALSET, load_cases  # noqa: E402
from evals.agent_eval.score import field_value_agrees, norm  # noqa: E402

RUNS = Path("evals") / "runs"
FIELDS = ("U-01", "U-04", "U-06", "U-07", "U-09")
CATEGORIES = {
    "U-04": ("order placed", "quote created", "quote pending approval", "return/credit"),
    "U-07": ("backorder", "mispick", "damage", "missing item", "eta request", "warranty"),
}
STOP = set("the and for with from that this they them their was were are has have had not but "
           "will would can could about into over just also then than its it's per via "
           "to of in on at by an as is it be or we he she me us my so if do no up".split())
THIRD = ("orders", "approves", "neither")

# Every line the report prints is built from these strings, case and field
# ids, the run name and numbers: nothing taken from a value or a note.
R_FN_MODEL = "model: missed, the key's words are in the note"
R_FN_READ = "needs reading: missed, key's words not all in the note"
R_FP_MODEL = "model: invented, its words are not in the note"
R_FP_READ = "needs reading: invented, its words are in the note"
R_KEY_PREFIX = "key: category named but not as the prefix"
R_THIRD = "needs reading: the model fills \"orders or approves\" where the key has none"
R_SLOTS_SCORER = "scorer: every key slot agrees by the scorer's own rule"
R_SLOTS_WORDS = "scorer: each key slot's words are in the model's slot, the rest from the note"
R_FORMAT = "model (format): no slots, the key's slots are in its text"
R_CATEGORY = "scorer: same category, the key's detail words are in the model's value"
R_WORDS = "scorer: the key's words are in the model's value, the rest from the note"
READ = "needs reading"
RULES = (R_FN_MODEL, R_FN_READ, R_FP_MODEL, R_FP_READ, R_KEY_PREFIX, R_THIRD, R_SLOTS_SCORER,
         R_SLOTS_WORDS, R_FORMAT, R_CATEGORY, R_WORDS, READ)
FACTS = (
    "same slots", "slot counts differ", "a key slot differs", "the third slot differs",
    "model leaves a key slot empty", "model fills a slot the key leaves empty",
    "categories differ", "model has no category", "key has no category",
    "key's words not all in the model's value", "model's words not all in the note",
)
SLOT_WORDS = THIRD + ("unknown", "empty", "other")
HEADS = ("model values by slot count (| in the value: 0, 1, 2, 3+): ",
         "U-01 third slot in the model's values: ", "repeats", "right", "misses", "run")


def _w(token: str) -> str:
    return token[:-1] if token.endswith("s") and len(token) > 3 else token


LABELS = {_w(x) for x in ("order", "orders", "approve", "approves", "neither", "unknown")}


def words(text) -> set[str]:
    return {_w(t) for t in re.findall(r"[a-z0-9$%]+", norm(text)) if len(t) >= 2 and t not in STOP}


def stated(v) -> bool:
    return v not in (None, "") and norm(v) not in ("not stated", "null", "none", "n/a")


def slots(v: str) -> list[str]:
    return [s.strip() for s in str(v).split("|")]


def category(fid: str, v: str) -> str | None:
    t = norm(v)
    return next((c for c in CATEGORIES[fid] if t.startswith(c)), None)


def names_a_category(fid: str, v: str) -> bool:
    squeezed = re.sub(r"[^a-z]", "", norm(v))
    return any(re.sub(r"[^a-z]", "", c) in squeezed for c in CATEGORIES[fid])


def content(fid: str, v) -> set[str]:
    """The words of a value that should come from the note: no slot labels,
    no category prefix."""
    t = norm(v)
    if fid in CATEGORIES and (c := category(fid, t)):
        t = t[len(c):]
    return words(t) - LABELS


def within(part: set[str], whole: set[str]) -> bool:
    return part <= whole


def third_word(v: str) -> str:
    t = norm(v)
    if not t:
        return "empty"
    return next((w for w in THIRD + ("unknown",) if t.startswith(w[:-1])), "other")


def third_slot(v) -> str:
    if not stated(v):
        return "empty"
    s = slots(v)
    return third_word(s[2]) if len(s) >= 3 else "empty"


def _key_fills(fid: str, i: int, s: str) -> bool:
    return stated(s) and not (fid == "U-01" and i == 2 and third_word(s) == "unknown")


def judge(fid: str, outcome: str, want, got, note: set[str]) -> tuple[str, tuple[str, ...]]:
    """(rule, facts) for one miss."""
    if outcome == "FN":
        return (R_FN_MODEL if within(content(fid, want), note) else R_FN_READ), ()
    if outcome == "FP":
        mw = content(fid, got)
        return (R_FP_READ if mw and len(mw & note) * 2 >= len(mw) else R_FP_MODEL), ()

    want, got = str(want), str(got)
    if fid in CATEGORIES and category(fid, want) is None and names_a_category(fid, want):
        return R_KEY_PREFIX, ()
    ks, ms = slots(want), slots(got)
    gw = words(got)

    if fid == "U-01" and len(ms) >= 3 and third_word(ms[2]) in THIRD and \
            (len(ks) < 3 or not _key_fills(fid, 2, ks[2])):
        return R_THIRD, ()
    if fid == "U-01" and len(ms) < 3 and (gw & LABELS) and (len(ks) < 3 or not _key_fills(fid, 2, ks[2])):
        return R_THIRD, ()

    if len(ks) > 1 and len(ks) == len(ms):
        filled = [i for i, s in enumerate(ks) if _key_fills(fid, i, s)]
        extra = [i for i, s in enumerate(ms) if stated(s) and i not in filled
                 and not (fid == "U-01" and i == 2 and third_word(s) == "unknown")]
        empty = [i for i in filled if not stated(ms[i])]
        own, loose, third_bad = True, True, False
        for i in filled:
            if i in empty:
                continue
            if fid == "U-01" and i == 2:
                if third_word(ks[i]) != third_word(ms[i]):
                    third_bad = True
                continue
            if not field_value_agrees(fid, ks[i], ms[i]):
                own = False
                if not (content(fid, ks[i]) and within(content(fid, ks[i]), words(ms[i]))
                        and within(content(fid, ms[i]), note)):
                    loose = False
        if not extra and not empty and not third_bad:
            if own:
                return R_SLOTS_SCORER, ()
            if loose:
                return R_SLOTS_WORDS, ()
        facts = ["same slots"]
        facts += ["the third slot differs"] if third_bad else []
        facts += ["a key slot differs"] if not loose else []
        facts += ["model leaves a key slot empty"] if empty else []
        facts += ["model fills a slot the key leaves empty"] if extra else []
        return READ, tuple(facts)

    if len(ks) > 1 and len(ms) == 1:
        filled = [s for i, s in enumerate(ks) if _key_fills(fid, i, s)]
        kw = set().union(*(content(fid, s) for s in filled)) if filled else set()
        if kw and within(kw, gw) and within(content(fid, got), note):
            return R_FORMAT, ()

    facts = [] if len(ks) == len(ms) else ["slot counts differ"]
    kw, mw = content(fid, want), content(fid, got)
    if fid in CATEGORIES:
        kc, mc = category(fid, want), category(fid, got)
        if kc and mc and kc == mc and within(kw, gw) and within(mw, note):
            return R_CATEGORY, ()
        if kc is None:
            facts.append("key has no category")
        elif mc is None:
            facts.append("model has no category")
        elif kc != mc:
            facts.append("categories differ")
    elif len(ks) == 1 and len(ms) == 1 and kw and within(kw, gw) and within(mw, note):
        return R_WORDS, ()
    if not within(kw, gw):
        facts.append("key's words not all in the model's value")
    if not within(mw, note):
        facts.append("model's words not all in the note")
    return READ, tuple(facts)


def load_run(run: str) -> list[list[dict]]:
    folder = Path(run) if Path(run).exists() else RUNS / run
    path = folder / "scores_golden.json"
    if not path.exists():
        raise SystemExit(f"{run}: no scores_golden.json")
    return json.loads(path.read_text(encoding="utf-8"))["cases"]


_RUN_NAME = ""


def _safe(text: str) -> str:
    """Refuse to print a line holding anything but ids, numbers, the run name
    given on the command line and the fixed strings."""
    rest = text.replace(_RUN_NAME, " ") if _RUN_NAME else text
    for s in sorted(RULES + FACTS + HEADS + SLOT_WORDS, key=len, reverse=True):
        rest = rest.replace(s, " ")
    rest = re.sub(r"\b(?:[A-Z]{2}-\d{3}|U-\d{2})\b", " ", rest)
    rest = re.sub(r"\bx\d+\b", " ", rest)
    if re.sub(r"[\d\s=:;,()+]", "", rest):
        raise SystemExit("internal: a line outside the fixed vocabulary; stopped without printing it")
    return text


def main(argv: list[str]) -> None:
    global _RUN_NAME
    evalset = EVALSET
    args = list(argv)
    if "--evalset" in args:
        i = args.index("--evalset")
        evalset = Path(args[i + 1])
        del args[i:i + 2]
    if not args:
        raise SystemExit(__doc__)
    _RUN_NAME = args[0]
    notes = {c.id: words(c.note) for c in load_cases(evalset, strict=False)}
    reps = load_run(args[0])

    by_rule: dict[str, Counter] = defaultdict(Counter)
    by_case: dict[tuple[str, str], Counter] = defaultdict(Counter)
    third: Counter = Counter()
    pipes: dict[str, Counter] = defaultdict(Counter)
    right: Counter = Counter()
    for rep in reps:
        for s in rep:
            if not s:
                continue
            for f in s.get("fields") or []:
                fid, o = f["field"], f["outcome"]
                if fid not in FIELDS:
                    continue
                if stated(f.get("actual")):
                    pipes[fid][min(str(f["actual"]).count("|"), 3)] += 1
                    if fid == "U-01":
                        third[third_slot(f["actual"])] += 1
                if o == "TN" or (o == "TP" and f.get("value_ok")):
                    right[fid] += o == "TP"
                    continue
                rule, facts = judge(fid, o, f["expected"], f["actual"], notes[s["id"]])
                label = rule + (" (" + "; ".join(facts) + ")" if facts else "")
                by_rule[fid][label] += 1
                by_case[(s["id"], fid)][label] += 1

    print(_safe(f"run {args[0]}: {len(reps)} repeats"))
    for fid in FIELDS:
        print(_safe(f"\n== {fid}: right {right[fid]}, misses {sum(by_rule[fid].values())} =="))
        for label, k in sorted(by_rule[fid].items(), key=lambda x: (-x[1], x[0])):
            print(_safe(f"  {k:3d}  {label}"))
        print(_safe("  model values by slot count (| in the value: 0, 1, 2, 3+): "
                    + ", ".join(f"{i}={pipes[fid][i]}" for i in range(4))))
        if fid == "U-01":
            print(_safe("  U-01 third slot in the model's values: "
                        + ", ".join(f"{w}={third[w]}" for w in SLOT_WORDS)))
        for (cid, f2), c in sorted(by_case.items()):
            if f2 == fid:
                print(_safe(f"  {cid}: " + "; ".join(f"{lab} x{k}" for lab, k in sorted(c.items()))))


if __name__ == "__main__":
    main(sys.argv[1:])
