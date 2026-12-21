"""No golden note wording or answer-key value in what can teach the model or
the scorer -- the app (both prompts: extract() and the agent), the scorer, the
eval README and the tests: an example that is a golden case's own words
teaches the answer it is graded on.

Checked against the golden set:
- every quoted string (single or double quotes), and each part of it between
  "|", ";", ":" or "->": not a key value or a part of one (two words or
  more), nor three words or more of one;
- every line -- code, comments, multi-line strings, YAML: no key's contact,
  competitor or next-step owner name, and no five words in a row from a note.
The field categories, the campaign titles and a few everyday phrases are
allowed (ALLOWED).

    uv run python -m evals.golden_wording                 # exit 1 and file:line per hit
    uv run python -m evals.golden_wording --require-data  # also exit 2 without the golden set

It prints file, line and case ids, never the line, the note or the value. The
golden set holds customer data and may not be on the machine; the check then
says so and passes (tests/test_golden_wording.py skips), unless
--require-data. The eval runners (evals.extract_eval.run,
evals.agent_eval.run), which need the golden set anyway, run it before any
model call (preflight) and stop INVALID, exit 2, on a hit.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from evals.agent_eval.cases import DERIVED_FIELDS, EVALSET, load_cases
from evals.agent_eval.score import _CATEGORIES

ROOT = Path(__file__).resolve().parents[1]
FILES = ["app/**/*.py", "app/**/*.yaml", "evals/agent_eval/score.py", "evals/README.md", "tests/*.py"]
# The key-fix scripts' tests hand those scripts the key values they correct,
# as the scripts (evals/dataset/fix_*.py) hold them: by design, not examples.
SKIP = ("tests/test_dataset_fix_",)
# Words of the field sheet and the scorer, not of any note, and phrases every
# rep says. Lower case; a string, part or run equal to one of these is not
# checked.
ALLOWED = frozenset({
    "rep", "none", "unknown", "follow up", "back order", "spoke with", "met with",
    "spoke with contact", "spoke with target", "spoke with alternate", "no contact",
    "no answer", "no one", "not available", "not discussed", "outcome not covered",
    "create opportunity", "i will", "we will", "let me know", "to me", "gm",
    "we spoke on the phone",                    # extract.py: a comment on sentence layout
    "gave them a quote for the appliances",     # dispositions.py: the business's own example
    "don't save", "don't save this note",       # the confirmation step's own commands
    "property manager",                         # a job title
    "missing items", "miss picks",              # category spellings the scorer accepts (score.py)
}) | {" ".join(re.findall(r"[a-z0-9$']+", w)) for words in _CATEGORIES.values() for w in words}
_QUOTED = re.compile(r"\"([^\"\n]{3,})\"|'([^'\n]{3,})'")
_SPLIT = re.compile(r"\||->|;|:")
_RUN = 5            # words in a row that make a note's wording
_IN_VALUE = 3       # words that make a key value's wording
_SHORT = 3          # a part shorter than this, or with no letter, is not compared
_NAMED = {"U-01": 0, "U-06": 0, "U-09": 1}     # the part of each item that is a name
# An owner that is the rep, or no one, is no name.
_NOT_NAMES = frozenset({"rep", "the rep", "sales rep", "me", "we", "us", "unknown", "customer"})
# The voice agent's "skip" intent: a Python comment may start with it ("# 1. Skip in
# save_visit_notes ..."), so a contact of that name is not read as that first
# word. It still is anywhere else on the line, in every other line and file
# (README headings, YAML), and anywhere in extract()'s prompt module.
_COMMANDS = frozenset({"skip"})
_PROMPT_MODULE = "app/extraction/"
_COMMENT_START = re.compile(r"\s*#+\s*(?:\d+[.)]\s*)?([A-Za-z']+)")      # "# Skip", "# 1. Skip"


def _without_command(line: str) -> str:
    """The line without its comment's first word when that word is a command."""
    m = _COMMENT_START.match(line)
    if m and m.group(1).lower() in _COMMANDS:
        return line[:m.start(1)] + line[m.end(1):]
    return line


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9$']+", text.lower())


def _flat(text: str) -> str:
    return " ".join(_words(text))


# The allowed phrases long enough to be a run, cut out of a line first.
_LONG_ALLOWED = sorted((a for a in ALLOWED if len(a.split()) >= _RUN), key=len, reverse=True)


