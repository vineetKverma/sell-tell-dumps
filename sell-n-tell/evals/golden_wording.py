"""No golden note wording or answer-key value in the prompt, the scorer, the
eval README or the tests: an example that is a golden case's own words
teaches the model (or the scorer) the answer it is graded on.

Every quoted string in those files is checked against the golden set: the
string, or a part of it between "|", ";", ":" or "->", must not be a key value
or a part of one (two words or more), nor three words or more of one; it must
not hold a key's contact or competitor name; and no five words in a row from it
may be in a note. The field categories, the campaign titles and a few
everyday phrases are allowed (ALLOWED).

    uv run python -m evals.golden_wording        # exit 1 and file:line per hit

It prints where the string is and which cases hold it, never the note or the
key value. The golden set holds customer data and may not be on the machine;
the check then says so and passes (tests/test_golden_wording.py skips).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from evals.agent_eval.cases import DERIVED_FIELDS, EVALSET, load_cases
from evals.agent_eval.score import _CATEGORIES

ROOT = Path(__file__).resolve().parents[1]
FILES = ["app/extraction/*.py", "evals/agent_eval/score.py", "evals/README.md", "tests/*.py"]
# The key-fix scripts' tests hand those scripts the key values they correct,
# as the scripts (evals/dataset/fix_*.py) hold them: by design, not examples.
SKIP = ("tests/test_dataset_fix_",)
# Words of the field sheet and the scorer, not of any note, and phrases every
# rep says. Lower case; a string or part equal to one of these is not checked.
ALLOWED = frozenset({
    "rep", "none", "unknown", "follow up", "back order", "spoke with", "met with",
    "spoke with contact", "spoke with target", "spoke with alternate", "no contact",
    "no answer", "no one", "not available", "not discussed", "outcome not covered",
    "create opportunity", "i will", "we will", "let me know", "to me", "gm",
    "we spoke on the phone",                    # extract.py: a comment on sentence layout
    "gave them a quote for the appliances",     # dispositions.py: the business's own example
    "don't save", "don't save this note",       # the confirmation step's own commands
    "property manager",                         # a job title
}) | {" ".join(re.findall(r"[a-z0-9$']+", w)) for words in _CATEGORIES.values() for w in words}
_QUOTED = re.compile(r'"([^"\n]{3,})"')
_SPLIT = re.compile(r"\||->|;|:")
_RUN = 5            # words in a row that make a note's wording
_IN_VALUE = 3       # words that make a key value's wording
_SHORT = 3          # a part shorter than this, or with no letter, is not compared
_NAMED = frozenset({"U-01", "U-06"})     # the first part is a name


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9$']+", text.lower())


def _flat(text: str) -> str:
    return " ".join(_words(text))


def hits(files: list[Path], cases) -> list[tuple[str, int, str, list[str]]]:
    """(path, line, the quoted string, case ids) for every string that is
    golden wording."""
    notes = {c.id: _flat(c.note) for c in cases}
    # U-03 restates the topic outcomes in catalog words ("discussed - 99 ...")
    raw = [(c.id, f, v) for c in cases for f, v in c.fields.items() if v and f not in DERIVED_FIELDS]
    values = [(i, _flat(p)) for i, _, v in raw for p in [v, *_SPLIT.split(v)]
              if len(_flat(p).split()) >= _IN_VALUE - 1]
    # a person's or a company's name: the first part of U-01 / U-06 written in parts
    names = {(i, n) for i, f, v in raw if f in _NAMED and "|" in v
             for n in [v.split("|")[0].strip()] if len(n) >= _SHORT}
    titles = {_flat(t) for c in cases for t in c.planned_topics}
    out = []
    for path in files:
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for quoted in _QUOTED.findall(line):
                ids = set(_found(quoted, notes, values, titles))
                ids |= {i for i, name in names if re.search(rf"(?<![\w']){re.escape(name)}(?![\w'])", quoted)}
                if ids:
                    out.append((str(path.relative_to(ROOT)), n, quoted, sorted(ids)))
    return out


def _found(quoted: str, notes: dict, values: list, titles: set) -> list[str]:
    ids: set[str] = set()
    whole = _flat(quoted)
    if whole in ALLOWED:
        return []
    for part in {_flat(p) for p in _SPLIT.split(quoted)} | {whole}:
        label = re.sub(r"^\d+ ", "", part)     # a disposition code and its label ("99 outcome not covered")
        if len(part) < _SHORT or not re.search("[a-z]", part) or label in ALLOWED or any(part in t for t in titles):
            continue
        long = len(part.split()) >= _IN_VALUE
        ids |= {i for i, v in values if part == v or (long and f" {part} " in f" {v} ")}
    w = whole.split()
    for k in range(len(w) - _RUN + 1):
        run = " ".join(w[k:k + _RUN])
        if run not in ALLOWED and not any(run in t for t in titles):
            ids |= {i for i, t in notes.items() if f" {run} " in f" {t} "}
    return sorted(ids)


def files() -> list[Path]:
    """The files checked: FILES less SKIP."""
    return sorted({p for pattern in FILES for p in ROOT.glob(pattern)
                   if not p.relative_to(ROOT).as_posix().startswith(SKIP)})


def main() -> int:
    if not EVALSET.exists():
        print(f"golden set not found ({EVALSET}); nothing checked")
        return 0
    checked = files()
    found = hits(checked, load_cases(strict=False))
    for path, n, quoted, ids in found:
        print(f"{path}:{n}: {quoted!r} -> {', '.join(ids[:5])}")
    print(f"{len(found)} quoted strings are golden wording ({len(checked)} files)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
