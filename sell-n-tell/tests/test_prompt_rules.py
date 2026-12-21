"""AIML-2928: the prompt rules behind the AIML-2702 baseline misses.

Reads the prompt sources directly. ``agent.py`` builds the live client at
import time, so the planned-topics block lives in ``prompt_blocks.py``, which
is loaded on its own from its file.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import yaml

_PKG = Path(__file__).resolve().parents[1] / "app" / "voice_notes_agent"
_RULES = yaml.safe_load(
    (_PKG / "resources" / "behavioral_rules.yaml").read_text(encoding="utf-8")
)["behavioral_rules"]
_DISPOSITIONS = yaml.safe_load(
    (_PKG / "resources" / "dispositions.yaml").read_text(encoding="utf-8")
)


_spec = importlib.util.spec_from_file_location("_prompt_blocks", _PKG / "prompt_blocks.py")
_prompt_blocks = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_prompt_blocks)


def _planned_topics_block(topics: list[str]) -> str:
    return _prompt_blocks.format_planned_topics_block(topics)


def test_agent_uses_the_tested_block():
    agent_src = (_PKG / "agent.py").read_text(encoding="utf-8")
    assert "from .prompt_blocks import format_planned_topics_block" in agent_src
    assert "def _format_planned_topics_block" not in agent_src             # one copy only


def test_prompt_no_longer_asks_for_every_planned_topic():
    block = _planned_topics_block(["MF Pools 26", "MF HVAC Q1 26"])
    for text in (_RULES, block):
        assert "EACH planned" not in text
        assert "disposition for EACH" not in text


def test_discussed_only_when_offer_or_products_mentioned():
    block = _planned_topics_block(["MF Pools 26"])
    assert "offer or its products" in _RULES
    assert "offer or products" in block
    assert "leave the others out" in block


def test_event_type_rule_is_stated():
    assert "Phone Call: ONLY when the rep says the conversation was by phone" in _RULES
    assert "Meeting: the rep mentions a person" in _RULES
    assert "On-site visit: everything else" in _RULES


def test_prompt_does_not_limit_codes_to_1_to_10():
    # Code 99 is the answer when nothing fits; "1-10" told the agent otherwise.
    tools_src = (_PKG / "tools.py").read_text(encoding="utf-8")
    for text in (_RULES, tools_src):
        assert "1-10" not in text
    assert "including 99" in _RULES
    assert "including 99" in tools_src


def test_no_topics_is_a_valid_first_stage():
    # When the rep discussed none of the planned campaigns, the agent sends no
    # topics; that must be accepted so the coverage reminder can ask the rep,
    # instead of pushing the agent to invent a discussed topic.
    import asyncio
    import importlib
    import sys
    import types

    if "_vna" not in sys.modules:
        pkg = types.ModuleType("_vna")
        pkg.__path__ = [str(_PKG)]
        sys.modules["_vna"] = pkg
    tools = importlib.import_module("_vna.tools")
    ctx = types.SimpleNamespace(
        state={"planned_topics": ["MF Pools 26"]},
        session=types.SimpleNamespace(id="s-empty-topics"),
    )
    res = asyncio.run(
        tools.submit_visit_notes(
            event_type="Meeting",
            executive_summary="Met Quinn.",
            raw_transcript_backup="Met Quinn.",
            topics=[],
            tool_context=ctx,
        )
    )
    assert res["status"] == "staged"
    assert res["missing_topics"] == ["MF Pools 26"]


def test_an_empty_record_is_refused_when_nothing_was_planned():
    # With planned topics an empty list is fine: the coverage check asks about
    # each and blocks the save. With none planned, nothing would be missing and
    # a record with no topics at all would save.
    import asyncio
    import importlib
    import sys
    import types

    if "_vna" not in sys.modules:
        pkg = types.ModuleType("_vna")
        pkg.__path__ = [str(_PKG)]
        sys.modules["_vna"] = pkg
    tools = importlib.import_module("_vna.tools")

    def stage(planned):
        ctx = types.SimpleNamespace(state={"planned_topics": planned},
                                    session=types.SimpleNamespace(id="s-" + str(len(planned))))
        return asyncio.run(tools.submit_visit_notes(
            event_type="Meeting", executive_summary="Met Quinn.", raw_transcript_backup="Met Quinn.",
            topics=[], tool_context=ctx))

    nothing_planned = stage([])
    assert nothing_planned["status"] == "incomplete"
    assert "no discussion topics were provided" in nothing_planned["problems"]
    # A blank label is not a plan: the coverage check skips it, so it must not
    # switch the guard off either.
    for blanks in ([""], ["  ", ""], [None]):
        assert stage(blanks)["status"] == "incomplete", blanks

    with_plan = stage(["MF Pools 26"])
    assert with_plan.get("status") != "incomplete"                 # accepted ...
    assert "MF Pools 26" in with_plan["confirmation_text"]         # ... and the reminder asks about it


def test_code_1_cues_do_not_contradict_99_guidance():
    code_1 = next(r for r in _DISPOSITIONS["dispositions"] if r["code"] == 1)
    cues = {k.lower() for k in code_1["mapping_keywords"]}
    assert "interested" not in cues
    assert "send a quote" not in cues
    # "The customer was quoted $4/ft by their current vendor": the bare word is not the rep's quote.
    assert "quoted" not in cues
    # The worked example in the prompt maps interest alone (no quote, no order) to 99. A
    # quote request is code 1 by the business's quote answers, so it is not the example.
    text = " ".join(_RULES.split())
    assert "the customer is interested and will think it over, with no quote and no order" in text
    assert "interested and asked for a" not in text
    assert "the answer is 99" in text


def test_the_quote_rule_is_limited_to_that_topics_products():
    # With the cue alone the agent gave code 1 to quotes for other products in some runs
    # and not others. A quote for the topic's products
    # is code 1, given, asked for or to be sent (the business's quote answers).
    text = " ".join(_RULES.split())
    assert "a quote for THAT topic's products is code 1" in text
    assert '("gave them a quote for the appliances")' in text
    assert '("she asked me for a quote on the microwaves")' in text
    assert "(\"I'll email her a quote for the microwaves\")" in text
    assert "A quote for other products than the topic's, or the rep asking the customer to order, is not code 1" in text
    assert "will send later" not in text and "ALREADY GIVEN" not in text


def test_the_planned_topics_key_is_named_once():
    tools_src = (_PKG / "tools.py").read_text(encoding="utf-8")
    assert '"planned_topics"' not in tools_src
    assert "notes_workflow.STATE_PLANNED_TOPICS" in tools_src
