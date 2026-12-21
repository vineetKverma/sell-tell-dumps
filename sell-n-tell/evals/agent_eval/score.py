"""Score one agent run against the golden answer key. Pure Python, no model.

The agent's whole CRM record is the arguments of its last
``submit_visit_notes`` call, so every metric compares those arguments with the
expected ones in the key:

  event type    one of Meeting / On-site visit / Phone Call
  topic status  each planned topic discussed or not, with no duplicate rows
  disposition   the code chosen for each topic the rep did discuss
  fields        each must-capture field stated or "not stated", and its value
  faithfulness  the agent's summary is grounded in the note (filled in by the
                judge, see judge.py; None when the judge call failed)

Scoring rules fixed by the answer key:
  - an item listed in the case's ``contested`` is skipped
  - event type is skipped when the key says the note gives no clue (None)
  - a field with no stated example reports recall as n/a, never 0
"""

from __future__ import annotations

import re
import statistics
from collections import defaultdict

from app.extraction.extract import NOT_STATED
from app.extraction.extract import _norm as _app_norm
from evals.agent_eval.cases import DERIVED_FIELDS, Case

DISCUSSED, NOT_DISCUSSED, DUPLICATE = "discussed", "not discussed", "duplicate rows"
NOT_STAGED = "not staged"


NO_PERSON_EVENT = "On-site visit"

# "4 by 4", "4 x 4", "4X4" -> "4x4" (approved rule: store dimensions like 4x4,
# keeping whatever unit the rep gave).
_DIMENSION = re.compile(r"(\d+(?:\.\d+)?)\s*(?:by|x|×)\s*(?=\d)", re.IGNORECASE)


def norm(text: str | None) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip().casefold()


def _stated(value) -> bool:
    """Blank as extract() makes it null -- its own NOT_STATED, read through
    its own cleaning -- so what the app keeps ("-") is scored as the value it
    is and what it drops ("None.") is nothing. An empty list or dict says
    nothing; any other non-text value is a value."""
    if value is None:
        return False
    if isinstance(value, str):
        return _app_norm(value) not in NOT_STATED
    if isinstance(value, (list, tuple, dict, set)):
        return bool(value)
    return True


# "spoke with", "talked to", "met with" or "met": a conversation.
_TALKED = r"(?:spoke (?:with|to)|talked (?:with|to)|met(?: with)?)"
_SPOKE_WITH = re.compile(rf"^{_TALKED} (?:the |an? )?(\w+)(['’]s\b)?")
_NOBODY = ("no", "nobody", "noone", "none")
# "No contact" said either way: the key's wording, or "spoke with no one"
# ("no one", "no-one", "noone", any dash). "No answer" and "left a voicemail"
# are the same outcome on purpose: the key's "no contact" means no conversation.
_NO_ONE = r"no[ \-‐-―]?one"
_NO_CONTACT = re.compile(rf"^(?:no contact|nobody|{_NO_ONE}|no answer|left (?:a )?voicemail|"
                         rf"contact (?:was )?(?:not available|unavailable)|"
                         rf"{_TALKED} (?:{_NO_ONE}|nobody|none))\b")
# Front desk or gatekeeper only is not a conversation with the contact (the
# event-type rule: an On-site visit), so it never counts as "spoke with contact".
# Anywhere in the answer ("Maria at reception"), but not as part of a title (a
# security director, reception manager or head of security can be the
# contact); "desk" or a place ("in the lobby") alone is not one.
_GATEKEEPER = re.compile(r"(?<!head of )(?<!chief of )(?<!director of )"
                         r"\b(?:front desk|front-desk|frontdesk|reception|receptionist|gatekeeper|"
                         r"security|concierge|doorman)\b"
                         r"(?!\s+(?:manager|director|supervisor|head|lead|chief|officer)\b)")
# "at reception", "at the front desk": a place. Someone named by a role there
# ("the property manager at reception") is the contact met at the desk; a name
# alone there ("Maria at reception") is read as the gatekeeper.
_AT_DESK = re.compile(r"\s+(?:at|by|in) (?:the )?(?:front desk|front-desk|frontdesk|reception|lobby)\b")
# Decision-maker roles only (the buyer too, as extract()'s rules name it): an
# administrator or coordinator at reception is as likely to be the front desk
# as the contact. Not a possessive: "the manager's assistant" is not the manager,
# nor is "the assistant to the manager" or "the secretary of the owner".
# A title with a role word in it ("the office manager", "the assistant manager")
# is the contact on purpose: reps name decision-makers that way.
_ROLE = re.compile(r"(?<!\bto )(?<!\bto the )(?<!\bof )(?<!\bof the )"
                   r"\b(?:manager|owner|director|gm|supervisor|president|ceo|cfo|coo|vp|buyer)\b(?!['’]s)")


