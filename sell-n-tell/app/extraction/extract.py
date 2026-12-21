"""extract(): one text Gemini call returns the whole record in a fixed schema.

The schema (``record_model``) fixes the record's shape, so there is no repair
step: a reply that does not validate is an error, never patched. Every
must-capture field is optional -- null is the normal answer.

Evidence is given by reference (AIML-3152): the prompt shows the dictation
as numbered sentences (``sentences``), the model lists the numbers
(``evidence_lines``, ``outcome_lines``), and code copies those sentences into
the record. So evidence in the record is the rep's words by construction: the
model never types it, and cannot misquote it. A number that is not a sentence
of the note is ignored. Evidence can be no finer than a sentence: a note with
no sentence ends is one unit, and citing it cites the whole note.

After the call, code (not the model) settles each planned topic:

  - a topic the model marked discussed keeps that status only if the
    sentences it cites hold at least MIN_EVIDENCE_WORDS different words that
    are not filler, within neighbouring sentences (no sentence cited, only
    "Pools.", or "Lee. ... Pools." is not evidence).
    Otherwise it becomes ``unconfirmed`` (the live flow asks the rep about
    it), never discussed, and it keeps no evidence. Its
    summary is kept, marked unverified by the ``unconfirmed`` status: it is
    what the model heard, so the live flow builds the rep's question from it.
    This assumes the rep confirms an unconfirmed topic before the record is
    committed; unconfirmed text must never be saved as confirmed. The
    check proves the words are the rep's, not that they are about the
    campaign ("Nothing on pools." is a sentence of the note): that judgement
    stays the model's, and the eval measures it (over-claimed);
  - a planned topic the model left out is not discussed;
  - a topic label that is not one of the planned topics is reported as
    off-plan and dropped.

With ``dispositions`` (AIML-3004), each discussed topic also gets a code from
the registry, and code settles it too:

  - a code other than 99 stays only if the sentences in ``outcome_lines``
    pass the same check as a topic's evidence (sentences of the note, with
    two different non-filler words); otherwise it becomes 99 (manual review);
  - a discussed topic with no code is 99; a topic that is not discussed (or
    unconfirmed) has no code.

That check proves the outcome words are the rep's, not that they state that
outcome for that topic: a sentence that negates the outcome ("He did not
place an order."), another topic's outcome, or the topic's own evidence
sentences again all pass. Whether the code is right stays the model's call;
the eval measures it as disposition.
"""

from __future__ import annotations

import json
import re
import time
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Literal, Optional

import pydantic

from app.extraction.catalog import Field


@dataclass(frozen=True)
class EventTypes:
    """The event types a record can have and the prompt's rule for choosing
    one (a "- Event type: ..." line ending in a newline). Both come from the
    reference data (AIML-3195), never from the code."""
    names: tuple[str, ...]
    rule: str


DISCUSSED, NOT_DISCUSSED, UNCONFIRMED = "discussed", "not_discussed", "unconfirmed"
NOT_STATED = ("", "not stated", "null", "none", "n/a")
# Measured on key v1.4 with quoted evidence: two words lose one right call in
# three runs; three words, or refusing evidence made only of the label's
# words, lose 11 (reps name a campaign by its own words).
MIN_EVIDENCE_WORDS = 2
# Words that do not count towards MIN_EVIDENCE_WORDS ("the pools" is one word).
# "no pools" and "about it" are one word too; a negation is the model's call (over-claimed).
_FILLER = frozenset("a an the on of to for with and or in at by is was no not about it this that".split())
# About five times the longest dictation in the eval sets (1,804 characters);
# a longer note is refused before the call.
MAX_NOTE_CHARS = 10_000
# Fields that are a count and nothing else: a value without a digit ("turns")
# is dropped. Other "how many" fields mix in text by definition (e.g. HL-03
# "bed count, facility type and census"), so they are not checked this way.
COUNT_FIELDS = ("U-10",)
# A number as digits or spelled out ("twelve units", "a dozen keys").
_HAS_NUMBER = re.compile(
    r"\d|\b(?:(?<!\bno[ \-‐-―])one(?![ -](?:off|time)\b)|couple|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|"
    r"sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|"
    r"zero|hundreds?|thousands?|dozens?)\b", re.IGNORECASE)


