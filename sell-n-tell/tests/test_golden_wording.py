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
from evals.agent_eval import run as agent_run  # noqa: E402
from evals.agent_eval.cases import EVALSET, Case, load_cases  # noqa: E402
from evals.extract_eval import run as extract_run  # noqa: E402

INVALID = 2         # the exit code of a run or gate that cannot be trusted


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


def test_a_command_word_is_not_read_as_a_name_only_as_a_python_comments_first_word(tmp_path, monkeypatch):
    # A made-up command word: the real one is also a contact's name in the key.
    monkeypatch.setattr(gw, "_COMMANDS", frozenset({"halt"}))
    case = _case("A made-up note.", {"U-01": "Halt | | unknown; Quinn | | unknown"})
    lines = ('# Halt in save_visit_notes asks for confirmation\n# met Quinn\nEXAMPLE = "Halt | buyer |"\n'
             "# met Halt at the store\n    # Halt, then Halt said the order was late\n"
             "        # 1. Halt in a numbered comment\n")
    tool = tmp_path / "app" / "voice_notes_agent" / "tools.py"
    prompt = tmp_path / "app" / "extraction" / "extract.py"
    for path in (tool, prompt):
        path.parent.mkdir(parents=True)
        path.write_text(lines, encoding="utf-8")
    readme, rules = tmp_path / "README.md", tmp_path / "rules.yaml"
    readme.write_text("## Halt and the buyer\n", encoding="utf-8")
    rules.write_text("# Halt in a YAML comment\n", encoding="utf-8")
    monkeypatch.setattr(gw, "ROOT", tmp_path)
    found = {(p, line) for p, line, _ in gw.hits([tool, prompt, readme, rules], [case])}
    assert found == {("app/voice_notes_agent/tools.py", 2),       # the other name still is
                     ("app/voice_notes_agent/tools.py", 3),       # the name in code, not a comment
                     ("app/voice_notes_agent/tools.py", 4),       # the name later in a comment
                     ("app/voice_notes_agent/tools.py", 5),       # the first word only: the second is read
                     ("README.md", 1), ("rules.yaml", 1),         # not a Python file
                     *{("app/extraction/extract.py", n) for n in range(1, 7)}}   # the prompt module: every line


def test_require_data_fails_without_the_golden_set(tmp_path, monkeypatch):
    monkeypatch.setattr(gw, "EVALSET", tmp_path / "missing.json")
    assert gw.main([]) == 0                    # a local check passes, saying nothing was checked
    assert gw.main(["--require-data"]) == INVALID    # a gate does not


@pytest.mark.parametrize("flag", ["--require_data", "--requires-data", "require-data"])
def test_a_misspelt_flag_stops_instead_of_passing(flag, tmp_path, monkeypatch):
    monkeypatch.setattr(gw, "EVALSET", tmp_path / "missing.json")
    with pytest.raises(SystemExit) as stop:
        gw.main([flag])
    assert stop.value.code == INVALID


def test_preflight_names_the_lines(tmp_path, monkeypatch):
    case = _case("Talked to Quinn about the walk-in cooler door seals that keep failing.", {"U-01": "Quinn | chef | unknown"})
    src = tmp_path / "x.py"
    src.write_text('a = "fine"\n# the walk-in cooler door seals\n', encoding="utf-8")
    monkeypatch.setattr(gw, "ROOT", tmp_path)
    monkeypatch.setattr(gw, "files", lambda: [src])
    assert "x.py:2" in gw.preflight([case])
    src.write_text('a = "fine"\n', encoding="utf-8")
    assert gw.preflight([case]) is None


# The two runner tests need no golden set (a made-up case stands in), so they
# run in CI too: dropping the preflight call from either runner fails them.
def test_the_extract_runner_stops_invalid_before_any_call(monkeypatch, capsys):
    def no_call(location):
        raise AssertionError("a model call was made")

    monkeypatch.setattr(extract_run, "set_cases", lambda name, limit=None: [_case("A made-up note.", {})])
    monkeypatch.setattr(extract_run, "_client", no_call)
    monkeypatch.setattr(gw, "preflight", lambda cases: "1 line(s) hold golden wording (x.py:1)")
    monkeypatch.setattr(sys, "argv", ["run", "--model", "stand-in", "--no-descriptions"])
    with pytest.raises(SystemExit) as stop:
        extract_run.main()
    assert stop.value.code == INVALID
    assert "INVALID: 1 line(s) hold golden wording" in capsys.readouterr().out


def test_the_agent_runner_stops_invalid_before_the_app_starts(monkeypatch, capsys):
    def no_app(*args, **kwargs):
        raise AssertionError("the app was started")

    cases = [_case("A made-up note.", {})]
    monkeypatch.setattr(agent_run, "load_cases", lambda *a, **k: cases)
    monkeypatch.setattr(agent_run, "quick_subset", lambda c: c)
    monkeypatch.setattr(agent_run, "load_priorities", lambda *a, **k: {})
    monkeypatch.setattr(agent_run, "Judge", lambda *a, **k: None)   # it builds a model client
    monkeypatch.setattr(agent_run, "app_running", no_app)
    monkeypatch.setattr(gw, "preflight", lambda cases: "1 line(s) hold golden wording (x.py:1)")
    monkeypatch.setattr(sys, "argv", ["run", "quick"])
    with pytest.raises(SystemExit) as stop:
        agent_run.main()
    assert stop.value.code == INVALID
    assert "INVALID -- 1 line(s) hold golden wording" in capsys.readouterr().err


def test_the_agent_prompts_are_checked():
    names = {p.name for p in gw.files()}
    assert {"behavioral_rules.yaml", "prompt_blocks.py", "extract.py", "score.py"} <= names


@pytest.mark.skipif(not EVALSET.exists(), reason="golden eval data not present")
def test_no_golden_wording_in_the_prompts_scorer_or_tests():
    found = gw.hits(gw.files(), load_cases(strict=False))
    assert not found, [f"{p}:{n} -> {', '.join(ids[:3])}" for p, n, ids in found]