def _spoke_with(value: str) -> str | None:
    """"target", "alternate", "someone" (a conversation, with whoever: "spoke
    with contact", "spoke with Rachel, the manager", "spoke with the target's
    assistant"), "gatekeeper" ("spoke with Maria at reception"), "nobody"
    ("no contact", "spoke with no one"), or None (anything else)."""
    text = norm(value)
    if _NO_CONTACT.match(text):
        return "nobody"
    m = _SPOKE_WITH.match(text)
    if not m or m.group(1) in _NOBODY:
        return None
    named = m.group(1) if m.group(1) in ("target", "alternate") and not m.group(2) else None
    if named:                      # "spoke with the target at the front desk": the place is not the person
        return named
    place = _AT_DESK.search(text)
    person = text[:place.start()] if place else text
    # The verb is not part of the person: "spoke to the manager" is the manager.
    if place and _ROLE.search(re.sub(rf"^{_TALKED} ", "", person)) and not _GATEKEEPER.search(person):
        return "someone"
    return "gatekeeper" if _GATEKEEPER.search(text) else "someone"


def field_value_agrees(field_id: str, expected: str, actual: str) -> bool:
    """value_agrees, plus field rules. U-04, U-07 and U-09 hold several items,
    "; " between them: every item of the key must be in the answer. U-01, U-06
    and U-09 are compared part by part (_parts_agree), U-04 and U-07 category
    and detail (_category_agrees). And for U-02 (contact outcome) a KEY of
    "spoke with contact" -- a conversation is clear from the note but not
    whether it was the target or an alternate -- accepts any answer that says
    the rep spoke with someone -- but not the front desk or a gatekeeper. A key
    that names target or alternate still has to be matched ("spoke with the
    target" is the same answer). A number is read as its text (a count sent
    as 12, as before this rule); a dict or a list from the live agent is not
    a value the field's format allows: it does not agree, and never raises
    out of scoring."""
    if isinstance(actual, (int, float)) and not isinstance(actual, bool):
        actual = str(actual)
    if not isinstance(actual, str):
        return False
    expected = expected if isinstance(expected, str) else str(expected or "")
    if field_id == "U-02":
        e, a = _spoke_with(expected), _spoke_with(actual)
        if e and a:
            if {"gatekeeper", "nobody"} & {e, a}:
                return e == a
            return e == "someone" or e == a
    if field_id in _SEVERAL:
        # Every item the key has must be in the answer; an extra item is not
        # held against it (as a longer answer is not, in value_agrees).
        got = _items(actual)
        return all(_key_item_found(field_id, e, got) for e in _items(expected))
    return _item_agrees(field_id, expected, actual)


def _key_item_found(field_id: str, expected: str, got: list[str]) -> bool:
    """A key item matched by an answer item. A key item that lists categories
    (_key_items) is found piece by piece, or whole in one answer item that
    holds every word of it, none negated on one side only (the same list
    written as the key writes it)."""
    pieces = _key_items(field_id, expected)
    if len(pieces) > 1:
        e = _one_spelling(field_id, expected)
        for a in (_one_spelling(field_id, x) for x in got):
            if _stems(_unnegated(e)) <= _stems(_unnegated(a)) and _wording_agrees(e, a):
                return True
    return all(any(_item_agrees(field_id, p, a) for a in got) for p in pieces)


def _one_spelling(field_id: str, text: str) -> str:
    """Each of the field's categories written one way ("mis picks" and
    "mispicks" both "mispick")."""
    t = _clean(text)
    for cat in _CATEGORIES[field_id]:
        t = _CATEGORY_IN[cat].sub(re.sub(r"\W", "", cat), t)
    return t


def _key_items(field_id: str, expected: str) -> list[str]:
    """The key's items. A U-04 / U-07 key item that lists categories with
    commas and no colon ("backorders, mis picks, late trucks"): each
    piece is an item, so each must be in the answer and one
    alone is not enough. A comma after one category starts its detail
    ("order placed, 12 doors"), not a list. Only the key is split: an
    answer's items are its "; " parts, as the prompt asks ("return/credit,
    order placed in error" is not "order placed")."""
    out = []
    for e in _items(expected):
        if field_id in _CATEGORIES and ":" not in e and _lists_after_category(field_id, e):
            out += [p.strip() for p in e.split(",") if p.strip()]
        else:
            out.append(e)
    return out


def _key_items_all(field_id: str, expected: str) -> list[str]:
    """Every item of a key, a comma list's pieces counted one by one."""
    return [p for e in _items(expected) for p in _key_items(field_id, e)]


def _lists_after_category(field_id: str, item: str) -> bool:
    """A category, a comma, and another category among the pieces: a list
    ("backorders, mis picks, ..."), not a detail ("order placed, 12
    doors")."""
    pieces = [p for p in (x.strip() for x in item.split(",")) if p]
    cats = [_category_of(field_id, p) for p in pieces]
    first, detail = cats[0] if cats else (None, "")
    return len(pieces) > 1 and first is not None and not detail and any(c for c, _ in cats[1:])