class TopicResult(pydantic.BaseModel):
    topic: str = pydantic.Field(description="The planned topic's label, copied exactly.")
    status: Literal["discussed", "not_discussed"]
    evidence_lines: list[int] = pydantic.Field(
        default_factory=list,
        description="For a discussed topic: the numbers of the dictation sentences where the rep talks "
                    "about this campaign's offer or products. Empty when not discussed.")
    summary: str = pydantic.Field(
        default="", description="One sentence on this topic, using only what the rep said. "
                                "Empty when not discussed.")


def _key(field_id: str) -> str:
    return field_id.replace("-", "_")


def record_model(fields: list[Field], planned: list[str] | None = None,
                 codes: list[int] | None = None, *, event_types: EventTypes) -> type[pydantic.BaseModel]:
    """The record's schema for one visit: event type (one of ``event_types``,
    from the reference data, AIML-3195), summary, topics and the
    vertical's must-capture fields, each optional. With ``planned``, a topic's
    label can only be one of those exact titles (an enum in the schema), so
    the model cannot return a label the code would fail to match. With
    ``codes``, each topic also carries a disposition code from that list (as
    text: the schema's enums are strings) and the sentences that state it."""
    captured = pydantic.create_model(
        "MustCapture",
        **{_key(f.id): (Optional[str], pydantic.Field(
            default=None, description=f"{f.id} {f.name}: {f.captures} Null when the rep did not say it."))
           for f in fields})
    topic = TopicResult
    labels = tuple(dict.fromkeys(planned or ()))
    extra: dict[str, Any] = {}
    if labels:
        extra["topic"] = (Literal[labels], pydantic.Field(description="The planned topic's label."))
    if codes:
        # The sentences come before the code, so the model points at the
        # rep's words first and chooses the code from them.
        extra["outcome_lines"] = (list[int], pydantic.Field(
            default_factory=list, description="For a code other than 99: the numbers of the dictation "
                                              "sentences that state the outcome. Empty otherwise."))
        extra["disposition_code"] = (Optional[Literal[tuple(str(c) for c in codes)]], pydantic.Field(
            default=None, description="For a discussed topic: the outcome code that matches what the rep "
                                      "said about this campaign; 99 when no code fits or no outcome was "
                                      "stated. Null when not discussed."))
    if extra:
        topic = pydantic.create_model("PlannedTopic", __base__=TopicResult, **extra)
    return pydantic.create_model(
        "VisitRecord",
        event_type=(Literal[tuple(event_types.names)], ...),
        executive_summary=(str, pydantic.Field(
            description="Two sentences on the whole visit, using only what the rep said.")),
        topics=(list[topic], ...),
        must_capture=(captured, ...),
    )