def hits(files: list[Path], cases) -> list[tuple[str, int, list[str]]]:
    """(path, line number, case ids) for every line that holds golden
    wording."""
    notes = {c.id: _flat(c.note) for c in cases}
    # U-03 restates the topic outcomes in catalog words ("discussed - 99 ...")
    raw = [(c.id, f, v) for c in cases for f, v in c.fields.items() if v and f not in DERIVED_FIELDS]
    values = [(i, _flat(p)) for i, _, v in raw for p in [v, *_SPLIT.split(v)]
              if len(_flat(p).split()) >= _IN_VALUE - 1]
    names = {(i, n) for i, f, v in raw if f in _NAMED and "|" in v
             for item in v.split(";") for parts in [item.split("|")] if len(parts) > _NAMED[f]
             for n in [parts[_NAMED[f]].strip()] if len(n) >= _SHORT
             and n.lower() not in _NOT_NAMES}
    titles = {_flat(t) for c in cases for t in c.planned_topics}
    out = []
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        commands_ok = path.suffix == ".py" and not rel.startswith(_PROMPT_MODULE)
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            ids = {i for a, b in _QUOTED.findall(line) for i in _found(a or b, values, titles)}
            ids |= _runs(line, notes, titles)
            named_in = _without_command(line) if commands_ok else line
            ids |= {i for i, name in names if _named(name, named_in)}
            if ids:
                out.append((path.relative_to(ROOT).as_posix(), n, sorted(ids)))
    return out


def _named(name: str, line: str) -> bool:
    """The name as a word, with or without "'s": as the key writes it, in
    Title Case or in capitals ("Quinn's order", "ACME SUPPLY"); a name of two
    words or more in any case ("acme supply"). A one-word name in lower case
    is not read: several are also words ("grant", "rob"). Not inside a
    longer word or a contraction ("Don" is not in "Don't")."""
    forms = {name, name.title(), name.upper()}
    flags = re.IGNORECASE if " " in name.strip() else 0
    pattern = "|".join(re.escape(f) for f in forms)
    return re.search(rf"(?<![\w']|\.)(?:{pattern})(?:'s\b|(?!\w|'\w))", line, flags) is not None


def _found(quoted: str, values: list, titles: set) -> set[str]:
    """Cases whose key holds the quoted string or a part of it."""
    ids: set[str] = set()
    whole = _flat(quoted)
    if whole in ALLOWED:
        return ids
    for part in {_flat(p) for p in _SPLIT.split(quoted)} | {whole}:
        label = re.sub(r"^\d+ ", "", part)     # a disposition code and its label ("99 outcome not covered")
        if len(part) < _SHORT or not re.search("[a-z]", part) or label in ALLOWED or any(part in t for t in titles):
            continue
        long = len(part.split()) >= _IN_VALUE
        ids |= {i for i, v in values if part == v or (long and f" {part} " in f" {v} ")}
    return ids


def _runs(text: str, notes: dict, titles: set) -> set[str]:
    """Cases whose note holds five words in a row of ``text`` (an allowed
    phrase and a campaign title excepted)."""
    whole, ids = _flat(text), set()
    for a in _LONG_ALLOWED:
        whole = whole.replace(a, " | ")
    for chunk in whole.split(" | "):
        w = chunk.split()
        for k in range(len(w) - _RUN + 1):
            run = " ".join(w[k:k + _RUN])
            if not any(run in t for t in titles):
                ids |= {i for i, t in notes.items() if f" {run} " in f" {t} "}
    return ids


def files() -> list[Path]:
    """The files checked: FILES less SKIP."""
    return sorted({p for pattern in FILES for p in ROOT.glob(pattern)
                   if not p.relative_to(ROOT).as_posix().startswith(SKIP)})


def preflight(cases) -> str | None:
    """For the eval runners, which have the golden set: a problem that makes
    the run INVALID when the app, scorer, README or tests hold golden wording,
    else None. Run before any model call, so a prompt example copied from a
    note stops the run that would be graded on it."""
    found = hits(files(), cases)
    if not found:
        return None
    where = ", ".join(f"{p}:{n}" for p, n, _ in found[:5])
    return (f"{len(found)} line(s) hold golden wording ({where}); "
            "run `python -m evals.golden_wording` and replace them")


def main(argv: list[str] | None = None) -> int:
    """Exit 0 clean, 1 on a hit; with --require-data, 2 when the golden set is
    missing (a gate that must not pass by checking nothing). An unknown
    argument exits 2, so a misspelt flag does not pass by checking nothing."""
    ap = argparse.ArgumentParser(description="No golden wording in the prompts, scorer or tests.")
    ap.add_argument("--require-data", action="store_true",
                    help="exit 2 when the golden set is missing (for a gate)")
    args = ap.parse_args(argv)
    if not EVALSET.exists():
        print(f"golden set not found ({EVALSET}); nothing checked")
        return 2 if args.require_data else 0
    checked = files()
    found = hits(checked, load_cases(strict=False))
    for path, n, ids in found:
        print(f"{path}:{n} -> {', '.join(ids[:5])}")
    print(f"{len(found)} lines hold golden wording ({len(checked)} files)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