# Fields that hold every item the note states, "; " between them. U-07 too:
# the prompt's "record each" covers both category fields. U-01 too: the key
# names one contact, but an answer may name two ("Alex | | unknown; Jordan |
# buyer | orders"), and each is read on its own, so one contact's authority
# is never read as the other's.
_SEVERAL = frozenset({"U-01", "U-04", "U-07", "U-09"})
# Fields written in parts: U-01 "name | role | authority", U-06 "competitor |
# objection", U-09 "action | owner | date". Compared part by part, so a part
# the key has cannot be dropped and a part cannot be matched against another.
_PARTS = {"U-01": 3, "U-06": 2, "U-09": 3}
# Category fields, with a detail after a colon ("order placed: $450"); the
# categories are the prompt's words (a test holds the two together).
_CATEGORIES = {"U-04": frozenset({"order placed", "quote created", "quote pending approval", "return/credit"}),
               "U-07": frozenset({"backorder", "mispick", "damage", "missing item", "eta request", "warranty"})}
_MIN_PART = 2       # a part can be two letters ("GM")
_MIN_WORDS = 2      # a shorter answer needs two words or more ("send" is not "send samples")
_MIN_VALUE = 3      # containment needs three characters or more
_MIN_STEM = 2       # letters a stem keeps
_SHORT_WORD = 3     # a word this short keeps its "s" ("has", "gas")
_VOWEL = re.compile(r"[aeiouy]")
# A part left empty, however it is written.
_EMPTY = ("", "not stated", "null", "none", "n/a", "unknown", "unspecified", "not specified")
# The rep as owner of a next step, however it is written.
_REP = frozenset({"rep", "the rep", "me", "i", "we", "us", "myself", "sales rep"})
# The rep as the one who acts, in an answer without parts ("us" in "call us
# back" is the customer acting on the rep).
_REP_ACTS = frozenset({"rep", "i", "we"})
_AUTHORITY_AT = 2   # U-01's third part
_STOP = frozenset({"a", "an", "the", "to", "and", "on", "of", "for", "with", "in", "at", "if", "that",
                   "this", "it", "them", "her", "him", "his", "their", "any", "some", "up", "then"})


def _items(value: str) -> list[str]:
    return [p for p in (x.strip() for x in str(value or "").split(";")) if p] or [""]


# One spelling of a category written as one word or two ("back order",
# "back-order"): the key and the answer use either. Merged everywhere: the
# prompt has the model write "backorder", so this matters only for free
# wording, where "back order" means a backorder ("supplier put back order on
# hold"); the rare "sent it back order again" is accepted as a miss.
_ONE_WORD = re.compile(r"\bback[\s-]+order")


def _one_word(text: str) -> str:
    return _ONE_WORD.sub("backorder", text)


def _clean(text: str) -> str:
    a = _same_number(_DIMENSION.sub(r"\1x", _one_word(norm(text))))
    a = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", a)      # a full stop is not part of a word; "5.5" keeps its point
    return re.sub(r"[^\w$%./-]+", " ", a).strip()


def _empty(part: str) -> bool:
    return _clean(part) in _EMPTY


def _part_agrees(expected: str, actual: str) -> bool:
    """value_agrees for one part: a role can be two letters ("GM", "FD")."""
    a, b = _clean(expected), _clean(actual)
    return a == b or (min(len(a), len(b)) >= _MIN_PART and (_within(a, b) or _within(b, a)))


def _words(text: str) -> set[str]:
    return {w for w in _clean(text).split() if w not in _STOP}


def _stem(word: str) -> str:
    """A light stem for the regular forms of a word: the plural or "-s"
    first, then "-ing" / "-ed" (not the "eed" of "need", "speed"), a doubled
    last consonant, a final "e": "sending" -> "send", "putting" -> "put",
    "needs"/"need"/"needed", "speeds"/"speed", "proceeds"/"proceed",
    "making"/"make", "using"/"use"/"used", "boxes"/"box",
    "statuses"/"status", "pricing"/"price", "replies"/"reply"; "business"
    kept. An irregular form ("sent", "bought") is another word, and so is a
    word whose "-ed" follows "ee" ("agreed" is not "agree": it cannot be told
    from "need"). An ending comes off only when what is left has a vowel:
    "bring", "thing" and "shed" keep theirs. A doubled last consonant goes
    with or without an ending, so "add" = "adding" = "added", "staff" =
    "staffed" (and "add" = "ad", which no one writes for the other). Light by
    design: a few unrelated words still meet ("news"/"new", "evening"/"even")."""
    if word in _REP:
        return "rep"
    if word.endswith(("ies", "ied")) and len(word) - 3 >= _MIN_STEM:  # "replies", "tried" -> "reply", "try"
        word = word[:-3] + "y"         # the "y" it adds is the vowel: no vowel check
    elif word.endswith("es") and (word[-3:-2] in ("s", "x", "z") or word[-4:-2] in ("ch", "sh")) and _base(word, 2):
        word = _base(word, 2)
    elif len(word) > _SHORT_WORD and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        word = word[:-1]
    if word.endswith("ing") and _base(word, 3):
        word = _base(word, 3)
    elif word.endswith("ed") and not word.endswith("eed") and _base(word, 2):
        word = _base(word, 2)
    if len(word) > _MIN_STEM and word[-1] == word[-2] and word[-1] not in "aeiouls":
        word = word[:-1]
    if len(word) > _MIN_STEM and word.endswith("e") and not word.endswith("ee"):
        word = word[:-1]
    return word