RULES_INTRO = """You turn a field sales rep's dictated visit note into one CRM record.

Rules:
"""
# The event-type rule comes from the reference data (EventTypes.rule) and goes
# between the intro and these.
RULES = """- Topics: give one entry for every planned topic, with its label copied exactly. A topic
  is "discussed" ONLY if the rep talked with someone at the customer about that campaign's
  offer, its products or its brand: the rep presenting it, or the customer's reaction to it
  (including a refusal, or preferring another brand or vendor). Material, a flyer or a
  voicemail left about it with no one spoken to does not count, and neither does a related
  but different product (use the description to tell). Other models of the campaign's own
  kind of product, talked about because the usual ones are unavailable, count as
  discussing it; a different product range still does not. The dictation's sentences are
  numbered [1], [2], ... For a discussed topic, "evidence_lines" must list the numbers of
  the sentences where the rep talks about it. If no sentence does, the topic is
  "not_discussed". Never put the numbers in a summary or a field.
- Must-capture fields: fill a field only when the rep states it. Never infer, guess or
  pad; null is the normal answer. Store dimensions like 4x4, keeping the rep's unit if
  given. In Trades, trucks count the way units or properties do in other verticals.
- Contact (U-01): "name | role | authority" for each customer person the rep talked
  with, in person, by phone or by email, one item each, "; " between them ("Alex | |
  unknown; | store manager | orders"). The front desk or another gatekeeper is not a
  contact, nor is a person the rep names but did not reach (out, at lunch, no longer
  there) -- but when that leaves nobody, the contact is the person the rep came for ("Dana
  was out today"). Someone the rep gives neither a name nor a role for is not written
  here, but still counts as met for the event type and the contact outcome (U-02). Leave
  name or role empty when the rep does not say it ("Alex | | unknown", "| store manager |
  unknown"). Authority is "orders" or "approves" only when the rep says that person orders
  or approves ("the filters she orders", "sent to Pat for approval"), "neither" when the
  rep says they do neither, otherwise "unknown": a job title is not buying authority.
- Commercial outcome (U-04) and service issue (U-07) are categories. Start the value with
  the category, in these words -- U-04: order placed, quote created, quote pending approval
  or return/credit; U-07: backorder, mispick, damage, missing item, ETA request or warranty
  -- then the detail after a colon ("order placed: PO received", "mispick: wrong keypad
  sent"). U-04 is one of its categories, and null when the rep says nothing was ordered
  or quoted; a quote the customer only asks for is not "quote created", a quote the rep
  gave or is sending is, unless the customer refused it. An order placed before the visit,
  or one the customer will place later, is not "order placed": U-04 is null for it. For
  U-07, if no category fits what the rep said, describe it without one. When the rep
  states several outcomes, record each, "; " between them
  ("order placed: PO received; return/credit: damaged door").
- Objection and competitor (U-06): "competitor | objection", leaving either side empty
  when the rep does not say it ("Acme Supply | price", "| no budget until spring").
- Next step (U-09): when the rep says what will happen next, record it as
  "action | owner | date", leaving owner or date empty when the rep does not say them
  ("send samples | rep |", "call back | | Monday"). The owner is "rep" when the rep
  will do it, whether said ("I will", "we will") or left out ("Will call the warehouse"
  -> "call the warehouse | rep |"). Record the action even with no owner or date, but a
  bare "follow up" with no action or date ("Follow up later.") is not a next step. When the
  rep states several next steps -- the rep's and the customer's -- record each, "; "
  between them. Never invent an owner, a date or an action.
- Summaries say only what the rep said. Do not add reasons, outcomes, names or numbers
  the rep did not give.
"""


def _unmark(text: str) -> str:
    """No text in the prompt can hold the dictation block's markers: "<<<" or
    ">>>" is spaced out, so a note, title or description cannot close the
    block or open a fake one. (The label the model returns is still fixed to
    the planned title by the schema.)"""
    return re.sub(r"([<>])(?=\1\1)", r"\1 ", text)


CODES_RULE = """- Outcome codes: for each discussed topic, choose the code below that matches the
  outcome the rep stated for that campaign, and list the numbers of the sentences that
  state that outcome in outcome_lines. If no code fits, or the rep stated no outcome,
  the code is 99: never pick a code because it sounds close. A topic that was not
  discussed has no code. A quote is code 1 only when it is for that topic's products:
  one the rep has given, one the customer asked for, or one the rep will send. A quote for
  other products, or the rep asking the customer to order, is not code 1. Another brand or
  vendor that the customer, or its owners, prefer or have chosen is code 5, not 7; code 7
  is only for a product that fails a stated brand or property guideline; a customer under
  contract with another supplier is code 4, not 5. An order placed during the visit is
  code 2; one placed before it is code 10. Codes 1 and 2 need the customer's positive
  response: when the customer refuses or objects, the reason's code wins over a quote or
  anything the rep did (too expensive is code 8), and a refusal with no reason that fits a
  code is code 3. A program or rebate sign-up is code 3. When the rep states several
  positive outcomes, code 2 wins over code 1."""


