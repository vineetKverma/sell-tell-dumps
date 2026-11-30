"""No golden note wording or key value in the prompt, the scorer or the tests
(evals/golden_wording.py). Reads the golden set, so it skips without it."""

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


def test_a_copied_value_or_note_run_is_found_and_everyday_words_are_not(tmp_path, monkeypatch):
    # Made-up case: the check reads only what it is given.
    case = _case("Talked to Quinn about the walk-in cooler door seals that keep failing.",
                 {"U-01": "Quinn | chef | unknown", "U-04": "order placed: 4 seals"})
    src = tmp_path / "x.py"
    src.write_text('a = "Quinn | | unknown"\n'                       # a key value's name
                   'b = "the walk-in cooler door seals"\n'           # five words of the note
                   'c = "order placed: 4 seals"\n'                   # the key value
                   'd = "order placed: PO received"\n'               # the category, other words
                   'e = "follow up"\n', encoding="utf-8")
    monkeypatch.setattr(gw, "ROOT", tmp_path)
    found = {line for _, line, _, _ in gw.hits([src], [case])}
    assert found == {1, 2, 3}


@pytest.mark.skipif(not EVALSET.exists(), reason="golden eval data not present")
def test_no_golden_wording_in_the_prompt_scorer_or_tests():
    found = gw.hits(gw.files(), load_cases(strict=False))
    assert not found, [f"{p}:{n} -> {', '.join(ids[:3])}" for p, n, _, ids in found]