def _base(word: str, n: int) -> str:
    """``word`` less its last ``n`` letters, or "" when what is left is no
    stem: fewer than two letters, or no vowel ("br" of "bring")."""
    base = word[:-n]
    return base if len(base) >= _MIN_STEM and _VOWEL.search(base) else ""


def _stems(text: str) -> set[str]:
    return {_stem(w) for w in _words(text)}


# A negation: "do not send", "won't", "no budget", "never", "unable to",
# "neither ... nor". The cleaning turns "won't" into "won t".
_NEGATION = re.compile(r"\b(?:not|no|never|cannot|nothing|without|unable|neither|nor|\w+n t)\b")
_SCOPE = 2          # the words a negation covers: the next two that are not filler
# Words a negation reaches past: "will not be able to send", "never ever send".
_PAST = frozenset({"be", "able", "ever", "going", "get", "got", "even"})


def _negated(text: str) -> set[str]:
    """The stems a negation covers: "do not send the quote" -> send, quote;
    "price not too high" -> too, high; "no rush" -> rush. A negation stops at
    punctuation: in "items not received, order placed" it does not reach
    "order"."""
    out: set[str] = set()
    pending = False         # a negation that covered nothing before the comma ("never, ever send")
    for clause in _CLAUSE.split(norm(text)):
        c = _clean(clause)
        starts = [m.end() for m in _NEGATION.finditer(c)]
        if pending:
            starts.insert(0, 0)
        pending = False
        for start in starts:
            covered = [w for w in _NEGATION.sub(" ", c[start:]).split() if w not in _STOP and w not in _PAST][:_SCOPE]
            out |= {_stem(w) for w in covered}
            pending = pending or not covered
    return out


# Where a negation's reach ends.
_CLAUSE = re.compile(r"[,.;:!?()\n]|\s-\s")


def _unnegated(text: str) -> str:
    """``text`` without its negation words (what they cover stays)."""
    return _NEGATION.sub(" ", _clean(text))


def _wording_agrees(expected: str, actual: str) -> bool:
    """A next step's action or an objection: the same words in another order
    or with filler dropped or added ("check the filters" for "check on the
    filters", "buys from a set vendor" for "buys parts from a set vendor").
    Every word of the key is in the answer; or the answer is the shorter, two
    words or more, all of them the key's ("send" is not "send samples"). A
    key word negated on one side only fails ("do not send quote" is not "send
    quote"); a negation of other words does not ("send quote, no rush"). The
    rep however written ("let me know" = "let rep know": the owner rule has
    the model write "rep") and a word's regular forms ("sending" = "send") are
    the same word. Once the negations agree, the negation words themselves
    are not compared ("not interested" = "no interest")."""
    e, a = _stems(_unnegated(expected)), _stems(_unnegated(actual))
    if (_negated(expected) & e) != (_negated(actual) & e):
        return False
    if not e or not a:                     # only filler words
        return _part_agrees(expected, actual)
    return e <= a or (len(a) >= _MIN_WORDS and a <= e)


# The authority words by stem: "orders", "ordering", "orderer"; "approves",
# "approval", "approver".
_AUTHORITY_STEMS = {"orders": {"order", "orderer"},
                    "approves": {"approv", "approval", "approver"},
                    "neither": {"neither"}}
# "neither stated" / "not stated" say nothing about authority.
_NOT_SAID = re.compile(r"\b(?:neither|not|none) (?:stated|specified|given|mentioned|said)\b")


def _authority(text: str) -> frozenset[str]:
    """The authorities said in the text: orders, approves, neither (empty when
    none is said). An authority word after a negation in the same clause is
    not said ("does not order", "not the one who orders", "neither orders nor
    approves" is "neither"); a clause ends at punctuation or "but" ("orders,
    not approves")."""
    said: set[str] = set()
    for clause in _AUTHORITY_CLAUSE.split(norm(text)):
        words = _NOT_SAID.sub(" ", _clean(clause)).split()
        negated = False
        for w in words:
            if w == "neither":
                said.add("neither")
            if _NEGATION.fullmatch(w) or w == "t":       # "t" of "don t"
                negated = True
                continue
            stem = _stem(w)
            for k, stems in _AUTHORITY_STEMS.items():
                if k != "neither" and stem in stems and not negated:
                    said.add(k)
    return frozenset(said)