def build_prompt(note: str, planned: list[str], vertical: str,
                 descriptions: dict[str, str] | None = None,
                 dispositions: dict[int, str] | None = None, *, event_rule: str) -> str:
    descriptions = descriptions or {}
    topic_lines = "\n".join(
        f"{i}. label: {_unmark(t)}\n   about: "
        f"{_unmark(descriptions.get(t) or '(no description; judge by the label)')}"
        for i, t in enumerate(planned, 1)
    ) or "(none)"
    # The same units postprocess copies the evidence from, each under its number, run
    # together as one text: one sentence per line made a lone "we spoke on the phone"
    # outweigh the meeting around it (event type 237 of 258 right against 245).
    note = " ".join(f"[{i}] {_unmark(s)}" for i, s in enumerate(sentences(note), 1))
    codes = ""
    if dispositions:
        code_lines = "\n".join(f"  {c}: {_unmark(label)}" for c, label in dispositions.items())
        codes = f"{CODES_RULE}\n\nOutcome codes:\n{code_lines}\n"
    return (f"{RULES_INTRO}{_unmark(event_rule)}{RULES}{codes}\nAccount vertical: {vertical}\n\n"
            f"Planned topics (the topic field is the label "
            f"only, never the description):\n{topic_lines}\n\nDictation:\n<<<\n{note}\n>>>")


# A sentence number the model wrote into its own text ("Quote asked [2].", "shared[1].",
# "[2, 3]", "[2-3]"). The prompt forbids it; postprocess removes it, so it never reaches
# the record.
_ANY_REF = re.compile(r"\s*\[\d+(?:\s*[,;\-–]\s*\d+)*\]")
# In a field, only when not glued to a word: "Model X[2]" is a name.
_LINE_REF = re.compile(r"\s*(?<!\w)\[(\d+(?:\s*[,;\-–]\s*\d+)*)\]")


def _no_refs(text: Any) -> Any:
    """Model prose (a summary, ``executive_summary``) without any bracketed
    number, glued or not, a sentence of the note or not: the rep dictates no
    brackets, so one in the model's own words is a citation (a wrong one
    when it is out of range)."""
    return _ANY_REF.sub("", text).strip() if isinstance(text, str) else text


def _no_line_refs(text: Any, count: int) -> Any:
    """A must-capture value (the rep's words) without the sentence numbers in
    it: a bracket whose numbers are all sentences of the note (1 to ``count``),
    not glued to a word. Any other bracketed number stays ("PO [1234567]",
    "Model X[2]"). Known limit: a value whose numbers are all within the
    sentence count goes too ("Qty [10-12] units" in a note of 12 or more
    sentences is left as "Qty units")."""
    def drop(m: re.Match) -> str:
        return "" if all(1 <= int(n) <= count for n in re.findall(r"\d+", m.group(1))) else m.group(0)
    return _LINE_REF.sub(drop, text).strip() if isinstance(text, str) else text


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "").casefold()
    text = text.translate(str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"',
                                         "–": "-", "—": "-"}))
    return re.sub(r"\s+", " ", text).strip(" .,;:!?\"'")


def is_not_stated(value: str | None) -> bool:
    """A must-capture value that says nothing ("", "None.", "n/a", "Not stated"):
    extract() stores it as null, and the scorer reads it the same way."""
    return value is None or _norm(value) in NOT_STATED


# A full stop after one of these does not end a sentence ("Met Mr. Lee", "e.g. Carrier",
# "2,000 sq. ft."). Not "etc.", "a.m." or "p.m.": those end a sentence as often as not.
_NOT_AN_END = "".join(rf"(?<!\b{re.escape(a)})" for a in (
    "mr.", "mrs.", "ms.", "dr.", "e.g.", "i.e.", "vs.", "approx.", "sq."))
# "ft." only before a lowercase word ("sq. ft. and needs heaters"): "Pool is 40 ft.
# Wants heaters." is two sentences. (?-i:) keeps [a-z] lowercase under IGNORECASE.
_FT_BEFORE_LOWERCASE = r"(?!(?<=\bft\.)\s+(?-i:[a-z]))"
# "no." only before a number ("PO no. 4567"): a bare "No." answer is a sentence.
_NO_BEFORE_A_NUMBER = r"(?!(?<=\bno\.)\s+\d)"
_SENTENCE_END = re.compile(rf"(?<=[.!?]){_NOT_AN_END}{_FT_BEFORE_LOWERCASE}{_NO_BEFORE_A_NUMBER}\s+",
                           re.IGNORECASE)


