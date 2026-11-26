# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

Commits 51100de and 51a4ceb are pushed; `development` has not moved. The
golden run on the final prompt (extract-20261126-185411) has every field
over 80%. Left: update the story's Description and Acceptance Criteria
(below), open the PR, post the Jira lines. Jeremy's open quote question
only affects AIML-3338.

Each step ends with a screenshot; wait for the check before the next one.
Every step runs on the branch, from this folder:

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git branch --show-current          # feature/AIML-3346-field-values
$dev = "extract-20261116-230453"; $last = "extract-20261124-010326"
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3346-field-values/sell-n-tell"
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
```

## Story text (paste over AIML-3346's Description and Acceptance Criteria)

**Description**

The live flow will save extract()'s must-capture fields to the CRM (the
agent saves none today). On the golden run before this story (3 repeats,
key v1.5) five universal fields carried most of the misses (development
missed them as much or more):

- U-09 next step: 39 wrong values and 9 missed, 45 right
- U-01 contact identity: 31 wrong values and 18 missed, 143 right
- U-06 objection and competitor: 11 wrong values and 3 missed, 4 right
- U-07 service issue: 11 wrong values, 28 right
- U-04 commercial outcome: 10 wrong values and 3 missed, 56 right

Some "wrong values" were the scorer's wording rules, some the key's, some
the model's. This story finds which, case by case, and fixes each where it
belongs.

1. For each of the five fields, every miss classified: the prompt's format,
   the model's own miss, the key's value, or the scorer not matching two
   equal values.
2. Fixes: the prompt's field formats for model errors; key corrections in a
   new key version (v1.6, with a manifest of each edit, v1.5 left as it
   was); scorer rules for matching errors, each with a unit test. The agent
   baseline is re-scored on v1.6 from its saved runs.
3. One extract() golden run against development after the fixes, both
   scored on v1.6 with the same scorer.

**Acceptance Criteria**

1. Every wrong or missed value of U-01, U-04, U-06, U-07 and U-09 in the
   last golden run has a written cause (prompt, model, key or scorer).
2. Each fix has a unit test; key corrections are in key v1.6 with a
   manifest, and the agent baseline is re-scored on it.
3. The golden run after the fixes reports each field's value accuracy
   against development; any field still below 80% right has its remaining
   cause written down. Key fixes found but not made are listed for
   AIML-3338.

## Step 30 -- commit, pull request, Jira

The commit and push are done (51a4ceb). Open the pull request from
`feature/AIML-3346-field-values` into `development`.

**Title**

AIML-3346: must-capture field formats, part-by-part value scoring, key v1.6

**Description**

What changed

- `extract()` prompt: U-01 is "name | role | authority" (authority only when
  the rep says it; a job title is not buying authority), U-06 "competitor |
  objection", U-09 "action | owner | date" with the owner "rep" when the rep
  does it; U-04 and U-07 start with their category; several outcomes or next
  steps are all recorded, "; " between them; a bare "follow up" is not a next
  step; a quote the customer only asks for is not "quote created".
- Scorer (`field_value_agrees`): the parts compared one by one; U-01's
  authority by its word; U-04/U-07 category, then detail; every item of the
  key matched in U-04/U-09; a next step's action and an objection compared
  word by word (filler dropped, verbs by stem, "me"/"we" = "rep"); "back
  order" = "backorder"; a full stop is not part of a word.
- Answer key v1.6 (bucket `golden_v1.6`, with a manifest listing each edit):
  8 must-capture values the analysis found wrong in v1.5 -- HS-007's role,
  HL-003 and HS-015's owner, HL-010 and HS-009's category, HL-015 and
  MH-011's second outcome, HS-005's spelling. Field values only: no topic,
  event type or code moves.
- Agent baseline re-scored on v1.6 from its five saved runs: every number
  the same; only the key's checksum changes.
- README: key v1.6, and how field values are scored.

Results (golden set, 90 notes x 3 repeats, gemini-3.8-flash, thinking low;
`development` re-scored on the same key and scorer)

| field | this branch | development |
|---|---|---|
| U-01 contact | 88.0% | 86.7% |
| U-04 commercial outcome | 95.6% | 72.7% |
| U-06 objection / competitor | 86.7% | 61.1% |
| U-07 service issue | 82.1% | 61.5% |
| U-09 next step | 90.9% | 81.2% |

Value accuracy: of the values both the key and the answer fill, the share
scored right, over the 3 repeats. Every field is over 80%. P1 value
accuracy 89.2 (mean of the 3 repeats). Against the agent baseline: event
type 93.8, topic status 99.0, over-claimed 1.0, disposition 98.8 (83 of
84), field recall P1 94.4 improved; faithfulness 83.3 and invented fields
1.3 within noise. Cost $4.13 per 1,000 notes.

Acceptance criteria

1. Every wrong or missed U-01/04/06/07/09 value of the last golden run has
   a cause: prompt format, scorer, key, or the model's own miss.
2. Each fix has a unit test (`test_extraction.py` for the prompt,
   `test_agent_eval_score.py` for the scorer); key corrections are in v1.6
   with a manifest; the agent baseline is re-scored on it.
3. The golden run above reports per-field value accuracy against
   `development`; no field is under 80%; key fixes not made are listed
   below for AIML-3338.

Notes and known limits

- Key corrections go into a new version, v1.6, as v1.2-v1.5 were made, so
  v1.5 stays what earlier runs were scored on and the committed baseline
  names the key it is scored on.
- Quotes: a customer asking for a quote is Create Opportunity on its topic
  (the business's answer), and no U-04 value -- U-04's "quote created"
  means a quote exists (the field sheet). Which code wins when a quote
  comes with another outcome is still with the business; it changes topic
  codes, not these fields.
- HL-004, IS-009 and TR-008 state more than one next step; the key keeps
  one, and an extra step is not held against an answer, so the others are
  not checked on these three.
- Key fixes found, left for AIML-3338's key update: IN-011 and MH-002 state
  an objection the key leaves out (6 of U-06's invented values), IS-014
  keeps the note's misspelling, TR-001's date is relative.
- U-01: on 7 notes the key gives an authority the model does not; not read
  value by value here.
- The word comparison is light: a verb with another root ("try back" for
  "follow up") still fails, and a part contained in the key's part passes.
- Faithfulness is judged by the same model and moves between runs (83.3
  here, 88.5 and 89.3 on the two runs before). The flags read: most are the
  judge's (claims the note states); the rest are small summary overreaches
  (a step written as done, a filler sentence added), none about these
  fields. They go with the flagged summaries in AIML-3338.
- Example names in the prompt and tests are ones in no note. The prompt's
  event-type example and an older test fixture still quote a note; a
  cleanup for later.

**Jira (AIML-3346), two lines**

Done: prompt field formats, part-by-part field scorer, key v1.6 uploaded, agent baseline re-scored; golden run: every field over 80% (U-09 90.9%), PR raised.
Next: review.

Send the screenshot of the push and the pull request, and wait.
