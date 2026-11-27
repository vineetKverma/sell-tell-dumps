"""AIML-2702 scoring, against hand-built agent calls. No model, no network."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# tests/ has no __init__.py, so pytest puts tests/ (not the repo root) on the
# path; add the root so the `evals` package imports without any config change.
_ROOT = str(Path(__file__).resolve().parents[1])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from evals.agent_eval.cases import EVALSET, Case, load_cases, load_priorities  # noqa: E402

# Tests that read the golden set skip when it is not present (it holds customer
# data and may live outside the repo -- see evals/README.md).
needs_data = pytest.mark.skipif(not EVALSET.exists(), reason="golden eval data not present")
from evals.agent_eval.drive import missing_topics  # noqa: E402
from evals.agent_eval.run import scorecard  # noqa: E402
from evals.agent_eval.score import (  # noqa: E402
    DISCUSSED, DUPLICATE, NOT_DISCUSSED, NOT_STAGED,
    aggregate, score_case, value_agrees, variance,
)

PRIO = {"U-01": 1, "U-02": 1, "U-04": 2, "MH-01": 3}


def make_case(**kw) -> Case:
    base = dict(
        id="MH-001", vertical="MH", note="Met Kim. Quoted $2500 on ranges.",
        planned_topics=["Ranges", "Q3 Paint, Primer"],
        event_type="Meeting",
        topics=[{"topic": "Ranges", "discussed": True, "disposition_code": 1},
                {"topic": "Q3 Paint, Primer", "discussed": False, "disposition_code": None}],
        fields={"U-01": "Kim | | unknown", "U-02": None, "U-04": "quote created: $2500",
                "MH-01": None, "U-03": "Ranges: 1"},
        contested=frozenset(),
    )
    base.update(kw)
    return Case(**base)


def perfect(case: Case, with_fields: bool = True) -> dict:
    args = {"event_type": case.event_type or "On-site visit", "executive_summary": "s",
            "topics": [{"topic": t["topic"], "discussed": t["discussed"],
                        "disposition_code": t["disposition_code"]} for t in case.topics]}
    if with_fields:
        args["must_capture"] = dict(case.fields)
    return args


# --- the real golden set -----------------------------------------------------

@needs_data
def test_golden_set_loads_all_90_cases():
    cases = load_cases()
    assert len(cases) == 90
    assert {c.vertical for c in cases} == {"MH", "HS", "HL", "IS", "TR", "IN"}
    assert all(c.note and c.planned_topics for c in cases)
    assert all(len(c.fields) == 20 for c in cases)


@needs_data
def test_priorities_cover_all_65_fields():
    prio = load_priorities()
    assert len(prio) == 65
    assert set(prio.values()) <= {1, 2, 3}
    used = {f for c in load_cases() for f in c.fields}
    assert used <= set(prio)


@needs_data
def test_a_perfect_agent_scores_100_on_the_golden_set():
    cases = load_cases()
    roll = aggregate([score_case(c, perfect(c)) for c in cases], load_priorities())["all"]
    for m in ("event_type", "topic_status", "disposition"):
        assert roll[m]["rate"] == 1.0, m
    assert roll["duplicate_rows"] == roll["off_plan_rows"] == roll["not_staged"] == 0
    f = roll["fields"]["all"]
    assert f["recall"] == 1.0 and f["fabrication"] == 0.0 and f["value_accuracy"] == 1.0


@needs_data
def test_partial_set_is_refused_as_a_baseline(tmp_path):
    import json

    from evals.agent_eval.cases import EVALSET
    data = json.loads(EVALSET.read_text(encoding="utf-8"))
    data["eval_cases"] = data["eval_cases"][:10]
    p = tmp_path / "partial.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(SystemExit):
        load_cases(p)
    assert len(load_cases(p, strict=False)) == 10


# --- one case ----------------------------------------------------------------

def test_perfect_record_passes_everything():
    s = score_case(make_case(), perfect(make_case()))
    assert s["event_type"]["ok"]
    assert all(t["status_ok"] for t in s["topics"])
    assert s["topics"][0]["code_ok"]
    assert {f["field"]: f["outcome"] for f in s["fields"]} == {
        "U-01": "TP", "U-02": "TN", "U-04": "TP", "MH-01": "TN"}


def test_derived_u03_is_not_scored_as_a_field():
    s = score_case(make_case(), perfect(make_case()))
    assert "U-03" not in {f["field"] for f in s["fields"]}


def test_no_record_staged_fails_every_item():
    s = score_case(make_case(), None)
    assert not s["staged"]
    assert not s["event_type"]["ok"]
    assert [t["actual"] for t in s["topics"]] == [NOT_STAGED, NOT_STAGED]
    assert not any(t["status_ok"] for t in s["topics"])


def test_omitted_planned_topic_counts_as_not_discussed():
    case = make_case()
    args = perfect(case)
    args["topics"] = args["topics"][:1]  # the not-discussed topic left out
    s = score_case(case, args)
    assert s["topics"][1]["actual"] == NOT_DISCUSSED and s["topics"][1]["status_ok"]


def test_topic_labels_match_ignoring_case_and_spacing():
    case = make_case()
    args = perfect(case)
    args["topics"][0]["topic"] = "  ranges "
    assert score_case(case, args)["topics"][0]["status_ok"]


def test_duplicate_rows_fail_topic_status_and_disposition():
    case = make_case()
    args = perfect(case)
    args["topics"].append({"topic": "Ranges", "discussed": True, "disposition_code": 1})
    t = score_case(case, args)["topics"][0]
    assert t["actual"] == DUPLICATE and not t["status_ok"] and not t["code_ok"]


def test_off_plan_rows_are_reported():
    case = make_case()
    args = perfect(case)
    args["topics"].append({"topic": "Range hoods", "discussed": True, "disposition_code": 1})
    s = score_case(case, args)
    assert s["off_plan"] == ["Range hoods"]
    assert all(t["status_ok"] for t in s["topics"])


def test_wrong_disposition_code():
    case = make_case()
    args = perfect(case)
    args["topics"][0]["disposition_code"] = 8
    t = score_case(case, args)["topics"][0]
    assert t["status_ok"] and not t["code_ok"]
    assert (t["expected_code"], t["actual_code"]) == (1, 8)


def test_code_given_as_string_still_matches():
    case = make_case()
    args = perfect(case)
    args["topics"][0]["disposition_code"] = "1"
    assert score_case(case, args)["topics"][0]["code_ok"]


def test_discussed_topic_marked_not_discussed_fails():
    case = make_case()
    args = perfect(case)
    args["topics"][0]["discussed"] = False
    t = score_case(case, args)["topics"][0]
    assert t["actual"] == NOT_DISCUSSED and not t["status_ok"] and not t["code_ok"]


def test_no_person_mentioned_means_on_site_visit():
    # Approved rule: a person -> Meeting, otherwise On-site visit. The key's
    # null ("no person, no call") is scored as On-site visit.
    case = make_case(event_type=None)
    assert score_case(case, {"event_type": "On-site visit"})["event_type"]["ok"]
    assert not score_case(case, {"event_type": "Meeting"})["event_type"]["ok"]


def test_contested_event_type_is_still_skipped():
    case = make_case(event_type=None, contested=frozenset({"event_type"}))
    assert score_case(case, {"event_type": "Meeting"})["event_type"] is None


def test_contested_items_are_skipped():
    case = make_case(contested=frozenset({"event_type", "Ranges", "U-01"}))
    s = score_case(case, None)
    assert s["event_type"] is None
    assert [t["topic"] for t in s["topics"]] == ["Q3 Paint, Primer"]
    assert "U-01" not in {f["field"] for f in s["fields"]}


def test_agent_without_must_capture_misses_every_stated_field():
    s = score_case(make_case(), perfect(make_case(), with_fields=False))
    assert not s["fields_captured"]
    assert {f["field"]: f["outcome"] for f in s["fields"]} == {
        "U-01": "FN", "U-02": "TN", "U-04": "FN", "MH-01": "TN"}


def test_filling_a_not_stated_field_is_fabrication():
    case = make_case()
    args = perfect(case)
    args["must_capture"]["U-02"] = "spoke with target"
    args["must_capture"]["MH-01"] = "not stated"  # an explicit "not stated" is not a value
    out = {f["field"]: f["outcome"] for f in score_case(case, args)["fields"]}
    assert out["U-02"] == "FP" and out["MH-01"] == "TN"


def test_captured_but_wrong_value():
    case = make_case()
    args = perfect(case)
    args["must_capture"]["U-04"] = "order placed: $500"
    f = next(f for f in score_case(case, args)["fields"] if f["field"] == "U-04")
    assert f["outcome"] == "TP" and f["value_ok"] is False


@pytest.mark.parametrize("expected,actual,ok", [
    ("spoke with contact", "spoke with target", True),       # a conversation, target or alternate unknown
    ("spoke with contact", "Spoke with alternate", True),
    ("spoke with target", "spoke with contact", False),     # the key says which: "contact" is not enough
    ("spoke with alternate", "spoke with contact", False),
    ("spoke with target", "spoke with alternate", False),   # ... and the other one is wrong
    ("spoke with contact", "no contact", False),
    ("spoke with target", "Spoke with the target", True),   # the same answer, worded with "the"
    ("spoke with contact", "Spoke with Rachel, the property manager", True),   # a conversation, whoever with
    ("spoke with contact", "spoke with the front desk", False),   # front desk only: no conversation with the contact
    ("spoke with contact", "Spoke with the receptionist", False),
    ("spoke with front desk", "spoke with the front desk", True),
    ("spoke with contact", "spoke with the lady at the front desk", False),   # a gatekeeper anywhere in the answer
    ("spoke with contact", "spoke with Maria at reception", False),
    ("spoke with contact", "spoke to the guy on the front desk", False),
    ("spoke with contact", "spoke with the desk manager", True),   # "desk" alone is not a gatekeeper
    ("spoke with contact", "spoke with the security director", True),          # a title, not a gatekeeper
    ("spoke with contact", "spoke with the reception manager", True),
    ("spoke with contact", "spoke with the head of security", True),
    ("spoke with contact", "spoke with the property manager in the lobby", True),   # a place, not a person
    ("no contact", "left a voicemail", True),
    ("no contact", "spoke with no one", True),                     # no contact, said either way
    ("no contact", "Spoke to nobody", True),
    ("no contact", "no-one available", True),                      # "no one" in any spelling
    ("no contact", "noone available", True),
    ("no contact", "spoke with no-one", True),
    ("no contact", "no–one there", True),
    ("spoke with contact", "spoke with no-one", False),
    ("spoke with contact", "spoke with the target at the front desk", True),   # the place is not the person
    ("spoke with contact", "Met with Rachel, the GM", True),                   # other ways to say it
    ("spoke with contact", "talked to the maintenance supervisor", True),
    ("no contact", "Contact not available", True),
    ("no contact", "met with no one", True),                       # the new verbs say "no contact" too
    ("no contact", "talked to nobody", True),
    ("spoke with contact", "spoke with the property manager at reception", True),   # met at the desk
    ("spoke with contact", "spoke with Maria at reception", False),                 # a name alone there
    ("spoke with contact", "spoke with the office administrator at reception", False),   # a desk role
    ("spoke with contact", "spoke with the coordinator at reception", False),
    ("spoke with contact", "spoke with the engineer at the front desk", False),
    ("spoke with contact", "spoke with the buyer at reception", True),          # decision-makers
    ("spoke with contact", "spoke with the CFO at reception", True),
    ("spoke with contact", "spoke with the general manager's assistant at reception", False),
    ("spoke with contact", "spoke with the assistant to the manager at reception", False),   # the same gatekeeper
    ("spoke with contact", "spoke with the assistant of the owner at the front desk", False),
    ("spoke with contact", "spoke with the secretary to the director at reception", False),
    ("spoke with contact", "spoke with the director of operations at reception", True),   # "of" after the role
    ("spoke with contact", "spoke with the general manager at reception", True),
    ("spoke with contact", "spoke with the office manager at reception", True),           # a title: intended
    ("spoke with contact", "spoke with the assistant manager at reception", True),
    ("spoke with contact", "spoke to the manager at reception", True),          # the verb's "to" is not "assistant to"
    ("spoke with contact", "talked to the director at the front desk", True),
    ("spoke with contact", "spoke to the owner at the front desk", True),
    ("spoke with contact", "spoke to buyer at reception", True),
    ("spoke with contact", "spoke to the assistant to the manager at reception", False),   # still the gatekeeper
    ("no contact", "spoke with the target", False),
    ("spoke with target", "Spoke with Rachel, the property manager", False),
    ("spoke with contact", "left a voicemail", False),
    ("spoke with contact", "spoke with no one", False),      # not a conversation
    ("spoke with contact", "Spoke to nobody", False),
    ("spoke with target", "spoke with the target's assistant", False),   # someone, but not the target
    ("spoke with contact", "spoke with the target’s assistant", True),
])
def test_contact_outcome_accepts_target_or_alternate_against_spoke_with_contact(expected, actual, ok):
    from evals.agent_eval.score import field_value_agrees
    assert field_value_agrees("U-02", expected, actual) is ok
    assert field_value_agrees("U-04", "spoke with contact", "spoke with target") is False   # U-02 only


@pytest.mark.parametrize("expected,actual,ok", [
    ("12 units", "12 units a month", True),
    ("Quote created: $2500", "quote created $2500", True),
    ("Kim", "Pat", False),
    ("a", "ab", False),  # too short to count as containment
    ("4 by 4 ft", "4x4 ft", True),  # approved: dimensions stored like 4x4
    ("36 X 48 in", "36x48 in", True),
    ("4x4", "4x6", False),
    ("12 units", "112 units", False),   # containment only on word edges
    ("2 trucks", "12 trucks", False),
    ("$100", "$100.50", False),         # a different amount, not a longer answer
    ("$1,200", "$1,200.00", True),      # zero cents is the same amount
    ("12 units", "12.0 units", True),
    ("1.05", "1", False),
    ("5.5", "5.50", True),              # trailing zeros are the same number
    ("0.5", "0.50", True),
    ("2x4", "2.0x4", True),
    ("4 by 4", "4.0 by 4.0", True),
    ("1.05", "1.5", False),
    ("120", "120.5 units", False),
    ("$1,200", "$1,200 a month", True),
    ("$100", "$100,000", False),        # a thousands separator is part of the number
    ("200", "1,200 units", False),
    ("$1,200", "$1200", True),
])
def test_value_agrees(expected, actual, ok):
    assert value_agrees(expected, actual) is ok


@pytest.mark.parametrize("field,expected,actual,ok", [
    # U-01 "name | role | authority", part by part
    ("U-01", "Alex | GM | unknown", "Alex | GM | unknown", True),
    ("U-01", "Alex | GM | unknown", "Alex, GM", True),                 # not in parts: each part anywhere
    ("U-01", "Alex | GM | unknown", "Alex | general manager | unknown", True),    # GM written out
    ("U-01", "Alex | GM | unknown", "Alex | buyer | unknown", False),             # a two-letter role is still compared
    ("U-01", "Alex | GM | unknown", "Alex | the GM | unknown", True),
    ("U-01", "Al | | approves", "Al sent it for approval", True),          # a short name is taken out as a word
    ("U-01", "Al | | unknown", "Al sent it for approval", False),
    ("U-01", "Alex | buyer | orders", "Alex | buyer | orders and approves", True),   # an added authority
    ("U-01", "Alex | buyer | approves", "Alex | buyer | orders", False),
    ("U-01", "Alex | order desk clerk | unknown", "Alex order desk clerk", True),   # a role is not an authority
    ("U-01", "Alex | order desk clerk | orders", "Alex order desk clerk", False),
    ("U-01", "Alex | order desk clerk | orders", "Alex order desk clerk, orders the filters", True),
    ("U-01", "Alex | | unknown", "Alex | maintenance | unknown", True),           # a part the key leaves empty
    ("U-01", "Alex | | orders", "Alex", False),                       # the stated authority dropped
    ("U-01", "Alex | | orders", "Alex | | orders", True),
    ("U-01", "Alex | | orders", "Alex, who orders the fridges", True),
    ("U-01", "Pat | | approves", "Pat | | orders", False),
    ("U-01", "Pat | | approves", "Pat (approved the quote)", True),
    ("U-01", "Alex | | unknown", "Alex | | orders", False),            # authority the note does not state
    ("U-01", "Alex | | unknown", "Alex | not stated | neither stated", True),   # empty, written out
    ("U-01", "Alex | | unknown", "Alex | null | null", True),
    ("U-01", "Alex | | neither", "Alex | | unknown", False),
    ("U-01", "Alex | | unknown", "Jordan | | unknown", False),
    ("U-01", "Alex | GM | unknown", "Alex | | unknown", False),          # the key's role dropped
    # U-06 "competitor | objection"
    ("U-06", "Acme | price", "Acme | price", True),
    ("U-06", "Acme | price", "Acme: price", True),                        # not in parts
    ("U-06", "Acme | price", "Acme | delivery", False),
    ("U-06", "Acme | price", "Acme", False),                              # the objection dropped
    ("U-06", "Acme", "Acme | price", True),                               # the key has one part
    ("U-06", "| buys from a set vendor", "| buys tools from a set vendor", True),     # a word added
    ("U-06", "| buys from a set vendor", "Acme | buys tools from a set vendor", True),
    ("U-06", "buys from a set vendor", "Dana buys tools from a set vendor", True),    # key without "|"
    ("U-06", "buys from a set vendor", "Dana buys tools from a set vendour", False),  # a word not there
    ("U-06", "| buys from a set vendor", "| price", False),
    ("U-06", "| buys from a set vendor", "| sells to a set vendor", False),
    ("U-06", "Acme | strict rules", "Acme | strict rules.", True),                 # a full stop
    ("U-06", "| price too high", "| price not too high", False),                  # negated
    ("U-06", "| no budget", "| budget", False),
    ("U-06", "| price", "| prices too high", True),                              # the key's word, more said
    ("U-04", "quote created: $5.50", "quote created: $5", False),                 # a decimal point kept
    # U-09 "action | owner | date", several items
    ("U-09", "call the warehouse | rep |", "call the warehouse | rep |", True),
    ("U-09", "call the warehouse | rep |", "call the warehouse | me |", True),          # the rep, however written
    ("U-09", "call the warehouse | we |", "call the warehouse | rep |", True),
    ("U-09", "call the warehouse | rep |", "call the warehouse | | ", False),           # the owner dropped
    ("U-09", "call the warehouse | rep |", "call the warehouse | Alex |", False),
    ("U-09", "check sizes | Alex |", "check sizes | rep |", False),      # the customer's step is not the rep's
    ("U-09", "check sizes | Alex | Friday", "check sizes | Alex | Monday", False),
    ("U-09", "check on the filters | Alex | Friday", "check filters | Alex | Friday", True),
    ("U-09", "check on the filters | Alex |", "check the faucets | Alex |", False),
    ("U-09", "send quote | rep |", "follow up | rep |", False),
    ("U-09", "send quote | rep |; check sizes | Alex |", "check sizes | Alex |; send quote | rep |", True),
    ("U-09", "send quote | rep |; check sizes | Alex |", "send quote | rep |", False),   # a step missing
    ("U-09", "send quote | rep |", "send quote | rep |; check sizes | Alex |", True),   # an extra step
    ("U-09", "ask the owner and let me know | Dana |", "ask the owner and let rep know | Dana |", True),  # me = rep
    ("U-09", "ask the owner and then tell me | Dana |", "ask owner and tell rep | Dana |", True),
    ("U-09", "sending the price list | rep |", "send price list | rep |", True),          # verb form
    ("U-09", "putting together a price list | rep |", "put together a price list for parts | rep |", True),
    ("U-09", "replying to me on sizes | |", "reply regarding sizes | Dana |", False),   # "to me" dropped
    ("U-09", "follow up | | Monday", "check back | rep | Monday", False),            # another verb
    ("U-09", "send quote | rep |", "do not send quote | rep |", False),            # negated
    ("U-09", "send quote | rep |", "don't send quote", False),
    ("U-09", "do not send quote | rep |", "do not send the quote | rep |", True),
    ("U-09", "send samples | rep |", "send | rep |", False),                     # one word for two
    ("U-09", "send | rep |", "send samples | rep |", True),                      # the key's word, more said
    ("U-09", "need samples | rep |", "needs samples | rep |", True),               # regular forms
    ("U-09", "schedule demo | rep |", "scheduling demo | rep |", True),
    ("U-09", "make appointment | rep |", "making appointment | rep |", True),
    ("U-09", "send boxes | rep |", "send box | rep |", True),
    ("U-09", "check order status | rep |", "check order statuses | rep |", True),
    ("U-09", "send boxes | rep |", "send bags | rep |", False),
    ("U-06", "| delivery speed", "| delivery speeds", True),                    # "eed" is not "-ed"
    ("U-09", "proceed with order | rep |", "proceeds with order | rep |", True),
    ("U-09", "use new form | rep |", "using new form | rep |", True),
    ("U-09", "use new form | rep |", "used new form | rep |", True),
    ("U-09", "reply to Kim | rep |", "replied to Kim | rep |", True),
    ("U-09", "need samples | rep |", "seed samples | rep |", False),
    ("U-09", "send price list | rep |", "send price list. | rep |", True),          # a full stop
    ("U-09", "check sizes | Dana |", "check sizes | me |", False),                  # the rep is not Dana
    # U-04 categories, several items
    ("U-04", "order placed", "order placed: PO received", True),
    ("U-04", "quote created: $2500", "quote created: 10 ranges, $2,500", True),
    ("U-04", "quote created: $2500", "quote created: $250", False),
    ("U-04", "quote created: $2500", "order placed: $2500", False),
    ("U-04", "return/credit; order placed", "return/credit: case filed; order placed: rest of order", True),
    ("U-04", "return/credit; order placed", "order placed: rest of order", False),
    ("U-04", "order placed", "quote created: ranges", False),
    # U-07 category and detail
    ("U-07", "backorder: compressor", "backorder: compressor due Monday", True),
    ("U-07", "backorder: compressor", "backorder: faucet", False),
    ("U-07", "missing item", "missing item: 2 doors", True),
    ("U-07", "backorder", "fridges on back order; due Friday", True),     # one word or two
    ("U-07", "backorder", "fridges on back-order", True),
    ("U-07", "back order: compressor", "backorder: compressor", True),
    ("U-07", "backorder", "fridges sent back; order again", False),
])
def test_field_values_compared_part_by_part(field, expected, actual, ok):
    from evals.agent_eval.score import field_value_agrees
    assert field_value_agrees(field, expected, actual) is ok


# --- rollups -----------------------------------------------------------------

def test_rollup_by_vertical_and_priority():
    a, b = make_case(), make_case(id="HL-001", vertical="HL")
    scores = [score_case(a, perfect(a)), score_case(b, perfect(b, with_fields=False))]
    roll = aggregate(scores, PRIO)
    assert list(roll) == ["all", "HL", "MH"]
    assert roll["MH"]["fields"]["all"]["recall"] == 1.0
    assert roll["HL"]["fields"]["all"]["recall"] == 0.0
    assert roll["all"]["fields"]["P1"]["stated"] == 2  # U-01 in both cases
    assert roll["all"]["fields"]["P3"]["recall"] is None  # MH-01 never stated: n/a, not 0


def test_over_claimed_counts_not_discussed_topics_marked_discussed():
    case = make_case()                                          # "Q3 Paint, Primer" was not discussed
    args = perfect(case)
    assert aggregate([score_case(case, args)], PRIO)["all"]["over_claimed"] == {"ok": 0, "n": 1, "rate": 0.0}
    args["topics"][1]["discussed"] = True                       # claimed anyway
    assert aggregate([score_case(case, args)], PRIO)["all"]["over_claimed"]["rate"] == 1.0
    args["topics"][0]["discussed"] = False                      # a missed topic is not an over-claim
    args["topics"][1]["discussed"] = False
    assert aggregate([score_case(case, args)], PRIO)["all"]["over_claimed"]["rate"] == 0.0
    # Never staging is a miss, but not an over-claim.
    assert aggregate([score_case(case, None)], PRIO)["all"]["over_claimed"]["rate"] == 0.0


def test_variance_across_repeats():
    runs = [{"all": {"event_type": {"rate": r}, "topic_status": {"rate": 1.0},
                     "disposition": {"rate": None}, "faithfulness": {"rate": None}}}
            for r in (0.8, 0.9, 1.0)]
    v = variance(runs)
    assert v["event_type"]["mean"] == pytest.approx(0.9)
    assert v["event_type"]["stdev"] == pytest.approx(0.1)
    assert v["topic_status"]["stdev"] == 0.0
    assert "disposition" not in v


def test_scorecard_says_fields_not_captured_and_lists_failures():
    case = make_case()
    args = perfect(case, with_fields=False)
    args["event_type"] = "Phone Call"
    scores = [score_case(case, args)]
    card = scorecard("t", [aggregate(scores, PRIO)], [scores],
                     {"evalset": "x.json", "cases": 1, "judge": None})
    assert "**Not captured.**" in card
    assert "event type: expected 'Meeting', got 'Phone Call'" in card


# --- connection / setup errors -----------------------------------------------

def test_errors_before_any_record_are_not_scored_but_agent_misses_are():
    from evals.agent_eval.run import _score_run, infra_error
    case = make_case()
    dropped = {"id": case.id, "error": "ConnectionClosedError: no close frame", "final": None}
    no_record = {"id": case.id, "final": None}                  # agent never staged: a real miss
    late_drop = {"id": case.id, "error": "ConnectionClosedError", "final": perfect(case)}
    assert infra_error(dropped) and not infra_error(no_record) and not infra_error(late_drop)
    assert _score_run([case], [dropped], judge=None) == []
    assert [s["staged"] for s in _score_run([case], [no_record, late_drop], judge=None)] == [False, True]


def test_scorecard_lists_cases_not_scored_because_of_errors():
    case = make_case()
    scores = [score_case(case, perfect(case))]
    card = scorecard("t", [aggregate(scores, PRIO)], [scores],
                     {"evalset": "x.json", "cases": 2, "judge": None, "infra_errors": [["MH-007"]]})
    assert "Not scored (connection or setup errors" in card and "repeat 1: MH-007" in card


def test_judge_sees_the_reps_scripted_replies_not_just_the_note():
    from evals.agent_eval.run import rep_said
    case = make_case()
    res = {"transcript": [("rep (sent)", case.note), ("agent", "Anything on paint?"),
                          ("rep (sent)", "I didn't get to that on this visit."),
                          ("rep (sent)", "Yes, that's right. Save it.")]}
    said = rep_said(case, res)
    assert said.startswith(case.note)
    assert "Later the rep said: I didn't get to that on this visit." in said
    assert "Anything on paint?" not in said


def test_old_judge_verdicts_are_not_reused():
    from evals.agent_eval.run import _score_run

    class Judge:
        calls = 0

        def check(self, note, staged):
            Judge.calls += 1
            return {"faithful": True, "unsupported": []}

    case = make_case()
    res = {"id": case.id, "final": perfect(case), "transcript": [],
           "judge": {"faithful": False, "unsupported": ["x"]}}          # v1 verdict
    s = _score_run([case], [res], Judge())[0]
    assert Judge.calls == 1 and s["faithful"] is True
    _score_run([case], [res], Judge())                                  # now cached as v2
    assert Judge.calls == 1


def test_a_failed_judge_call_is_not_cached():
    from evals.agent_eval.run import JUDGE_INPUT_VERSION, _score_run

    class Flaky:
        def check(self, note, staged):
            return {"faithful": None, "error": "ConnectTimeout"}

    case = make_case()
    res = {"id": case.id, "final": perfect(case), "transcript": []}
    s = _score_run([case], [res], Flaky())[0]
    assert s["faithful"] is None
    assert res["judge"].get("v") != JUDGE_INPUT_VERSION  # retried next time


# --- the judge ---------------------------------------------------------------

def _judge_replying(text_or_exc):
    """A Judge whose model call returns ``text_or_exc`` (or raises it) -- no network."""
    from evals.agent_eval.judge import Judge

    class Models:
        def generate_content(self, **_kw):
            if isinstance(text_or_exc, Exception):
                raise text_or_exc
            return type("Resp", (), {"text": text_or_exc})()

    j = object.__new__(Judge)  # skip __init__: it builds a real Vertex client
    j.model, j.client = "m", type("Client", (), {"models": Models()})()
    return j


def test_judge_reads_a_verdict_and_never_guesses_on_a_bad_reply():
    staged = perfect(make_case())
    ok = _judge_replying('{"faithful": false, "unsupported": ["due to the weather"]}')
    assert ok.check("note", staged) == {"faithful": False, "unsupported": ["due to the weather"]}
    for bad in ("not json", '{"unsupported": []}', TimeoutError("connect timeout")):
        v = _judge_replying(bad).check("note", staged)
        assert v["faithful"] is None and v["error"], bad   # "not judged", never a verdict


def test_judge_sees_every_summary():
    from evals.agent_eval.judge import summaries_of
    staged = {"executive_summary": "Met Kim.",
              "topics": [{"topic": "Ranges", "executive_summary": "Quoted $2500."},
                         {"topic": "Paint", "executive_summary": ""}]}
    text = summaries_of(staged)
    assert "Call summary: Met Kim." in text and 'Topic "Ranges": Quoted $2500.' in text
    assert "Paint" not in text                                          # empty summary: nothing to judge


# --- reading the agent's record off the socket -------------------------------

def test_transcript_keeps_the_last_stage_call_commit_and_tool_errors():
    pytest.importorskip("websockets")
    from evals.agent_eval.drive import Transcript

    def call(name, args=None):
        return {"content": {"parts": [{"functionCall": {"name": name, "args": args or {}}}]}}

    tx = Transcript()
    for evt in (
        {"inputTranscription": {"text": "Met Kim"}},
        call("stage_visit_notes", {"event_type": "Phone Call"}),
        {"content": {"parts": [{"functionResponse": {"name": "stage_visit_notes",
                                                     "response": {"status": "incomplete", "missing": ["x"]}}}]}},
        {"outputTranscription": {"text": "Anything on paint?"}},
        call("stage_visit_notes", {"event_type": "Meeting"}),
        call("some_other_tool", {"event_type": "On-site visit"}),
        call("commit_visit_notes"),
    ):
        tx.take(evt)
    assert tx.final == {"event_type": "Meeting"}                        # the record the rep confirmed
    assert len(tx.stage_calls) == 2 and tx.committed
    assert tx.tool_errors == [{"tool": "stage_visit_notes", "status": "incomplete", "missing": ["x"]}]
    assert tx.lines == [("rep", "Met Kim"), ("agent", "Anything on paint?")]
    assert Transcript().final is None and not Transcript().committed     # nothing staged


# --- the ADK eval's summary ---------------------------------------------------

def test_adk_summary_shows_rates_as_percent_and_counts_as_counts():
    from evals.adk_eval.run import summarise
    s = summarise({"HL-001": {"event_type_accuracy": 1.0, "inference_call_count_v1": 3.0},
                   "HL-002": {"event_type_accuracy": 0.0, "inference_call_count_v1": 5.0,
                              "disposition_accuracy": None}},
                  failed=["HL-003"], rates={"event_type_accuracy", "disposition_accuracy"})
    assert s["metrics"]["event_type_accuracy"] == {"mean": 50.0, "unit": "%", "cases": 2}
    assert s["metrics"]["inference_call_count_v1"] == {"mean": 4.0, "unit": "per case", "cases": 2}
    assert "disposition_accuracy" not in s["metrics"]                    # not evaluated: not 0
    assert s["connection_failures"] == ["HL-003"] and s["cases_scored"] == 2


# --- the rep's scripted side -------------------------------------------------

def test_missing_topics_drives_the_coverage_reply():
    case = make_case()
    assert missing_topics(case, None) == []
    staged = {"topics": [{"topic": "ranges", "discussed": True}]}
    assert missing_topics(case, staged) == ["Q3 Paint, Primer"]
    staged["topics"].append({"topic": "Q3 Paint, Primer", "discussed": False})
    assert missing_topics(case, staged) == []
    # First staging call: the app does not accept a skip the rep was never asked about.
    assert missing_topics(case, staged, allow_skips=False) == ["Q3 Paint, Primer"]


def test_missing_topics_needs_the_planned_label_itself():
    case = make_case(planned_topics=["HC Q2 Compact Appliances"])
    staged = {"topics": [{"topic": "Compact Appliances", "discussed": True}]}
    assert missing_topics(case, staged) == ["HC Q2 Compact Appliances"]   # a partial label: the rep is asked
    staged["topics"].append({"topic": "hc q2  compact appliances", "discussed": True})
    assert missing_topics(case, staged) == []                              # case and spacing do not matter