def sentences(note: str) -> list[str]:
    """The dictation as the units the model cites by number: each line, split
    where a sentence ends. The prompt numbers these from 1 and ``postprocess``
    copies evidence from the same list, so a number means the same sentence
    on both sides."""
    return [s.strip() for line in (note or "").splitlines()
            for s in _SENTENCE_END.split(line) if s.strip()]


def cited(lines: Any, units: list[str]) -> tuple[list[int], str]:
    """The sentences behind the numbers the model gave: the numbers that are
    sentences of the note (in order, each once; anything else is ignored) and
    their text. Neighbouring sentences are joined by a space, others by
    " ... "."""
    ids = sorted({i for i in lines or [] if type(i) is int and 1 <= i <= len(units)})
    text = ""
    for n, i in enumerate(ids):
        text += ("" if n == 0 else " " if i == ids[n - 1] + 1 else " ... ") + units[i - 1]
    return ids, text


def enough_words(text: str) -> bool:
    """Evidence needs at least MIN_EVIDENCE_WORDS different words that are not
    filler. Known limit, kept: an apostrophe splits a word ("pool's" is two)."""
    return len(set(re.findall(r"\w+", _norm(text or ""))) - _FILLER) >= MIN_EVIDENCE_WORDS


def grounded(ids: list[int], units: list[str]) -> bool:
    """The cited sentences (``cited``'s numbers) pass ``enough_words`` within
    one run of neighbouring sentences: "Pools. Interested." passes, one word
    from each of two sentences far apart ("Lee. ... Pools.") does not."""
    runs: list[list[int]] = []
    for i in ids:
        if runs and i == runs[-1][-1] + 1:
            runs[-1].append(i)
        else:
            runs.append([i])
    return any(enough_words(" ".join(units[i - 1] for i in run)) for run in runs)


@dataclass
class ExtractResult:
    record: dict[str, Any] | None = None       # the settled record (see postprocess)
    raw: dict[str, Any] | None = None          # what the model returned, validated
    unconfirmed: list[str] = field(default_factory=list)
    off_plan: list[str] = field(default_factory=list)
    error: str | None = None
    # "call": the request failed (network, quota, a bad setting) -- says nothing
    # about the model. "reply": the model answered but not in the schema --
    # model behaviour, scored as a record that was never produced.
    # "internal": our own code failed after a valid reply (reading usage,
    # settling the record) -- a bug, never scored as the model's miss.
    # "input": the dictation was refused before any call (over MAX_NOTE_CHARS)
    # -- retrying cannot help.
    error_kind: str | None = None
    usage: dict[str, Any] = field(default_factory=dict)   # tokens and seconds of the call
    # topics whose code fell back to 99 because the sentences cited for it failed the check
    codes_downgraded: list[str] = field(default_factory=list)
    # what the model gave for each check that failed, by topic: the sentence
    # numbers of its evidence (unconfirmed) or its code and the numbers for it
    # (set to 99). Never in the record; kept so an eval run can show why a
    # check failed. Numbers and codes only, none of the rep's words.
    rejected: dict[str, dict[str, Any]] = field(default_factory=dict)
    # by topic, the numbers the model cited that are not sentences of the note
    # (ignored when the evidence is copied); an eval run counts them
    ignored_lines: dict[str, list[int]] = field(default_factory=dict)
    # the reference data's version ids the record was made with (AIML-3195),
    # e.g. {"campaigns": "v2", "catalog": "v1", ...}; kept with every record
    reference_versions: dict[str, str] = field(default_factory=dict)


NONE_FITS = 99


def _code_of(topic: dict[str, Any] | None) -> int | None:
    """The code the model gave a topic, as a number; None when it gave none."""
    given = (topic or {}).get("disposition_code")
    return None if given in (None, "") else int(given)