_AUTHORITY_CLAUSE = re.compile(r"[,.;:!?()\n]|\s-\s|\bbut\b")


# A role written two ways ("GM", "the GM's" = "general manager").
_SAME_ROLE = ((re.compile(r"\bgm\b"), "general manager"),)


def _role(part: str) -> str:
    p = _clean(part)
    for short, full in _SAME_ROLE:
        p = short.sub(full, p)
    return p


def _drop_words(text: str, words: str) -> str:
    """``text`` without ``words`` where they stand as whole words ("Al" leaves
    "approval" as it is)."""
    return re.sub(r"(?<!\w)" + re.escape(words) + r"(?!\w)", " ", text)


def _owner(part: str) -> str:
    p = _clean(part)
    return "rep" if p in _REP else p


def _item_agrees(field_id: str, expected: str, actual: str) -> bool:
    if field_id == "U-06" and "|" not in expected:     # an objection the key keeps without the "|"
        return _wording_agrees(expected, actual)
    if field_id in _PARTS:
        return _parts_agree(field_id, expected, actual)
    if field_id in _CATEGORIES:
        return _category_agrees(field_id, expected, actual)
    return value_agrees(expected, actual)


def _category_of(field_id: str, text: str) -> tuple[str | None, str]:
    """The category a value starts with, one of the field's however its words
    are joined or a plural ("return / credit", "return-credit",
    "Order-placed", "missing items"); a shortened one is none ("quote:
    $400"). Then the rest of the value (its detail)."""
    c = _clean(text)
    for cat, pattern in _CATEGORY_STARTS[field_id]:
        m = pattern.match(c)
        if m:
            return cat, c[m.end():].strip()
    return None, c


def _spelled(cat: str, inflected: bool = False) -> str:
    """A category however its words are joined, singular or plural; a
    category with a split spelling of its own ("miss pick") has it too.
    ``inflected``: also its "-ed" / "-ing" forms ("backordered", "damaged",
    "mispicking") -- read in free wording only: an answer that starts with
    one describes ("damaged door on backorder"), it does not name a category."""
    words = _SPLIT_SPELLING.get(cat) or r"[\s/-]*".join(map(re.escape, re.split(r"[ /]", cat)))
    if words.endswith("y"):         # "warranty": "warranties" (and "warrantied" in free wording)
        return words[:-1] + (r"(?:y|ies|ied)" if inflected else r"(?:y|ies)") + r"(?![\w/-])"
    if not inflected:
        return words + r"(?:e?s)?(?![\w/-])"
    if words.endswith("e"):
        return words[:-1] + r"(?:e[sd]?|ing)(?![\w/-])"
    return words + r"(?:e?s|ed|ing)?(?![\w/-])"


# A one-word category also written as two ("miss picks", "mis-pick").
_SPLIT_SPELLING = {"mispick": r"miss?[\s-]*pick"}


_CATEGORY_STARTS = {f: [(cat, re.compile(_spelled(cat))) for cat in sorted(cats, key=len, reverse=True)]
                    for f, cats in _CATEGORIES.items()}
# A category anywhere in an answer's free wording ("fridges on back order",
# "faucets backordered").
_CATEGORY_IN = {cat: re.compile(r"(?<![\w/-])" + _spelled(cat, inflected=True))
                for cats in _CATEGORIES.values() for cat in cats}
# Numbers, which a detail cannot drop ("6 units" is not "units").
_NUMBER = re.compile(r"\d+(?:[.x]\d+)*")


def _detail_agrees(kdet: str, adet: str, actual: str) -> bool:
    """The key's detail in the answer's detail, or anywhere in the answer;
    every number the key's detail holds must be in the answer."""
    if _empty(kdet):
        return True
    if not set(_NUMBER.findall(kdet)) <= set(_NUMBER.findall(_clean(actual))):
        return False
    return _part_agrees(kdet, adet) or _part_agrees(kdet, actual)


def _denied(adet: str) -> bool:
    """A detail that only says no: "order placed? no", "order placed: not yet"."""
    rest = [w for w in adet.split() if w not in _STOP and w not in ("yet", "t")]
    return bool(rest) and all(_NEGATION.fullmatch(w) for w in rest)


