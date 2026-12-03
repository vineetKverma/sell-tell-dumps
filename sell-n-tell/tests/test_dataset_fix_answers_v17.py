"""Golden v1.6 -> v1.7: only the listed topics, event types and field values
change, only from the values they were reviewed with, and not while an answer
is pending. The stand-in cases are built from the script's own lists."""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

_ROOT = str(Path(__file__).resolve().parents[1])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from evals.dataset import fix_answers_v17 as fx  # noqa: E402
from evals.dataset.fix_event_types import stage_args  # noqa: E402


def _cases() -> list[dict]:
    """One case per listed id holding the reviewed values, plus an untouched
    field and topic on each, and one case the script does not list."""
    args: dict[str, dict] = {}

    def case(cid):
        return args.setdefault(cid, {"event_type": "On-site visit", "contested": [], "topics": [
            {"topic": "Other Campaign", "discussed": True, "disposition_code": 1}],
            "must_capture": {"U-10": "kept", "U-03": "Other Campaign: discussed - 1 Create Opportunity"}})

    for cid, title, (discussed, code), _new, _why in fx.TOPICS:
        a = case(cid)
        a["topics"].append({"topic": title, "discussed": discussed, "disposition_code": code})
        a["must_capture"]["U-03"] += " | " + fx._u03(title, discussed, code)
    for cid, was, _new, _why in fx.EVENTS:
        case(cid)["event_type"] = was
    for cid, field, part, was, _new, _why in fx.FIELDS:
        value = f"some {was} words" if part == fx.WORD else was
        fields = case(cid)["must_capture"]
        if value is not None:                   # a value the key left out stays absent
            fields[field] = value
    case("ZZ-001")
    return [{"eval_id": cid, "conversation": [{"intermediate_data": {"tool_uses": [
        {"name": "stage_visit_notes", "args": a}]}}]} for cid, a in args.items()]


def _set(cases, set_id="sellntell_golden_v1.6"):
    return {"eval_set_id": set_id, "name": "n", "description": "d", "eval_cases": cases}


def test_it_refuses_while_an_answer_is_pending():
    with pytest.raises(SystemExit, match="waiting on the product manager"):
        fx.apply(_set(_cases()))


def test_the_listed_values_change_and_nothing_else():
    before = _set(_cases())
    after = fx.apply(copy.deepcopy(before), pending=[])
    assert after["eval_set_id"] == "sellntell_golden_v1.7"
    was = {c["eval_id"]: stage_args(c) for c in before["eval_cases"]}
    out = {c["eval_id"]: stage_args(c) for c in after["eval_cases"]}
    for cid, title, _was, (discussed, code), _why in fx.TOPICS:
        t = next(t for t in out[cid]["topics"] if t["topic"] == title)
        assert (t["discussed"], t["disposition_code"]) == (discussed, code)
        assert fx._u03(title, discussed, code) in out[cid]["must_capture"]["U-03"].split(" | ")
        assert "Other Campaign: discussed - 1 Create Opportunity" in out[cid]["must_capture"]["U-03"]
    for cid, _was, new, _why in fx.EVENTS:
        assert out[cid]["event_type"] == new
    for cid, field, part, _was, new, _why in fx.FIELDS:
        assert out[cid]["must_capture"][field] == (f"some {new} words" if part == fx.WORD else new)
    assert out["ZZ-001"] == was["ZZ-001"]                                   # an unlisted case as it was
    for cid in out:
        assert out[cid]["must_capture"]["U-10"] == "kept"
        assert next(t for t in out[cid]["topics"] if t["topic"] == "Other Campaign") == \
            {"topic": "Other Campaign", "discussed": True, "disposition_code": 1}


def test_a_moved_value_is_refused_and_the_set_left_as_it_was():
    for move in (
        lambda a: a["MH-002"]["topics"][1].update(disposition_code=5),          # already 5
        lambda a: a["IS-010"].update(event_type="On-site visit"),                # not blank
        lambda a: a["IS-011"].update(contested=["event_type"]),                  # contested
        lambda a: a["IS-014"]["must_capture"].update({"U-06": "spelled right"}),  # the word gone
        lambda a: a["IN-011"]["must_capture"].update({"U-06": "| something"}),    # no longer empty
        lambda a: a["MH-002"]["must_capture"].update({"U-03": "x"}),             # U-03 not in step
    ):
        data = _set(_cases())
        move({c["eval_id"]: stage_args(c) for c in data["eval_cases"]})
        frozen = copy.deepcopy(data)
        with pytest.raises(SystemExit, match="not applied"):
            fx.apply(data, pending=[])
        assert data == frozen                                                   # checked first, changed after


def test_only_from_v16_and_every_listed_case_present():
    with pytest.raises(SystemExit, match=r"v1\.6 only"):
        fx.apply(_set(_cases(), "sellntell_golden_v1.7"), pending=[])           # a second run is refused
    with pytest.raises(SystemExit, match="TR-001: not in the set"):
        fx.apply(_set([c for c in _cases() if c["eval_id"] != "TR-001"]), pending=[])