def postprocess(raw: dict[str, Any], note: str, planned: list[str],
                codes: list[int] | None = None) -> ExtractResult:
    """Settle the validated model output into the record (code, not model).
    Evidence is copied from the note's sentences by the numbers the model
    gave (``cited``), never taken as text from the model.
    With ``codes``: a discussed topic keeps a code other than 99 only if it
    is one of ``codes`` and the sentences cited for it pass ``grounded``,
    otherwise 99; a missing code is 99; a topic that is not discussed has
    none. ``codes`` must include 99, the code every fallback writes."""
    if codes and NONE_FITS not in codes:
        raise ValueError(f"the disposition codes must include {NONE_FITS}, the fallback")
    by_label = {}
    off_plan = []
    planned = list(dict.fromkeys(planned))         # a title planned twice is one topic
    planned_keys = {_norm(p): p for p in planned}
    for t in raw.get("topics") or []:
        # The exact title first: two titles that differ only in case or edge
        # punctuation share a normalised key.
        label = (t["topic"] if t["topic"] in planned else None) or planned_keys.get(_norm(t["topic"])) or next(
            (p for k, p in planned_keys.items() if _norm(t["topic"]).startswith(k + ":")), None)
        if label is None:
            off_plan.append(t["topic"])
        else:
            by_label.setdefault(label, t)          # first entry wins; duplicates ignored
    topics, unconfirmed, downgraded, rejected, ignored = [], [], [], {}, {}
    units = sentences(note)
    def given(t, name):      # the numbers as the model gave them; anything that is not a list is no numbers
        value = (t or {}).get(name)
        return list(value) if isinstance(value, (list, tuple)) else []
    for label in planned:
        t = by_label.get(label)
        status = t["status"] if t else NOT_DISCUSSED
        lines, evidence = cited(given(t, "evidence_lines"), units)
        stray = [i for i in given(t, "evidence_lines") + given(t, "outcome_lines")
                 if not (type(i) is int and 1 <= i <= len(units))]
        if stray:
            ignored[label] = stray
        if status == DISCUSSED and not grounded(lines, units):
            status = UNCONFIRMED
            unconfirmed.append(label)
            rejected[label] = {"evidence_lines": given(t, "evidence_lines")}
            if codes:
                rejected[label].update(disposition_code=_code_of(t), outcome_lines=given(t, "outcome_lines"))
        topic = {"topic": label, "status": status,
                 "evidence": evidence if status == DISCUSSED else "",
                 "evidence_lines": lines if status == DISCUSSED else [],
                 # kept for an unconfirmed topic (the rep's question is built from it);
                 # the status marks it unverified
                 "summary": _no_refs((t or {}).get("summary", "")) if status != NOT_DISCUSSED else ""}
        if codes:
            code, outcome_lines, outcome = None, [], ""
            if status == DISCUSSED:
                code = _code_of(t)
                code = NONE_FITS if code is None else code
                outcome_lines, outcome = cited(given(t, "outcome_lines"), units)
                # A code outside the list (the schema refuses it; a direct caller might not),
                # or one whose sentences fail the topic evidence's rule, is not kept.
                if code != NONE_FITS and (code not in codes or not grounded(outcome_lines, units)):
                    rejected[label] = {"disposition_code": code, "outcome_lines": given(t, "outcome_lines")}
                    code = NONE_FITS
                    downgraded.append(label)
                if code == NONE_FITS:
                    outcome_lines, outcome = [], ""
            topic.update(disposition_code=code, outcome_evidence=outcome, outcome_lines=outcome_lines)
        topics.append(topic)
    fields = {k.replace("_", "-"): _no_line_refs(v, len(units)) for k, v in (raw.get("must_capture") or {}).items()}
    fields = {k: (None if is_not_stated(v) else v) for k, v in fields.items()}
    for fid in COUNT_FIELDS:        # a count with no number in it is not a count
        if fields.get(fid) and not _HAS_NUMBER.search(re.sub(r"\s+", " ", fields[fid])):
            fields[fid] = None
    record = {"event_type": raw["event_type"], "executive_summary": _no_refs(raw.get("executive_summary", "")),
              "topics": topics, "must_capture": fields}
    return ExtractResult(record=record, raw=raw, unconfirmed=unconfirmed, off_plan=off_plan,
                         codes_downgraded=downgraded, rejected=rejected, ignored_lines=ignored)


def thinking_config(thinking: str | int | None):
    """``None``: the model's default. A level name (minimal / low / medium /
    high; the 3.x models) or a token budget (0 = off; the 2.5 models)."""
    from google.genai import types

    if thinking is None:
        return None
    if isinstance(thinking, int) or str(thinking).lstrip("-").isdigit():
        return types.ThinkingConfig(thinking_budget=int(thinking))
    return types.ThinkingConfig(thinking_level=str(thinking).upper())