def _category_agrees(field_id: str, expected: str, actual: str) -> bool:
    """U-04 / U-07: the category, then the detail. An answer that starts with
    a category must start with the key's ("order placed" is not
    "return/credit: order placed in error" nor "quote created for an order
    placed"); a shortened one is none ("quote: $400" is not "quote created").
    An answer with no category (development's free wording) must hold the
    key's category, not negated ("fridges on back order"; "no damage" is not
    "damage"), and a category answered "no" is not given ("order placed? no").
    The key's detail must be in the answer's detail or anywhere in it, with
    every number it holds ("6 units" is not "units"). A key with no category
    (a U-07 issue no category fits) is held to the whole answer."""
    kcat, kdet = _category_of(field_id, expected)
    if kcat is None:
        return value_agrees(expected, actual)
    acat, adet = _category_of(field_id, actual)
    if acat is None:
        # negated as the answer spells it ("no miss picks")
        said = _CATEGORY_IN[kcat].search(adet)
        if not said or _stems(said.group(0)) & _negated(actual):
            return False
    elif acat != kcat or _denied(adet):
        return False
    return _detail_agrees(kdet, adet, actual)


def _split(value: str, n: int) -> list[str]:
    """An answer's ``n`` parts: a part it leaves out at the end is empty, one
    past the n-th is dropped ("send samples | rep" = "send samples | rep |")."""
    return ([p.strip() for p in value.split("|")] + [""] * n)[:n]


def _same_part(key: str, theirs: str, parted: bool, want: list[str]) -> bool:
    return _part_agrees(key, theirs)


def _same_role(key: str, theirs: str, parted: bool, want: list[str]) -> bool:
    return _part_agrees(_role(key), _role(theirs))


def _same_wording(key: str, theirs: str, parted: bool, want: list[str]) -> bool:
    return _wording_agrees(key, theirs)


def _same_owner(key: str, theirs: str, parted: bool, want: list[str]) -> bool:
    """The rep however written: as the owner part, the rep alone ("me",
    "rep", "sales rep Sam", "Sam (rep)") -- not negated, not one of several
    owners ("Dana, not me", "Dana, cc rep"); in an answer without parts, a rep
    who acts ("I", "we", "rep": "call us back" is the customer acting). A key
    that names someone else is not the rep."""
    if _owner(key) == "rep":
        return _is_rep_owner(theirs) if parted else bool(_REP_ACTS & set(_clean(theirs).split()))
    return not (parted and _is_rep_owner(theirs)) and _part_agrees(key, theirs)


# The rep named as an owner: "sales rep Sam", "rep Sam", "Sam (rep)".
_REP_NAMED = re.compile(r"^(?:(?:the |our )?(?:sales )?rep(?: \w+)?|\w+(?: \w+)? \((?:the |sales )?rep\))$")
# Another owner beside the rep, or a list of owners.
_OTHER_OWNER = re.compile(r"[,;&/+]|\b(?:and|cc|with|or)\b")


def _is_rep_owner(part: str) -> bool:
    """The owner part names the rep and only the rep."""
    p = norm(part).strip(" .")
    if _NEGATION.search(_clean(p)) or _OTHER_OWNER.search(p):
        return False
    return _clean(p) in _REP or bool(_REP_NAMED.match(p))


def _same_authority(key: str, theirs: str, parted: bool, want: list[str]) -> bool:
    """U-01's authority: the key's must be said (an added one is not held
    against it); "unknown" in the key means the note does not say it, so an
    answer that says orders, approves or neither is wrong. In an answer
    without parts, the key's name and role are not read as authority ("order
    desk clerk")."""
    if not parted:
        theirs = _clean(theirs)
        for p in want[:2]:
            if not _empty(p):
                theirs = _drop_words(theirs, _clean(p))
    k, said = _authority(key), _authority(theirs)
    return k <= said if k else not said


# How each part is compared, by (field, place); any other part: _same_part.
_PART_RULES = {("U-01", 1): _same_role, ("U-01", 2): _same_authority,
               ("U-06", 1): _same_wording,                       # the objection
               ("U-09", 0): _same_wording, ("U-09", 1): _same_owner}
# Parts compared even when the key leaves them empty.
_ALWAYS = frozenset({("U-01", 2)})


def _parts_agree(field_id: str, expected: str, actual: str) -> bool:
    """Each part the key fills must be in the answer's part at the same place
    (an answer with the field's "|" count), or anywhere in the answer (an
    answer with no "|"). An answer with another "|" count (a part dropped at
    the end, two contacts, the parts out of place) agrees if either reading
    does. A part the key leaves empty does not count against the answer
    (except U-01's authority); a part the key does not write (a key with fewer
    "|") is not compared."""
    n = _PARTS[field_id]
    want = [p.strip() for p in expected.split("|")][:n]
    pipes = actual.count("|")
    if pipes == n - 1:
        return _read(field_id, want, _split(actual, n), actual)
    if pipes == 0:
        return _read(field_id, want, None, actual)
    agrees = _read(field_id, want, _split(actual, n), actual) or _read(field_id, want, None, actual)
    if agrees and field_id == "U-01" and len(want) > _AUTHORITY_AT and not _authority(want[_AUTHORITY_AT]):
        # the key's "unknown" rules an authority out: neither reading may say one
        # ("Alex | orders", "Alex | buyer | unknown | orders")
        agrees = all(_same_authority(want[_AUTHORITY_AT], theirs, parted, want)
                     for theirs, parted in ((_split(actual, n)[_AUTHORITY_AT], True), (actual, False)))
    return agrees


