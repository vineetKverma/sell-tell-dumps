# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

Every commit so far is pushed and `development` has not moved. The review
fixes ran on dev: run extract-20261127-163227, development re-scored on the
same key and scorer. The second review round changed the scorer and tests
only (no prompt change, so no new run): Step 32c takes them and re-scores
both runs; the PR numbers are then checked against it. Left: Step 32c,
Step 33.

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

## Step 32c -- take the round-2 scorer and tests, re-score both runs

```powershell
$new = "extract-20261127-163227"
git status --short
fp evals/agent_eval/score.py tests/test_extraction.py tests/test_agent_eval_score.py
foreach ($f in "evals/agent_eval/score.py", "tests/test_extraction.py", "tests/test_agent_eval_score.py") { Invoke-WebRequest "$raw/$f" -OutFile $f -UseBasicParsing }
fp app/extraction/extract.py evals/agent_eval/score.py tests/test_extraction.py tests/test_agent_eval_score.py evals/README.md
uv run pytest tests -q | Select-Object -Last 1
foreach ($r in $new, "$dev-v16") { uv run python -m evals.extract_eval.run --rescore "evals/runs/$r" | Select-String -Pattern "re-scoring|INVALID|written" }
uv run python -m evals.extract_eval.compare "evals/runs/$dev-v16" "evals/runs/$new"
uv run python C:/tmp/field_check.py $new | Select-String -Pattern "^== "
uv run python C:/tmp/field_check.py "$dev-v16" | Select-String -Pattern "^== "
```

Expected: `git status` shows the five modified files from Step 31 and the
untracked dataset scripts. Before the download: `728b2cb440fe` score.py,
`1304bc063ed9` test_extraction.py, `b20cee96a547` test_agent_eval_score.py.
After: `516412611008` extract.py (unchanged), `71baa4a5cb37` score.py,
`85394da11d94` test_extraction.py, `6dc4a2200853` test_agent_eval_score.py,
`4d0e9f1e8980` README.md. Tests: 521 passed. Both re-scores written;
`compare` and `field_check` numbers only. Send the screenshots; the PR's
tables are checked against them before Step 33.

## Step 32d -- the one failing test on dev

Step 32c: fingerprints matched; 1 failed, 520 passed; both re-scores
written; `compare` and `field_check` the same as before (the PR's numbers
stand). The failure does not happen locally, so its name and line are
needed:

```powershell
uv run pytest tests -q --tb=line 2>&1 | Select-String -Pattern "FAILED|^E |\.py:\d+"
```

Expected: one FAILED line with the test's name, and the file and line of
the failing assert. Send the screenshot (delete it afterwards if it shows
a note's words).

## Step 33 -- commit, pull request, Jira

```powershell
git add app/extraction/extract.py evals/agent_eval/score.py tests/test_extraction.py tests/test_agent_eval_score.py evals/README.md
git status --short
git commit -m "Prompt examples, scorer negation and word forms, U-04 null"
git push
git fetch
git log --oneline HEAD..origin/development
git log --oneline -3
```

Expected: the five files committed and pushed; `HEAD..origin/development`
prints nothing (if it prints commits, stop and send the screenshot). Then
open the PR from `feature/AIML-3346-field-values` into `development` with
the title and description below, post the Jira lines, and send the
screenshots. Delete the earlier screenshots that show values (the U-06
values from Step 32b).

**Title**

AIML-3346: must-capture field formats, part-by-part value scoring, key v1.6

**Description**

What changed

- `extract()` prompt: U-01 is "name | role | authority" (authority only when
  the rep says it; a job title is not buying authority), U-06 "competitor |
  objection", U-09 "action | owner | date" with the owner "rep" when the rep
  does it; U-04 and U-07 start with their category; several outcomes or next
  steps are all recorded, "; " between them; a bare "follow up" is not a next
  step; a quote the customer only asks for is not "quote created"; the U-04
  rule says null when nothing was ordered or quoted. The U-04 field
  description the model also sees (from the field sheet) still ends "or
  none"; postprocess turns "none" into null (tested), so the record is null
  either way. No example in the prompt, the scorer or the tests this PR
  touches (`test_agent_eval_score.py`, `test_extraction.py`) is a golden
  key value or a golden note's wording, beyond everyday words ("I will",
  "a quote for the") and the catalog's own labels.
- Scorer (`field_value_agrees`): the parts compared one by one; U-01's
  authority by its word (an added one not held against it; the role not
  read as one, and the key's name taken out only as a whole word), "GM" or
  "the GM" = "general manager"; U-04/U-07 category, then detail; every item
  of the key matched in U-04/U-09; a next step's action and an objection:
  every key word in the answer, or a shorter answer of two words or more,
  all the key's; filler dropped, a light stem for regular forms (-s, -es,
  -ies, -ing, -ed, a final e: "speeds" = "speed", "using" = "use"),
  "me"/"we" = "rep"; a negation on one side only fails; "back order" =
  "backorder"; a full stop is not part of a word.
