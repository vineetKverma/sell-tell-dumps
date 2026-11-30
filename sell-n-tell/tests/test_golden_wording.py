"""No golden note wording or key value in the prompts, the scorer or the
tests (evals/golden_wording.py). Reads the golden set, so it skips without it."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_ROOT = str(Path(__file__).resolve().parents[1])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from evals import golden_wording as gw  # noqa: E402
from evals.agent_eval.cases import EVALSET, Case, load_cases  # noqa: E402


def _case(note: str, fields: dict) -> Case:
    return Case("XX-001", "HS", note, ["Topic A"], "Meeting", [], fields)


def test_each_kind_of_golden_wording_is_found_and_everyday_words_are_not(tmp_path, monkeypatch):
    # Made-up case: the check reads only what it is given.
    case = _case("Talked to Quinn about the walk-in cooler door seals that keep failing.",
                 {"U-01": "Quinn | chef | unknown", "U-04": "order placed: 4 seals",
                  "U-09": "send seal sizes | Rowan |"})
    src = tmp_path / "x.py"
    src.write_text('a = "Quinn | | unknown"\n'                       # 1 a key's contact name
                   'b = "the walk-in cooler door seals"\n'           # 2 five words of the note
                   "c = 'order placed: 4 seals'\n"                   # 3 the key value, single quotes
                   "# the walk-in cooler door seals in a comment\n"  # 4 a note's run in a comment
                   "d = 'ask Rowan'\n"                               # 5 a next step's owner
                   'e = "order placed: PO received"\n'               # the category, other words
                   'f = "follow up | rep |"\n'                       # everyday words; the rep is no name
                   "g = 'it is the door'\n", encoding="utf-8")
    monkeypatch.setattr(gw, "ROOT", tmp_path)
    found = {line for _, line, _ in gw.hits([src], [case])}
    assert found == {1, 2, 3, 4, 5}


@pytest.mark.parametrize("name,line,found", [
    ("Quinn", "Quinn's order", True),               # with "'s"
    ("Quinn", "met QUINN", True),                   # capitals
    ("Quinn", "met Quinn.", True),
    ("Acme Supply", "ACME SUPPLY", True),
    ("Acme Supply", "acme supply's price", True),   # two words: any case
    ("Quinn", "met quinn", False),                  # one word in lower case: a limit (names that are words)
    ("Grant", "@pytest.grant.skip", False),          # code
    ("Grant", "grant the request", False),           # the word
    ("Grant", "met Grant today", True),
    ("Rob", "Rob't", False),                         # a contraction
    ("Al", "approval", False),                      # inside a word
])
def test_name_forms(name, line, found):
    assert gw._named(name, line) is found


def test_the_agent_prompts_are_checked():
    names = {p.name for p in gw.files()}
    assert {"behavioral_rules.yaml", "prompt_blocks.py", "extract.py", "score.py"} <= names


@pytest.mark.skipif(not EVALSET.exists(), reason="golden eval data not present")
def test_no_golden_wording_in_the_prompts_scorer_or_tests():
    found = gw.hits(gw.files(), load_cases(strict=False))
    assert not found, [f"{p}:{n} -> {', '.join(ids[:3])}" for p, n, ids in found]