def _read(field_id: str, want: list[str], got: list[str] | None, actual: str) -> bool:
    """The key's parts against the answer's (``got``) or, with none, against
    the whole answer."""
    for i, part in enumerate(want):
        if _empty(part) and (field_id, i) not in _ALWAYS:
            continue
        rule = _PART_RULES.get((field_id, i), _same_part)
        if not rule(part, got[i] if got else actual, got is not None, want):
            return False
    return True


def value_agrees(expected: str, actual: str) -> bool:
    """Same after normalising, or one contains the other ("12 units" and
    "12 units a month") -- the rule the two answer-key builds were compared
    with, so the agent is held to the same bar as the key itself."""
    a, b = _clean(expected), _clean(actual)
    # containment on word edges: "12 units" is in "12 units a month", not in
    # "112 units"; "$100" is not in "$100.50" or "$100,000"
    return a == b or (min(len(a), len(b)) >= _MIN_VALUE and (_within(a, b) or _within(b, a)))


def _same_number(text: str) -> str:
    """One way to write a number: "1,200" -> "1200" (so the cleaning does not
    split it), "5.50" -> "5.5", "1,200.00" / "2.0x4" -> "1200" / "2x4"."""
    text = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", text)
    text = re.sub(r"(\d\.\d*?[1-9])0+(?!\d)", r"\1", text)
    return re.sub(r"(\d)\.0+(?!\d)", r"\1", text)


def _within(part: str, whole: str) -> bool:
    return re.search(r"(?<!\w)(?<!\d\.)" + re.escape(part) + r"(?!\w|\.\d)", whole) is not None


# ---------------------------------------------------------------------------
# One case
# ---------------------------------------------------------------------------

def score_case(case: Case, actual: dict | None) -> dict:
    """``actual``: the args of the agent's last submit_visit_notes call, or None
    if it never staged. Returns a JSON-safe dict of per-item outcomes."""
    staged = actual is not None
    actual = actual or {}
    out: dict = {"id": case.id, "vertical": case.vertical, "staged": staged,
                 "event_type": None, "topics": [], "off_plan": [], "fields": [],
                 "fields_captured": "must_capture" in actual, "faithful": None}

    # Event type. The key leaves it null when the note shows no conversation
    # and no call; the business's rule (Jeremy, AIML-1537 thread; confirmed
    # by Tobi, 2026-10-14) makes that On-site visit: a Meeting is a business
    # conversation with a customer contact, and front desk or gatekeeper only
    # is an On-site visit.
    if "event_type" not in case.contested:
        want = case.event_type or NO_PERSON_EVENT
        got = actual.get("event_type")
        out["event_type"] = {"expected": want, "actual": got, "ok": norm(got) == norm(want)}

    # Topics
    rows = [t for t in (actual.get("topics") or []) if isinstance(t, dict)]
    planned = {norm(t) for t in case.planned_topics}
    out["off_plan"] = [t.get("topic") for t in rows if norm(t.get("topic")) not in planned]
    for exp in case.topics:
        title = exp["topic"]
        if title in case.contested:
            continue
        mine = [t for t in rows if norm(t.get("topic")) == norm(title)]
        if not staged:
            status, code = NOT_STAGED, None
        elif len(mine) > 1:
            status, code = DUPLICATE, None
        elif mine and mine[0].get("discussed", True):
            status, code = DISCUSSED, mine[0].get("disposition_code")
        else:
            status, code = NOT_DISCUSSED, None
        want = DISCUSSED if exp["discussed"] else NOT_DISCUSSED
        item = {"topic": title, "expected": want, "actual": status,
                "status_ok": status == want}
        if exp["discussed"]:
            item["expected_code"] = exp["disposition_code"]
            item["actual_code"] = code
            item["code_ok"] = status == DISCUSSED and _as_int(code) == exp["disposition_code"]
        out["topics"].append(item)

    # Must-capture fields
    got_fields = actual.get("must_capture") or {}
    for fid, want in case.fields.items():
        if fid in DERIVED_FIELDS or fid in case.contested:
            continue
        got = got_fields.get(fid)
        e, a = _stated(want), _stated(got)
        outcome = ("TP" if e and a else "FN" if e else "FP" if a else "TN")
        item = {"field": fid, "expected": want, "actual": got, "outcome": outcome}
        if outcome == "TP":
            item["value_ok"] = field_value_agrees(fid, want, got)
            if fid in _SEVERAL:
                # an answer may list more items than the key without losing
                # the value; counted, so hedging shows instead of passing silently
                item["extra_items"] = max(0, len(_items(str(got))) - len(_key_items_all(fid, str(want))))
        out["fields"].append(item)
    return out


