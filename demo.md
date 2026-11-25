# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

AIML-3152 is approved; it merges once the build check is back (Step 10).
AIML-3346 starts now on its own branch, made from the AIML-3152 branch (the
same code that merges). Nothing is committed on it until AIML-3152 has
merged; then it moves onto `development` (Step 22 says how).

## Done

- AIML-3152: Suresh approved. Jeremy's quote question (Step 16) sent; his
  answer only affects AIML-3338.
- AIML-3346 analysis (Steps 11-15, 19): every one of the 144 field misses
  on extract-20261124-010326 has a cause; 19 U-01 values scored right drop a
  stated "orders"/"approves"; the bucket has golden_v1 to golden_v1.5.
- AIML-3362 created (return the must-capture fields to the caller).

## Step 10 -- merge AIML-3152 (once the build check is back)

1. Resolve each of Suresh's comment threads on the pull request.
2. Click Merge, choose "Squash", and use this commit message:

```text
AIML-3152: evidence by sentence number, the business rules in extract() and the agent's quote rule, answer key v1.5
```

3. In Jira, move AIML-3152 to Done.

Send a screenshot of the merged pull request.

## Step 21 -- tell Suresh about AIML-3362 (Teams), if not sent yet

```text
Created AIML-3362 for it: a return_fields query parameter on POST /api/sessions, false by default; when true, the must-capture fields go back to the caller with the record. It needs extract() in the live flow (AIML-3116) first.
```

## Step 22 -- AIML-3346: the branch, six files, the tests

What changes (six files):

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
  values the analysis found wrong in the key; run in a later step).
- Three test files.

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git status --short
git branch --show-current
git checkout -b feature/AIML-3346-field-values
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3346-field-values/sell-n-tell"
$files = "app/extraction/extract.py", "evals/agent_eval/score.py", "evals/dataset/fix_field_values.py", "tests/test_agent_eval_score.py", "tests/test_extraction.py", "tests/test_dataset_fix_field_values.py"
foreach ($f in $files) { Invoke-WebRequest "$raw/$f" -OutFile $f -UseBasicParsing }
fp @files
uv run pytest tests/ -q
git status --short
```

Check before running the rest:

- The first `git status --short` shows only the two untracked items it
  showed before. `git branch --show-current` prints
  `feature/AIML-3152-extract-followup`.

Expected:

- `fp` prints:
  - `606b26433566 app/extraction/extract.py`
  - `3c9639d01ecf evals/agent_eval/score.py`
  - `f1b503eb5413 evals/dataset/fix_field_values.py`
  - `bceb4f272156 tests/test_agent_eval_score.py`
  - `79fb66939058 tests/test_extraction.py`
  - `7fc744892308 tests/test_dataset_fix_field_values.py`
- Tests: 472 passed, 1 xfailed (426 before, plus 46 new). If the watchdog
  timing test fails once, run again.
- The last `git status --short`: the five changed files (` M`), the new
  ones (`??`: fix_field_values.py and test_dataset_fix_field_values.py),
  plus the two untracked items.

Don't commit. After AIML-3152 merges, the branch is made again from
`development` with these files carried over (a later step).

Send a screenshot of the output and wait.

## After Step 22 (written one at a time, after each output)

- Key v1.6: run the script on golden_v1.5, check its output, upload it to
  `gs://sellntell-eval-np/golden_v1.6/`.
- Re-score from saved rows (no model calls), all on v1.6 with the new
  scorer: development's extract run (extract-20261116-230453), the last
  AIML-3152 run (extract-20261124-010326), and the five agent baseline runs
  (then the baseline is exported again).
- One golden run of extract() with the new prompt, compared with
  development's run, field by field.
