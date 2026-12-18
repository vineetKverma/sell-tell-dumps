"""Golden v1.6 -> v1.7: only the listed topics, event types and field values
change, and only from the values they were reviewed with. The stand-in cases
are built from the script's own lists."""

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

# Made-up contacts stand in for the key's: the script holds only hashes of
# the real values and places in the real notes.
SPLIT_VALUE = "Cy, Di, and Ed | GM | orders"
ADD_VALUE, ADD_NOTE = "Uma | | unknown", "Met with Uma and Bo today."


@pytest.fixture(autouse=True)
def _stand_in_contacts(monkeypatch):
    monkeypatch.setattr(fx, "SPLIT", [("SP-001", fx._sha12(SPLIT_VALUE), "w")])
    start = ADD_NOTE.index("Bo")
    monkeypatch.setattr(fx, "ADD", [("AD-001", fx._sha12(ADD_VALUE), (start, start + 2), fx._sha12("Bo"),
                                     "pm", "unknown", "w")])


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
    case("SP-001")["must_capture"]["U-01"] = SPLIT_VALUE
    case("AD-001")["must_capture"]["U-01"] = ADD_VALUE
    case("ZZ-001")
    notes = {"AD-001": ADD_NOTE}
    return [{"eval_id": cid, "conversation": [{"user_content": {"parts": [{"text": notes.get(cid, "A note.")}]},
                                               "intermediate_data": {"tool_uses": [
        {"name": "stage_visit_notes", "args": a}]}}]} for cid, a in args.items()]


def _set(cases, set_id="sellntell_golden_v1.6"):
    return {"eval_set_id": set_id, "name": "n", "description": "d", "eval_cases": cases}


def test_the_listed_values_change_and_nothing_else():
    before = _set(_cases())
    after = fx.apply(copy.deepcopy(before))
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
    assert out["SP-001"]["must_capture"]["U-01"] == "Cy | GM | orders; Di | GM | orders; Ed | GM | orders"
    assert out["AD-001"]["must_capture"]["U-01"] == "Uma | | unknown; Bo | pm | unknown"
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
        lambda a: a["IN-008"]["must_capture"].update({"U-04": None}),            # already blank
        lambda a: a["SP-001"]["must_capture"].update({"U-01": "Cy | GM | orders"}),  # not the reviewed value
        lambda a: a["AD-001"]["must_capture"].update({"U-01": "Uma | | orders"}),    # not the reviewed value
    ):
        data = _set(_cases())
        move({c["eval_id"]: stage_args(c) for c in data["eval_cases"]})
        frozen = copy.deepcopy(data)
        with pytest.raises(SystemExit, match="not applied"):
            fx.apply(data)
        assert data == frozen                                                   # checked first, changed after


def test_every_new_meeting_has_a_contact_outcome():
    # v1.3's rule (fix_contact_outcome.py): a Meeting with a blank U-02 is "spoke with
    # contact". MH-013's is contested, so it is left.
    filled = {cid for cid, field, _part, _was, new, _why in fx.FIELDS if (field, new) == ("U-02", "spoke with contact")}
    assert filled == {cid for cid, _was, new, _why in fx.EVENTS if new == "Meeting"} - {"MH-013"}


def test_a_changed_note_is_refused():
    data = _set(_cases())
    note = next(c for c in data["eval_cases"] if c["eval_id"] == "AD-001")["conversation"][0]
    note["user_content"]["parts"][0]["text"] = "Met with Uma and Jo today."
    with pytest.raises(SystemExit, match="AD-001: the note is not the reviewed one"):
        fx.apply(data)


def test_names_joined_by_and_or_commas_become_one_item_each():
    assert fx._split("Al and Bea | | unknown") == "Al | | unknown; Bea | | unknown"
    assert fx._split("Al, Bea | lead | approves") == "Al | lead | approves; Bea | lead | approves"
    assert fx._split("Al, Bea, and Cy | | unknown") == "Al | | unknown; Bea | | unknown; Cy | | unknown"


def test_only_from_v16_and_every_listed_case_present():
    with pytest.raises(SystemExit, match=r"v1\.6 only"):
        fx.apply(_set(_cases(), "sellntell_golden_v1.7"))           # a second run is refused
    with pytest.raises(SystemExit, match="TR-001: not in the set"):
        fx.apply(_set([c for c in _cases() if c["eval_id"] != "TR-001"]))