def _as_int(code):
    try:
        return int(code)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# Many cases
# ---------------------------------------------------------------------------

def _rate(num: int, den: int) -> float | None:
    return num / den if den else None


def aggregate(scores: list[dict], priorities: dict[str, int]) -> dict:
    """Roll up per group: 'all' plus each vertical. Field precision/recall are
    also rolled up per priority and per field."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for s in scores:
        groups["all"].append(s)
        groups[s["vertical"]].append(s)
    return {g: _rollup(items, priorities) for g, items in sorted(
        groups.items(), key=lambda kv: (kv[0] != "all", kv[0]))}


def _rollup(scores: list[dict], priorities: dict[str, int]) -> dict:
    ev = [s["event_type"] for s in scores if s["event_type"]]
    topics = [t for s in scores for t in s["topics"]]
    codes = [t for t in topics if "code_ok" in t]
    judged = [s["faithful"] for s in scores if s["faithful"] is not None]
    captured = any(s["fields_captured"] for s in scores)

    by_prio: dict[str, list[dict]] = defaultdict(list)
    by_field: dict[str, list[dict]] = defaultdict(list)
    for s in scores:
        for f in s["fields"]:
            by_prio[f"P{priorities.get(f['field'], '?')}"].append(f)
            by_field[f["field"]].append(f)

    not_discussed = [t for t in topics if t["expected"] == NOT_DISCUSSED]
    return {
        "cases": len(scores),
        "not_staged": sum(not s["staged"] for s in scores),
        "event_type": _acc(sum(e["ok"] for e in ev), len(ev)),
        "topic_status": _acc(sum(t["status_ok"] for t in topics), len(topics)),
        # Of the planned topics the rep did NOT discuss, the share the agent
        # claimed as discussed -- the costly miss (an outcome is recorded for a
        # campaign nobody talked about). Lower is better.
        "over_claimed": _acc(sum(t["actual"] == DISCUSSED for t in not_discussed), len(not_discussed)),
        "disposition": _acc(sum(t["code_ok"] for t in codes), len(codes)),
        "duplicate_rows": sum(t["actual"] == DUPLICATE for t in topics),
        "off_plan_rows": sum(len(s["off_plan"]) for s in scores),
        "faithfulness": _acc(sum(judged), len(judged)),
        "fields_captured": captured,
        "fields": {"all": _prf(sum(by_prio.values(), []))}
                  | {p: _prf(v) for p, v in sorted(by_prio.items())},
        "per_field": {fid: _prf(v) for fid, v in sorted(by_field.items())},
    }


def _acc(ok: int, n: int) -> dict:
    return {"ok": ok, "n": n, "rate": _rate(ok, n)}


def _prf(items: list[dict]) -> dict:
    c = defaultdict(int)
    for f in items:
        c[f["outcome"]] += 1
    right = sum(1 for f in items if f.get("value_ok"))
    return {
        "stated": c["TP"] + c["FN"],
        "tp": c["TP"], "fn": c["FN"], "fp": c["FP"], "tn": c["TN"],
        # recall: of what the rep said, how much the agent captured
        "recall": _rate(c["TP"], c["TP"] + c["FN"]),
        # precision: of what the agent filled in, how much the rep said
        "precision": _rate(c["TP"], c["TP"] + c["FP"]),
        # fabrication: of what the rep did NOT say, how much the agent filled in
        "fabrication": _rate(c["FP"], c["FP"] + c["TN"]),
        # value accuracy: of the fields captured, how many match the key
        "value_accuracy": _rate(right, c["TP"]),
        # captured values listing more items than the key ("; "): not wrong,
        # but a second contact or an extra next step shows here
        "extra_items": sum(1 for f in items if f.get("extra_items")),
    }


# ---------------------------------------------------------------------------
# Repeats: run-to-run variance
# ---------------------------------------------------------------------------

HEADLINE = ("event_type", "topic_status", "disposition", "faithfulness")


def variance(runs: list[dict]) -> dict:
    """Spread of each headline rate (group 'all') across repeated runs of the
    same config, so a real change can be told from model noise."""
    out = {}
    for m in HEADLINE:
        vals = [r["all"][m]["rate"] for r in runs if r["all"][m]["rate"] is not None]
        if vals:
            out[m] = {"runs": len(vals), "mean": statistics.fmean(vals),
                      "min": min(vals), "max": max(vals),
                      "stdev": statistics.stdev(vals) if len(vals) > 1 else 0.0}
    return out
