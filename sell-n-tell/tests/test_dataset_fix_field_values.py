"""Golden v1.5 -> v1.6: only the listed parts of the listed values change, and
only from the values they were reviewed with."""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

_ROOT = str(Path(__file__).resolve().parents[1])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from evals.dataset.fix_event_types import stage_args  # noqa: E402
from evals.dataset.fix_field_values import EDITS, apply  # noqa: E402


def _case(cid, fields):
    return {"eval_id": cid, "conversation": [{"intermediate_data": {"tool_uses": [
        {"name": "stage_visit_notes", "args": {"event_type": "Meeting", "contested": [], "must_capture": fields,
                                                "topics": []}}]}}]}


def _cases():
    return [
        _case("HS-007", {"U-01": "Pat | FD | unknown", "U-02": "no contact"}),
        _case("HL-003", {"U-09": "call credit | |", "U-07": "ETA request"}),
        _case("HS-015", {"U-09": "send the guide | |", "U-01": "Lee | GM | unknown"}),
        _case("HL-010", {"U-07": "back order"}),
        _case("HS-009", {"U-07": "thermostat on backorder", "U-09": "discuss | Kim |"}),
        _case("HL-015", {"U-04": "order placed", "U-07": "missing item"}),
        _case("MH-011", {"U-04": "order placed", "U-01": "Sam | | unknown"}),
        _case("HS-005", {"U-06": "buys from a prefered supplier", "U-07": "mispick"}),
        _case("TR-001", {"U-04": "order placed", "U-09": "training | we | next week"}),
    ]


def _set(cases, set_id="sellntell_golden_v1.5"):
    return {"eval_set_id": set_id, "name": "n", "description": "d", "eval_cases": cases}


def test_the_listed_parts_change_and_nothing_else():
    before = _set(_cases())
    after = apply(copy.deepcopy(before))
    out = {c["eval_id"]: stage_args(c)["must_capture"] for c in after["eval_cases"]}
    was = {c["eval_id"]: stage_args(c)["must_capture"] for c in before["eval_cases"]}
    assert after["eval_set_id"] == "sellntell_golden_v1.6"
    assert out["HS-007"]["U-01"] == "Pat | CE | unknown"                     # the name and authority kept
    assert out["HL-003"]["U-09"] == "call credit | rep |"
    assert out["HS-015"]["U-09"] == "send the guide | rep |"
    assert out["HL-010"]["U-07"] == "backorder"
    assert out["HS-009"]["U-07"] == "backorder: thermostat"
    assert out["HL-015"]["U-04"] == "order placed; return/credit"
    assert out["MH-011"]["U-04"] == "order placed; quote created"
    assert out["HS-005"]["U-06"] == "buys from a preferred supplier"         # one word, the rest kept
    edited = {(cid, field) for cid, field, *_ in EDITS}
    for cid, fields in was.items():                                          # every other value as it was
        for field, value in fields.items():
            if (cid, field) not in edited:
                assert out[cid][field] == value, (cid, field)


def test_only_v15_and_only_with_the_reviewed_values():
    with pytest.raises(SystemExit, match="v1.5 only"):
        apply(_set(_cases(), "sellntell_golden_v1.6"))                       # a second run is refused
    moved = _cases()
    stage_args(moved[0])["must_capture"]["U-01"] = "Pat | GM | unknown"
    with pytest.raises(SystemExit, match="HS-007 U-01: part 1 is not the reviewed value"):
        apply(_set(moved))
    whole = _cases()
    stage_args(whole[5])["must_capture"]["U-04"] = "order placed: PO"
    with pytest.raises(SystemExit, match="HL-015 U-04: not the reviewed value"):
        apply(_set(whole))
    word = _cases()
    stage_args(word[7])["must_capture"]["U-06"] = "buys from a preferred supplier"     # already spelled right
    with pytest.raises(SystemExit, match="HS-005 U-06: the reviewed word is not in the value once"):
        apply(_set(word))
    with pytest.raises(SystemExit, match="HL-010: not in the set"):
        apply(_set([c for c in _cases() if c["eval_id"] != "HL-010"]))
    gone = _cases()
    del stage_args(gone[1])["must_capture"]["U-09"]
    with pytest.raises(SystemExit, match="HL-003 U-09: no value"):
        apply(_set(gone))


def test_a_refused_set_is_left_as_it_was():
    data = _set(_cases())
    stage_args(data["eval_cases"][6])["must_capture"]["U-04"] = "quote created"     # MH-011 differs: refused
    before = copy.deepcopy(data)
    with pytest.raises(SystemExit):
        apply(data)
    assert data == before                                                    # checked first, changed after