def extract(note: str, planned: list[str], vertical: str, fields: list[Field], *,
            client, model: str, event_types: EventTypes, descriptions: dict[str, str] | None = None,
            versions: dict[str, str], thinking: str | int | None = None,
            dispositions: dict[int, str] | None = None) -> ExtractResult:
    """One Gemini call. ``client`` is a google.genai Client (any object with
    ``models.generate_content``). Never raises: a failed call or a reply that
    does not fit the schema is returned as ``error``. With ``dispositions``
    ({code: label}), each discussed topic also gets a disposition code.
    ``event_types``, the field list, descriptions and codes come from the
    reference data (AIML-3195); ``versions`` are its version ids, required, and
    copied onto the result whatever happens."""
    result = _extract(note, planned, vertical, fields, client=client, model=model, event_types=event_types,
                      descriptions=descriptions, thinking=thinking, dispositions=dispositions)
    result.reference_versions = dict(versions)
    return result


def _extract(note, planned, vertical, fields, *, client, model, event_types, descriptions, thinking,
             dispositions) -> ExtractResult:
    from google.genai import types

    planned = list(dict.fromkeys(planned or ()))   # a title planned twice is one topic
    if len(note or "") > MAX_NOTE_CHARS:            # refused before any call
        return ExtractResult(error=f"dictation is {len(note)} characters; the limit is {MAX_NOTE_CHARS}",
                             error_kind="input", usage={"seconds": 0.0})
    started = time.monotonic()
    try:        # the setup is inside too: a bad setting is an error result, not a crash
        codes = sorted(dispositions) if dispositions else None
        if codes and NONE_FITS not in codes:        # refused before any call: no code to fall back to
            raise ValueError(f"dispositions must include code {NONE_FITS}, the fallback")
        if not event_types.names:                   # refused before any call: the schema needs at least one
            raise ValueError("event_types is empty")
        schema = record_model(fields, planned, codes, event_types=event_types)
        config = types.GenerateContentConfig(temperature=0, response_mime_type="application/json",
                                             response_schema=schema, thinking_config=thinking_config(thinking))
        resp = client.models.generate_content(
            model=model, contents=build_prompt(note, planned, vertical, descriptions, dispositions,
                                                   event_rule=event_types.rule),
            config=config)
    except Exception as exc:  # setup, network, quota, auth
        return ExtractResult(error=f"{type(exc).__name__}: {exc}"[:500], error_kind="call",
                             usage={"seconds": round(time.monotonic() - started, 2)})
    seconds = time.monotonic() - started
    try:
        usage = usage_of(resp, seconds)
    except Exception as exc:  # our code, not the model: an SDK change in the usage fields
        return ExtractResult(error=f"reading token usage failed: {type(exc).__name__}: {exc}"[:500],
                             error_kind="internal", usage={"seconds": round(seconds, 2)})
    try:
        raw = schema.model_validate(json.loads(resp.text)).model_dump()
    except (pydantic.ValidationError, ValueError, TypeError) as exc:  # the model answered, but not with a record
        return ExtractResult(error=f"reply does not fit the schema: {exc}"[:500], error_kind="reply",
                             usage=usage)
    try:
        result = postprocess(raw, note, planned, codes)
    except Exception as exc:  # our code, not the model
        return ExtractResult(error=f"settling the record failed: {type(exc).__name__}: {exc}"[:500],
                             error_kind="internal", usage=usage)
    result.usage = usage
    return result


def usage_of(resp, seconds: float) -> dict[str, Any]:
    """Tokens as the API reports them (``usage_metadata``), and the call's time.
    Thinking tokens are billed as output."""
    meta = getattr(resp, "usage_metadata", None)
    get = lambda name: int(getattr(meta, name, None) or 0)  # noqa: E731
    return {"input_tokens": get("prompt_token_count"), "output_tokens": get("candidates_token_count"),
            "thinking_tokens": get("thoughts_token_count"), "seconds": round(seconds, 2)}
