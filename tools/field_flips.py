"""Which must-capture values changed verdict between the committed scorer and
the working copy's -- read-only, no model calls. Prints case ids, field ids,
repeat numbers and verdicts only: never a key value or a model value.

    cd <repo>
    uv run python C:/tmp/field_flips.py <run> [<run> ...] [--old <commit>] [--why] [--case ID,ID]

--case adds every stated value of those cases, changed or not, with its shape.

--why adds the shape of each changed value, and for U-01 / U-06 / U-09
answers with an unexpected "|" count, how many agree by the parts reading
only, the whole reading only, both or neither, and how they were scored
(the U-01 "unknown" guard can make one wrong although a reading agrees). The
shape of each changed value, still no words of it: for the
fields in parts, the "|" count of key and answer and whether each part
agrees now; for U-04 / U-07, each key item's category (a catalog word) and
whether it has a detail (a comma list of categories is read as items), each
answer item's category or "free" (and whether each key category is in it, as
the scorer reads it), and whether each key item is found.

The old scorer is evals/agent_eval/score.py at <commit> (default HEAD); the
new one is the file in the working copy. Each saved record (raw_golden_r*.jsonl)
is compared with the key in evals/v1 the way score_case does: only where both
state a value (TP), contested and derived fields skipped.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, os.getcwd())
from evals.agent_eval.cases import DERIVED_FIELDS, load_cases  # noqa: E402
from evals.agent_eval import score as new  # noqa: E402
from evals.agent_eval.score import _stated, field_value_agrees  # noqa: E402


def why(fid: str, want: str, got: str) -> str:
    """The shape of a key value and an answer, never their words. For a field
    of several items in parts, each answer item in turn."""
    if fid in new._PARTS and fid in new._SEVERAL and ";" in got:
        items = new._items(got)
        return f"answer {len(items)} items: " + " / ".join(
            f"item {k + 1} [{_why_parts(fid, want, item)}]" for k, item in enumerate(items))
    if fid in new._PARTS:
        return _why_parts(fid, want, got)
    return _why_other(fid, want, got)


def _why_parts(fid: str, want: str, got: str) -> str:
    n = new._PARTS[fid]
    if "|" not in want:
        return f"key has no '|'; answer has {got.count('|')}"
    parts = [p.strip() for p in want.split("|")][:n]
    parted = "|" in got
    theirs = new._split(got, n) if parted else None
    verdicts = []
    for i, part in enumerate(parts):
        if new._empty(part) and (fid, i) not in new._ALWAYS:
            verdicts.append(f"p{i}:key empty")
            continue
        rule = new._PART_RULES.get((fid, i), new._same_part)
        ok = rule(part, theirs[i] if parted else got, parted, parts)
        verdicts.append(f"p{i}:{'ok' if ok else 'differs'}")
    old_path = "parts" if got.count("|") == n - 1 else "whole"
    said = ""
    if fid == "U-01":     # the authority each reading finds: catalog words only
        whole = new._clean(got)
        for p in parts[:2]:
            if not new._empty(p):
                whole = new._drop_words(whole, new._clean(p))
        said = f"; authority said: whole {sorted(new._authority(whole)) or 'none'}"
        if parted:
            said += f", in parts {sorted(new._authority(theirs[2])) or 'none'}"
    return (f"key '|' {want.count('|')}, answer '|' {got.count('|')} "
            f"(old read: {old_path}); now: {', '.join(verdicts)}{said}")


def _why_other(fid: str, want: str, got: str) -> str:
    if fid in new._CATEGORIES:
        keys = new._key_items(fid, want)
        labels = []
        for k in keys:
            kcat, kdet = new._category_of(fid, k)
            labels.append("wording, no category" if kcat is None else kcat + (" + detail" if kdet else ""))
        listed = " (a comma list, read as items)" if len(keys) > len(new._items(want)) else ""
        key = f"key {len(labels)} item(s){listed}: {', '.join(labels)}"
        items = []
        for item in new._items(got) + new._listed(fid, got):
            acat, adet = new._category_of(fid, item)
            if acat:
                items.append(acat)
                continue
            # free wording: is each key category in it (as the scorer reads it), negated there?
            seen = []
            for k in keys:
                kcat, _ = new._category_of(fid, k)
                if kcat:
                    said = new._CATEGORY_IN[kcat].search(adet)
                    seen.append(f"{kcat} {'in' if said else 'not in'}"
                                f"{', negated' if said and new._stems(said.group(0)) & new._negated(item) else ''}")
            items.append("free" + (f" ({'; '.join(seen)})" if seen else ""))
        found = [("found" if any(new._item_agrees(fid, k, a) for a in new._items(got) + new._listed(fid, got))
                  else "not found") for k in keys]
        return (f"{key}; answer {len(items)} item(s): {', '.join(items)}; "
                f"key items: {', '.join(found)}")
    return ""


def old_scorer(commit: str):
    src = subprocess.run(["git", "show", f"{commit}:./evals/agent_eval/score.py"],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    path = Path(tempfile.mkdtemp()) / "old_score.py"
    path.write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("old_score", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.field_value_agrees


def main() -> None:
    args = sys.argv[1:]
    commit = "HEAD"
    if "--old" in args:
        i = args.index("--old")
        commit = args[i + 1]
        del args[i:i + 2]
    show = "--why" in args
    if show:
        args.remove("--why")
    only = set()
    if "--case" in args:
        i = args.index("--case")
        only = set(args[i + 1].split(","))
        del args[i:i + 2]
    old = old_scorer(commit)
    cases = {c.id: c for c in load_cases(strict=False)}
    for run in args:
        flips = []
        listed = []          # --case: every stated value of those cases, changed or not
        total = Counter()
        off = Counter()      # answers with an unexpected "|" count, by which reading agrees
        for raw in sorted(Path(run).glob("raw_golden_r*.jsonl")):
            rep = raw.stem.rsplit("_r", 1)[1]
            for line in raw.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                row = json.loads(line)
                case, rec = cases.get(row.get("id")), row.get("record")
                if case is None or rec is None:
                    continue
                got_fields = rec.get("must_capture") or {}
                for fid, want in case.fields.items():
                    if fid in DERIVED_FIELDS or fid in case.contested:
                        continue
                    got = got_fields.get(fid)
                    if not (_stated(want) and _stated(got)):
                        continue
                    a, b = old(fid, want, got), field_value_agrees(fid, want, got)
                    if case.id in only:
                        listed.append((fid, case.id, rep, "right" if a else "wrong", "right" if b else "wrong",
                                       why(fid, want, got)))
                    if fid in new._PARTS and "|" in want:
                        n = new._PARTS[fid]
                        parts = [p.strip() for p in want.split("|")][:n]
                        for item in (new._items(got) if fid in new._SEVERAL else [got]):
                            if item.count("|") in (0, n - 1):
                                continue
                            by_parts = new._read(fid, parts, new._split(item, n), item)
                            whole = new._read(fid, parts, None, item)
                            how = ("both readings" if by_parts and whole else "parts only" if by_parts
                                   else "whole only" if whole else "neither")
                            off[(fid, how, "item agrees" if new._item_agrees(fid, want, item) else "item fails")] += 1
                    if a != b:
                        flips.append((fid, case.id, rep, "right" if a else "wrong", "right" if b else "wrong",
                                      why(fid, want, got) if show else ""))
                        total[(fid, "now right" if b else "now wrong")] += 1
        print(f"== {Path(run).name}: {len(flips)} values changed verdict ==")
        for fid, cid, rep, a, b, shape in sorted(flips):
            print(f"   {fid} {cid} r{rep}: {a} -> {b}" + (f"  [{shape}]" if shape else ""))
        for (fid, what), n in sorted(total.items()):
            print(f"   {fid} {what}: {n}")
        if show:
            print(f"   unexpected '|' count: {sum(off.values())} answer items")
            for (fid, how, verdict), n in sorted(off.items()):
                print(f"   {fid} {how} -> {verdict}: {n}")
        if only:
            print(f"   -- cases {', '.join(sorted(only))}, every stated value (old -> now) --")
            for fid, cid, rep, a, b, shape in sorted(listed):
                print(f"   {fid} {cid} r{rep}: {a} -> {b}" + (f"  [{shape}]" if shape else ""))


if __name__ == "__main__":
    main()
