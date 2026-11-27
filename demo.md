# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

Commits 51100de and 51a4ceb are pushed; `development` has not moved. The
reviewer's points are fixed locally (golden examples out of the prompt and
tests, scorer gaps closed, U-04 "none" rule): Step 31 takes the files,
Step 32 runs the golden set again and re-scores development. Then the PR
text gets the new numbers, and the PR is opened. Jeremy's open quote
question only affects AIML-3338.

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

## Step 31 -- take the review fixes, run the tests

```powershell
git status --short
fp app/extraction/extract.py evals/agent_eval/score.py tests/test_extraction.py tests/test_agent_eval_score.py evals/README.md
foreach ($f in "app/extraction/extract.py", "evals/agent_eval/score.py", "tests/test_extraction.py", "tests/test_agent_eval_score.py", "evals/README.md") { Invoke-WebRequest "$raw/$f" -OutFile $f -UseBasicParsing }
fp app/extraction/extract.py evals/agent_eval/score.py tests/test_extraction.py tests/test_agent_eval_score.py evals/README.md
uv run pytest tests -q | Select-Object -Last 1
```

Expected: `git status` shows no tracked file changed. Before the download:
`78eac4848ab4` extract.py, `7387c17806cb` score.py, `79fb66939058`
test_extraction.py, `b5f8690ea070` test_agent_eval_score.py, `5ef91c543be5`
README.md (if one differs, stop and send the screenshot). After:
`516412611008`, `728b2cb440fe`, `1304bc063ed9`, `b20cee96a547`,
`4d0e9f1e8980`. Tests: 512 passed.

## Step 32 -- golden run on the final prompt, development re-scored

```powershell
uv run python -m evals.extract_eval.run --model gemini-3.8-flash --thinking low --allow-labelling-model --dispositions
$new = (Get-ChildItem evals/runs -Directory -Filter "extract-*" | Where-Object Name -notlike "*-v16" | Sort-Object Name | Select-Object -Last 1).Name; $new
uv run python -m evals.extract_eval.run --rescore "evals/runs/$dev-v16" | Select-String -Pattern "re-scoring|INVALID|written"
uv run python -m evals.extract_eval.compare "evals/runs/$dev-v16" "evals/runs/$new"
uv run python C:/tmp/field_check.py $new "$dev-v16" | Select-String -Pattern "^== "
```

About an hour for the run. Expected: `$new` is today's run; the re-score
writes development's copy; `compare` prints two rows (development, then
the new run): numbers only, including faithfulness and cost; `field_check`
prints one `==` line per field for each run (counts only). Send the
screenshots; the PR's table and notes are written from them.

## Step 32b -- why U-06 fell to 10 of 14

Step 32 (run extract-20261127-163227): U-06 10 right, 4 wrong (71.4%), under
80%; every other field over 80%. This step tells the scorer's change from
the prompt's: the previous run (old prompt) is copied and re-scored on the
new scorer, so its U-06 can be set beside this one.

```powershell
$new = "extract-20261127-163227"; $prev = "extract-20261126-185411"
Copy-Item -Recurse "evals/runs/$prev" "evals/runs/$prev-s2"
uv run python -m evals.extract_eval.run --rescore "evals/runs/$prev-s2" | Select-String -Pattern "re-scoring|INVALID|written"
uv run python C:/tmp/field_check.py "$prev-s2" | Select-String -Pattern "^== "
uv run python C:/tmp/field_check.py "$dev-v16" | Select-String -Pattern "^== "
uv run python C:/tmp/field_check.py $new "$prev-s2" --fields U-06
```

Expected: the copy re-scored; one `==` line per field for the previous run
on the new scorer and for development; then U-06's misses by case id and
class (no values). Send the screenshots. Then, for the screen only:

```powershell
uv run python C:/tmp/field_values.py $new | Select-String -Pattern " U-06$" -Context 0,4
```

This prints U-06's key and model values: read, screenshot, then delete the
screenshot.

**Good to raise the PR when all of these hold** (checked from the
screenshots before Step 33):

1. Step 31: the five fingerprints match and 512 passed.
2. Step 32: the run is not INVALID, with 0 errors and the v1.6 key on both
   rows of `compare`.
3. Every field's value accuracy is 80% or more on the new run.
4. Event type, topic status, over-claimed and disposition hold against
   development. Any drop in faithfulness, invented fields or cost is
   written in the PR with its size.
5. The PR text has no "TO FILL" left.

If one fails, we read the cause first; the PR waits.

## Step 33 -- commit, pull request, Jira (after Step 32's numbers)

The PR text below is updated with Step 32's numbers before this step.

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
prints nothing. Then open the PR into `development` with the title and
description below, post the Jira lines and the reviewer replies, and send
the screenshots.

**Title**

AIML-3346: must-capture field formats, part-by-part value scoring, key v1.6

**Description**

What changed

- `extract()` prompt: U-01 is "name | role | authority" (authority only when
  the rep says it; a job title is not buying authority), U-06 "competitor |
  objection", U-09 "action | owner | date" with the owner "rep" when the rep
  does it; U-04 and U-07 start with their category; several outcomes or next
  steps are all recorded, "; " between them; a bare "follow up" is not a next
  step; a quote the customer only asks for is not "quote created"; U-04 is
  null when nothing was ordered (postprocess drops "none"). No example in
  the prompt is a golden key value or a golden note's wording (beyond
  everyday words such as "I will").
- Scorer (`field_value_agrees`): the parts compared one by one; U-01's
  authority by its word (an added one not held against it; the role not
  read as one), "GM" = "general manager"; U-04/U-07 category, then detail;
  every item of the key matched in U-04/U-09; a next step's action and an
  objection: every key word in the answer, or a shorter answer of two words
  or more, all the key's; filler dropped, regular word forms the same,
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

Results (golden set, 90 notes x 3 repeats, gemini-3.8-flash, thinking low;
`development` re-scored on the same key and scorer)

TO FILL FROM STEP 32: per field "right / scored = %" for this branch and
development (field_check); then one table from `compare` with both rows:
event type, topic status, over-claimed, disposition, faithfulness, field
recall P1, invented, value accuracy P1, cost per 1,000 notes -- each
against development, a drop said as a drop.

Value accuracy: of the values both the key and the answer fill, the share
scored right, over the 3 repeats.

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
- The word comparison is light: a verb with another root ("check back" for
  "follow up") or an irregular form ("sent" for "send") still fails.
- U-04: the record cannot tell "nothing ordered" from "not stated" (null
  for both, as the key scores them); whether the CRM needs the difference
  is a product question.
- Faithfulness is judged by the same model and moves between runs. TO FILL
  FROM STEP 32: this run against development. On the previous run the flags
  were read: most are the judge's (claims the note states); the rest are
  small summary overreaches, none about these fields. They go with the
  flagged summaries in AIML-3338.
- An older test fixture (test_extraction.py) still quotes a note; a cleanup
  for later.

**Jira (AIML-3346), two lines**

Done: review fixes (prompt examples from the golden set replaced, scorer negation/one-word/stem/authority gaps closed, U-04 null rule); golden run made again and development re-scored.
Next: PR numbers updated from the run, PR opened for review.