- Answer key v1.6 (bucket `golden_v1.6`, with a manifest listing each edit):
  8 must-capture values the analysis found wrong in v1.5 -- HS-007's role,
  HL-003 and HS-015's owner, HL-010 and HS-009's category, HL-015 and
  MH-011's second outcome, HS-005's spelling. Field values only: no topic,
  event type or code moves.
- Agent baseline re-scored on v1.6 from its five saved runs: every number
  the same; only the key's checksum changes.
- README: key v1.6, and how field values are scored.

Results (golden set, 90 notes x 3 repeats, gemini-3.8-flash, thinking low,
key v1.6; `development` re-scored on the same key and scorer)

Value accuracy: of the values both the key and the answer fill, right /
scored, over the 3 repeats.

| field | this branch | development |
|---|---|---|
| U-01 contact | 174/192 = 90.6% | 150/173 = 86.7% |
| U-04 commercial outcome | 59/62 = 95.2% | 48/66 = 72.7% |
| U-06 objection / competitor | 10/14 = 71.4% | 13/18 = 72.2% |
| U-07 service issue | 33/39 = 84.6% | 24/39 = 61.5% |
| U-09 next step | 78/86 = 90.7% | 69/85 = 81.2% |

| metric (mean of 3 repeats) | this branch | development |
|---|---|---|
| event type | 92.2 | 91.1 |
| topic status | 98.7 | 99.5 |
| over-claimed | 1.0 | 0.0 |
| disposition | 96.4 | 95.2 |
| faithfulness | 88.5 | 90.7 |
| field recall P1 | 93.3 | 91.1 |
| invented fields | 1.3 | 1.6 |
| value accuracy P1 | 90.3 | 86.2 |
| cost per 1,000 notes | $4.13 | $3.60 |

Three drops against development: U-06 is 0.8 lower than development (71.4
against 72.2; causes below), faithfulness 2.2 lower, and cost 15% higher
(input tokens 2,836 -> 3,547: the field rules and their examples). Topic
status (-0.8) and over-claimed (one topic in 102) are within the runs'
spread.

Acceptance criteria

1. Every wrong or missed U-01/04/06/07/09 value of the last golden run has
   a cause: prompt format, scorer, key, or the model's own miss.
2. Each fix has a unit test (`test_extraction.py` for the prompt,
   `test_agent_eval_score.py` for the scorer); key corrections are in v1.6
   with a manifest; the agent baseline is re-scored on it.
3. The golden run above reports per-field value accuracy against
   `development`. U-06 is under 80% and slightly below development; its
   causes are below. Key fixes not made are listed below for AIML-3338.

U-06 under 80% and 0.8 below development (10 of 14; 4 wrong, 4 missed, 2
invented), by case:

- IS-014, 3 wrong: the key misspells a word of the objection; the model
  spells it right. With the key spelled right, U-06 is 13/14. Key fix for
  AIML-3338.
- IN-009, 3 missed: a one-line note that names a store. The old prompt's
  U-06 example was this note's own answer, and the model gave it; with that
  example gone it does not (the review's point, measured). The model's
  miss on a note this short.
- IS-001, 1 wrong and 1 missed: the model writes the price objection in its
  own words and leaves out the competitor. The model's.
- MH-002, 2 invented: the note states an objection the key leaves out; the
  model is right. Key fix for AIML-3338.
- On the run before the review fixes, U-06 was 13/15 on the same scorer
  (re-scored), so the change is the prompt's examples, not the scorer.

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
  an objection the key leaves out, IS-014 keeps the note's misspelling,
  TR-001's date is relative.
- U-01: on 7 notes the key gives an authority the model does not; not read
  value by value here.
- The word comparison is a light stem, not a full one: a verb with another
  root ("check back" for "follow up"), an irregular form ("sent" for
  "send"), and an "-ed" after "ee" ("agreed" for "agree", which cannot be
  told from "need") still fail; other regular forms outside the tested ones
  may too.
- U-04: the record cannot tell "nothing ordered" from "not stated" (null
  for both, as the key scores them); whether the CRM needs the difference
  is a product question.
- Faithfulness is judged by the same model and moves between runs (86.7 to
  90.0 over this run's repeats). On an earlier run of this branch the flags
  were read: most are the judge's (claims the note states); the rest are
  small summary overreaches, none about these fields. They go with the
  flagged summaries in AIML-3338.
- Golden wording was checked in the prompt, the scorer and the two test
  files this PR touches (every quoted string against every note and v1.6
  key value, plus 4-word runs); test files this PR does not touch were not
  checked.

**Jira (AIML-3346), two lines**

Done: review fixes (golden values and note wording out of the prompt, scorer and both test files; scorer negation, word-form and authority gaps closed); golden run against development: U-01/04/07/09 over 80%, U-06 71.4% (development 72.2%) with causes written (key spelling for AIML-3338); PR raised.
Next: review.
