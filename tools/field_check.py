"""Every wrong or missed must-capture value in a golden run, sorted into a
class -- read-only, no model calls. Prints case ids, field ids, slot names,
classes from a fixed list, and counts only: never a key value or a model value.

    cd <repo>
    uv run python C:/tmp/field_check.py <branch run> [<development run>] [--fields U-01,U-09]

For each field (default U-01, U-04, U-06, U-07, U-09):
  missed    the key states a value, the model gives none (FN)
  invented  the model gives a value the key does not have (FP)
  wrong     both give a value and the scorer says they differ (TP, value_ok
            false), with what differs:
    slots (U-01 "name | role | orders or approves", U-09 "action | owner |
    date"): per slot, "differs", "added by model" (key empty), "left empty by
    model"; "every slot agrees" means the whole text fails although each
    slot matches -- a scorer question, not the model's
    category (U-04, U-07): "category differs", "same category but
    detail differs", "no category in key", "no category from model"
    words, for every field: "most words shared" (half or more of the content
    words), "some words shared", "no words shared"
Then each case and field with its class, in how many repeats, and the same
case and field on development.
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, os.getcwd())
from evals.agent_eval.score import field_value_agrees, norm  # noqa: E402

RUNS = Path("evals") / "runs"
DEFAULT = ("U-01", "U-04", "U-06", "U-07", "U-09")
SLOTS = {"U-01": ("name", "role", "orders/approves"), "U-09": ("action", "owner", "date")}
CATEGORIES = {
    "U-04": ("order placed", "quote created", "quote pending approval", "return/credit"),
    "U-07": ("backorder", "mispick", "damage", "missing item", "eta request", "warranty"),
}
STOP = set("the and for with from that this they them their was were are has have had not but "
           "will would can could about into over just also then than its it's per via".split())

# Every string the report can print about a value comes from this closed set
# (slot names and the phrases below): no text taken from a value can reach it.
SLOT_PHRASES = ("differs", "added by model", "left empty by model")
FIXED = {"missed", "invented", "every slot agrees", "category differs",
         "same category but detail differs", "no category in key", "no category from model",
         "most words shared", "some words shared", "no words shared"}


def load(run: str) -> list[list[dict]]:
    folder = Path(run) if Path(run).exists() else RUNS / run
    path = folder / "scores_golden.json"
    if not path.exists():
        raise SystemExit(f"{run}: no scores_golden.json")
    return json.loads(path.read_text(encoding="utf-8"))["cases"]


def _stated(v) -> bool:
    return v not in (None, "") and norm(v) not in ("not stated", "null", "none", "n/a")


def _text(v) -> str:
    return v if isinstance(v, str) else json.dumps(v, sort_keys=True)


def slot_class(fid: str, want: str, got: str) -> str:
    names = SLOTS[fid]
    e = [s.strip() for s in want.split("|")]
    a = [s.strip() for s in got.split("|")]
    parts = []
    for i in range(max(len(e), len(a))):
        name = names[i] if i < len(names) else f"slot {i + 1}"
        ev = e[i] if i < len(e) else ""
        av = a[i] if i < len(a) else ""
        if _stated(ev) and _stated(av):
            if not field_value_agrees(fid, ev, av):
                parts.append(f"{name} differs")
        elif _stated(av):
            parts.append(f"{name} added by model")
        elif _stated(ev):
            parts.append(f"{name} left empty by model")
    return ", ".join(parts) or "every slot agrees"


def category(fid: str, value: str) -> str | None:
    v = norm(value)
    for c in CATEGORIES[fid]:
        if v.startswith(c):
            return c
    return None


def category_class(fid: str, want: str, got: str) -> str:
    e, a = category(fid, want), category(fid, got)
    if e is None:
        return "no category in key"
    if a is None:
        return "no category from model"
    return "category differs" if e != a else "same category but detail differs"


def words(v: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9$%]+", norm(v)) if len(w) >= 3 and w not in STOP}


def word_class(want: str, got: str) -> str:
    e, a = words(want), words(got)
    if not e or not a or not (e & a):
        return "no words shared"
    return "most words shared" if len(e & a) / len(e | a) >= 0.5 else "some words shared"


def classify(f: dict) -> str | None:
    """None when the field is right (TP agreeing) or both are empty (TN)."""
    fid, o = f["field"], f["outcome"]
    if o == "FN":
        return "missed"
    if o == "FP":
        return "invented"
    if o != "TP" or f.get("value_ok") is not False:
        return None
    want, got = _text(f["expected"]), _text(f["actual"])
    parts = []
    if fid in SLOTS:
        parts.append(slot_class(fid, want, got))
    if fid in CATEGORIES:
        parts.append(category_class(fid, want, got))
    parts.append(word_class(want, got))
    return "; ".join(parts)


def _safe(cls: str) -> str:
    """Refuse to print anything outside the closed vocabulary."""
    names = {n for ns in SLOTS.values() for n in ns} | {f"slot {i}" for i in range(1, 10)}
    for piece in re.split(r"; |, ", cls):
        if piece in FIXED:
            continue
        if not any(piece == f"{n} {p}" for n in names for p in SLOT_PHRASES):
            raise SystemExit("internal: a class outside the fixed list; stopped without printing it")
    return cls


def collect(reps, fields):
    """(case, field) -> Counter of classes over the repeats; plus repeats per case."""
    out = defaultdict(Counter)
    seen = Counter()
    right = Counter()
    for rep in reps:
        for s in rep:
            if not s:
                continue
            seen[s["id"]] += 1
            for f in s.get("fields") or []:
                if f["field"] not in fields:
                    continue
                cls = classify(f)
                if cls is None:
                    if f["outcome"] == "TP":
                        right[f["field"]] += 1
                    continue
                out[(s["id"], f["field"])][_safe(cls)] += 1
    return out, seen, right


def main(argv: list[str]) -> None:
    args = [a for a in argv if not a.startswith("--")]
    fields = DEFAULT
    if "--fields" in argv:
        fields = tuple(argv[argv.index("--fields") + 1].split(","))
        args = [a for a in args if a != argv[argv.index("--fields") + 1]]
    if not args:
        raise SystemExit(__doc__)
    b, b_seen, b_right = collect(load(args[0]), fields)
    d = collect(load(args[1]), fields) if len(args) > 1 else None
    print(f"branch run {args[0]}: {len(b_seen)} cases"
          + (f"; development run {args[1]}: {len(d[1])} cases" if d else ""))

    for fid in fields:
        rows = {k: c for k, c in b.items() if k[1] == fid}
        total = Counter()
        for c in rows.values():
            total.update(c)
        print(f"\n== {fid}: right {b_right[fid]}, missed {total['missed']}, invented {total['invented']}, "
              f"wrong {sum(n for k, n in total.items() if k not in ('missed', 'invented'))} ==")
        by_kind = Counter()
        for cls, n in total.items():
            for piece in cls.split("; "):
                by_kind[piece] += n
        for piece, n in sorted(by_kind.items(), key=lambda x: (-x[1], x[0])):
            print(f"  {n:3d}  {piece}")
        print("  -- by case (repeats out of the case's repeats) --")
        for (cid, _), c in sorted(rows.items()):
            line = "; ".join(f"{cls} x{n}" for cls, n in sorted(c.items()))
            line = f"  {cid}: {line} (of {b_seen[cid]})"
            if d is not None:
                dc = d[0].get((cid, fid))
                line += "   | development: " + ("right or empty" if not dc else
                                                  "; ".join(f"{cls} x{n}" for cls, n in sorted(dc.items())))
            print(line)
        if d is not None:
            only = sorted(k for k in d[0] if k[1] == fid and k not in b)
            print(f"  wrong on development only: {len(only)}"
                  + (" (" + ", ".join(k[0] for k in only) + ")" if only else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
