# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

AIML-3152 is merged. AIML-3346 now gets its own branch from `development`.
Jeremy's quote answer is still pending; it only affects AIML-3338, so
nothing here waits on it.

## Done

- AIML-3152 merged into `development` (0018bf4, squash), build check
  green, Jira moved to Done.
- AIML-3346 analysis (Steps 11-15, 19): every one of the 144 field misses
  on extract-20261124-010326 has a cause; 19 U-01 values scored right drop a
  stated "orders"/"approves"; the bucket has golden_v1 to golden_v1.5.
- AIML-3362 created; Suresh told.

## Step 22 -- the branch, six files, the tests, the commit

What changes:

- `app/extraction/extract.py`: the prompt gives each field its format.
  - U-01 "name | role | authority": the contact is the person the rep came
    for, even when not reached; authority only when said.
  - U-06 "competitor | objection".
  - U-04 is one of its categories or "none"; a quote the customer only asks
    for is not "quote created".
  - U-09: the owner is "rep" when the rep does the step; a bare "follow up"
    is not a next step.
  - When the note has several outcomes or next steps, all are recorded,
    "; " between them.
- `evals/agent_eval/score.py`: U-01, U-06 and U-09 are compared part by
  part, so a part the key has can't be dropped. U-04 and U-09 can hold
  several items.
- `evals/dataset/fix_field_values.py`: answer key v1.5 -> v1.6 (seven
  values the analysis found wrong in the key; run in Step 24). Like the
  other dataset scripts it stays untracked, with its test.
- Tests: `tests/test_agent_eval_score.py`, `tests/test_extraction.py`
  (committed), `tests/test_dataset_fix_field_values.py` (untracked).

### 22a -- the branch and the files

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git status --short
git checkout development
git pull
git log --oneline -1
git checkout -b feature/AIML-3346-field-values
git branch --show-current
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
fp app/extraction/extract.py evals/agent_eval/score.py tests/test_agent_eval_score.py tests/test_extraction.py
```

STOP here and check: this `fp` must print the versions our changes were
made on:

- `0658fa43a22c app/extraction/extract.py`
- `c98de1ff9f72 evals/agent_eval/score.py`
- `9d334aa61ab4 tests/test_agent_eval_score.py`
- `3de321722b68 tests/test_extraction.py`

If any differs, someone else changed that file on `development`:
downloading would undo their change. Send a screenshot and don't run the
rest. If all four match:

```powershell
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3346-field-values/sell-n-tell"
$files = "app/extraction/extract.py", "evals/agent_eval/score.py", "evals/dataset/fix_field_values.py", "tests/test_agent_eval_score.py", "tests/test_extraction.py", "tests/test_dataset_fix_field_values.py"
foreach ($f in $files) { Invoke-WebRequest "$raw/$f" -OutFile $f -UseBasicParsing }
fp @files
uv run pytest tests/ -q
git status --short
```

Expected:

- The first `git status --short`: only `?? evals/dataset/` and
  `?? tests/test_dataset_fix_left_material.py`.
- `git log --oneline -1`: the AIML-3152 squash commit (0018bf4,
  "AIML-3152: evidence by sentence number, ...").
- `git branch --show-current`: `feature/AIML-3346-field-values`.
- `fp` prints:
  - `606b26433566 app/extraction/extract.py`
  - `3c9639d01ecf evals/agent_eval/score.py`
  - `f1b503eb5413 evals/dataset/fix_field_values.py`
  - `bceb4f272156 tests/test_agent_eval_score.py`
  - `79fb66939058 tests/test_extraction.py`
  - `7fc744892308 tests/test_dataset_fix_field_values.py`
- Tests: 472 passed, 1 xfailed (426 before, plus 46 new). If the watchdog
  timing test fails once, run again.
- The last `git status --short`: four ` M` (extract.py, score.py,
  test_agent_eval_score.py, test_extraction.py) and three `??`
  (`evals/dataset/`, test_dataset_fix_left_material.py,
  test_dataset_fix_field_values.py).

### 22b -- the commit and push (only if all of 22a matches)

```powershell
git add app/extraction/extract.py evals/agent_eval/score.py tests/test_agent_eval_score.py tests/test_extraction.py
git commit -m "AIML-3346: field formats in extract()'s prompt, part-by-part field scoring"
git push -u origin feature/AIML-3346-field-values
git log --oneline -2
git status --short
```

Expected: the push creates the branch on Bitbucket; `git status --short`
shows only the three `??` items.

Don't open a pull request yet: it comes after the runs (Steps 24-26).

Send a screenshot of 22a and 22b.

## Step 23 -- the Jira update on AIML-3346 (a comment)

Paste this as a comment on AIML-3346:

```text
Progress so far

Analysis (done): every must-capture miss of the last AIML-3152 extract() run (U-01, U-04, U-06, U-07, U-09; 144 misses over 3 repeats) was read against its note and given a cause:
- 70 the same information, missed only because of format or the scorer (no format in the prompt for U-01/U-06; U-01 written with commas, "not stated" in a slot; the rep's "me" against "rep")
- 39 the model (a contact or next step missed, a quote request taken for a quote created, work in progress taken for a next step)
- 13 the answer key (a wrong role, values not in the category format, an owner left empty)
- 16 a business question, answered from the business field sheet (the contact is the person the rep came for, even when not reached; several next steps are all recorded)
- 3 the key's labelling rules and extract()'s prompt disagreed ("Will follow up" alone is not a next step)
- 3 the note reads both ways
Also: 19 U-01 values the scorer counted right drop a stated "orders"/"approves"; a part-by-part scorer counts them wrong (126 of 192 right, not 145).

Code (branch feature/AIML-3346-field-values):
- extract()'s prompt gives each field its format: U-01 "name | role | authority" (authority only when stated; a job title is not authority), U-06 "competitor | objection", U-09 "action | owner | date" with the owner "rep" when the rep does it; U-04 is a category or "none" (a quote the customer only asks for is not "quote created"); several outcomes or next steps are all recorded.
- The scorer compares U-01, U-06 and U-09 part by part, so a dropped part is a miss; U-04 and U-09 can hold several items. Each rule has a test that a different value still fails.
- Answer key v1.6: seven key values corrected (script on golden_v1.5).

Next:
- Answer key v1.6 into gs://sellntell-eval-np/golden_v1.6/.
- Re-score from the saved runs, no model calls: development's extract() run, the last AIML-3152 run, and the five agent baseline runs (baseline exported again on v1.6).
- One golden extract() run with the new prompt, compared with development's field by field.

Known limit: three notes state more than one next step; the key keeps the one it has, so the other steps are not checked on those notes.
```

Send a screenshot of the posted comment.

## After Step 23 (written one at a time, after each output)

- Step 24: key v1.6: run the script on golden_v1.5, check its output, upload
  it to `gs://sellntell-eval-np/golden_v1.6/`.
- Step 25: re-score from saved rows (no model calls), all on v1.6 with the
  new scorer: development's extract run (extract-20261116-230453), the last
  AIML-3152 run (extract-20261124-010326), and the five agent baseline runs
  (then the baseline is exported again).
- Step 26: one golden run of extract() with the new prompt, compared with
  development's run, field by field.
