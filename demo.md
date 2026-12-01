# AIML-3346 -- PR description and one reply to edit

## 1. PR description -- replace the whole description with this

What changed

- `extract()` prompt: U-01 "name | role | authority", U-06 "competitor |
  objection", U-09 "action | owner | date" (owner "rep" when the rep does
  it); U-04 and U-07 start with their category; several outcomes or next
  steps all recorded; a quote the customer only asks for is not "quote
  created". No example is a golden note's wording or key value.
- Scorer (`field_value_agrees`): U-01, U-06, U-09 compared part by part
  (an answer with an unexpected "|" count read in parts or whole, either
  agreeing, but U-01's "unknown" authority ruled out in both; a negated
  authority is not said); U-04 / U-07 by the category the answer starts
  with, compared exactly (however its words are joined, or plural; in
  free wording also its -ed / -ing forms), then the detail with its
  numbers; U-01, U-04, U-07, U-09 hold several items, each read on its own
  (a key listing categories with commas too); the rep as owner must be
  named alone; word matching with filler words, regular word forms and
  "me"/"we" = "rep"; a key word negated on one side only fails (a negation
  stops at punctuation; "unable", "neither ... nor" read). Answers with
  more items than the key are counted (`extra_items`, per field in the
  rollup and the scorecard), not held against them. A number answer is
  read as text; a dict or list does not agree; blanks are read with
  extract()'s own not-stated rule. Known limits in the README, and: a list
  answer does not agree even when its one item would.
- Answer key v1.6 (bucket `golden_v1.6`, manifest lists the 8 edits): field
  values only. Agent baseline re-scored on it, unchanged (it fills no
  fields, so this is not a test of the scorer).
- `evals/golden_wording.py` (and a test): nothing in the app (both
  prompts), scorer, README or tests is a golden note's wording, key value or
  name. Golden names left by earlier stories in tests, comments and the
  confirmation prompt's example replaced. Both eval runners run it before
  any model call and stop INVALID (exit 2) on a hit; `--require-data` makes
  it usable as a gate.
- README: key v1.6, how field values are scored, known limits.
- Confirmation prompt (`confirmation.py`): one example name was a golden
  contact name; replaced, and the confirmation eval case that repeats it.
  Confirmation eval, old and new prompt, one run each: gating passed both,
  0 false confirms, 0 errors, 0 timeouts, accuracy 99.2% (116/117) both.

Results (golden set, 90 notes x 3 repeats, gemini-3.8-flash, key v1.6;
development re-scored on the same key and scorer). Value accuracy = right /
scored.

| field | this branch | development |
|---|---|---|
| U-01 contact | 176/192 = 91.7% | 150/173 = 86.7% |
| U-04 commercial outcome | 59/62 = 95.2% | 47/66 = 71.2% |
| U-06 objection / competitor | 10/14 = 71.4% | 13/18 = 72.2% |
| U-07 service issue | 36/39 = 92.3% | 32/39 = 82.1% |
| U-09 next step | 78/86 = 90.7% | 69/85 = 81.2% |

| metric | this branch | development |
|---|---|---|
| event type | 92.2 | 91.1 |
| topic status | 98.7 | 99.5 |
| over-claimed | 1.0 | 0.0 |
| disposition | 96.4 | 95.2 |
| faithfulness | 88.5 | 90.7 |
| field recall P1 | 93.3 | 91.1 |
| invented fields | 1.3 | 1.6 |
| cost per 1,000 notes | $4.13 | $3.60 |

Drops against development

- U-06 71.4 vs 72.2: of 4 wrong, 3 are the key's misspelling (IS-014 x3)
  and 1 the model's wording (IS-001); 4 more left empty (IN-009 x3, IS-001),
  which value accuracy does not count.
- U-04 left empty 7 times vs 3: IS-009 is the model's miss (an existing
  quote with changes asked for); TR-001 and IN-008 are scored wrong on
  development too.
- Faithfulness -2.2 (same-model judge, moves between runs) and cost +15%
  (a longer prompt).

Tried and dropped: prompt rules for U-04 (earlier orders, existing quotes)
added 12 invented values; a U-06 rule scored 75.0% and 78.6% on two runs
but did not fix its target and is within the runs' spread.

For AIML-3338: IS-014's spelling; IN-011 and MH-002's left-out objections;
TR-001's relative date and its "order placed"; orders placed before the
visit keyed both ways; the U-04 prompt rule for existing quotes; whether
U-04 should keep outcomes outside its four categories; the field sheet's
U-04 "or none"; IN-001's U-07 key, a list written with commas (to "; ");
a baseline from runs with fields filled, with
value_accuracy gated; moving the field-value rules to field_values.py;
U-01 one contact or all (a question to Jeremy); nulling blanks on the
agent's path once it stages through extract().


## 2. Review reply to edit -- Suresh's thread on non-text values (score.py)

His comment starts: "Nit: values are no longer coerced to text before
`_parts_agree` reads `actual.count("|")`."

Replace the posted reply with:

> Done at the top of `field_value_agrees`: a number is read as its text, a
> dict or list returns False instead of raising, and blanks are read with
> extract()'s own not-stated rule; tests cover each.

The other five replies stay as posted.
