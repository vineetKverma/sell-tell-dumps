# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

AIML-3152 is merged. AIML-3346 has its own branch from `development`.
Jeremy's quote answer is still pending; it only affects AIML-3338, so
nothing here waits on it.

## Done

- AIML-3152 merged into `development` (0018bf4, squash), build check
  green, Jira moved to Done.
- AIML-3346 analysis (Steps 11-15, 19): every one of the 144 field misses
  on extract-20261124-010326 has a cause; 19 U-01 values scored right drop a
  stated "orders"/"approves"; the bucket has golden_v1 to golden_v1.5.
- AIML-3362 created; Suresh told.
- Step 22: branch feature/AIML-3346-field-values from development
  (0018bf4); the four tracked files committed and pushed (604f849); the key
  script and its test untracked on dev; 472 passed, 1 xfailed.
- Step 23: Jira comment posted on AIML-3346.
- Step 24a: v1.6 made from v1.5 with the updated script (fingerprints
  matched, 472 passed, 1 xfailed): 8 values, sha256 1e05cca8019b...; four
  files in C:/tmp/golden_v1.6.
- Step 24b: no code outside extract() and the evals reads the fields or the
  field scorer on `development` (the confirmation work does not).
- Step 24c: v1.6 in the bucket (four files) and in evals/v1 (id
  `sellntell_golden_v1.6`); 472 passed, 1 xfailed; the C:/tmp copy deleted.
- Step 25: the five agent runs re-scored on v1.6 and the baseline
  exported; every number unchanged (full 85.1 / 92.0 / 7.8 / 83.6 / 77.3,
  quick 89.4 / 89.6 / 7.8 / 71.1 / 91.1); `golden_v1.json` modified, not
  committed.
- Step 26: both runs copied to `-v16` and re-scored on v1.6 (3 repeats
  each, no INVALID); field_check printed. verdict_changes stopped at its
  guard (a tool bug, fixed). Next: 26b.

## What is left, in order

Each step ends with a screenshot; wait for the check before the next one.

- Step 24: answer key v1.6 made from v1.5, uploaded, and put in place.
- Step 25: the agent baseline re-scored on v1.6 and exported (no model
  calls).
- Step 26: development's extract() run and the last AIML-3152 run
  re-scored on v1.6 with the new scorer; every value whose verdict changes
  is listed and checked.
- Step 27: one golden extract() run with the new prompt, compared with
  development field by field; the cause of every miss left.
- Step 28: the pull request (written once 27 is read).

Every step runs on the branch, from this folder:

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git branch --show-current          # feature/AIML-3346-field-values
```

## Step 24 -- answer key v1.6

### 24a -- make it from v1.5 (again: the script now makes 8 edits)

The audit before the upload found one more key value: HS-005's U-06 keeps
the note's misspelling ("prefered") and the model spells it right, so the
same objection never matched. The first v1.6 (7 edits, sha256 351219a7...)
was not uploaded; it is deleted and made again with the updated script.

```powershell
Remove-Item -Recurse C:/tmp/golden_v1.6
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3346-field-values/sell-n-tell"
foreach ($f in "evals/dataset/fix_field_values.py", "tests/test_dataset_fix_field_values.py") { Invoke-WebRequest "$raw/$f" -OutFile $f -UseBasicParsing }
fp evals/dataset/fix_field_values.py tests/test_dataset_fix_field_values.py
uv run pytest tests/ -q
Select-String -Path evals/v1/golden_v1.evalset.json -Pattern '"eval_set_id": "[^"]*"' | Select-Object -First 1 | ForEach-Object { $_.Matches[0].Value }
uv run python -m evals.dataset.fix_field_values evals/v1/golden_v1.evalset.json C:/tmp/golden_v1.6
Copy-Item evals/v1/universal_fields.csv, evals/v1/vertical_fields.csv C:/tmp/golden_v1.6/
Get-ChildItem C:/tmp/golden_v1.6 | Select-Object Name, Length
```

Expected:

- `fp` prints `829df971726b evals/dataset/fix_field_values.py` and
  `554470bb197b tests/test_dataset_fix_field_values.py`.
- Tests: 472 passed, 1 xfailed.
- The `eval_set_id` line prints `"eval_set_id": "sellntell_golden_v1.5"`. If it
  prints anything else, stop: fetch v1.5 first
  (`gcloud storage cp "gs://sellntell-eval-np/golden_v1.5/*" evals/v1/`).
- The script prints `written: ... (8 values: HS-007 U-01, HL-003 U-09,
  HS-015 U-09, HL-010 U-07, HS-009 U-07, HL-015 U-04, MH-011 U-04, HS-005
  U-06)` and a
  `sha256` line. If it prints `not applied:` instead, stop and send the
  screenshot (it lists ids only).
- `C:/tmp/golden_v1.6` holds four files: `golden_v1.evalset.json`,
  `golden_v1.6.manifest.json`, `universal_fields.csv`,
  `vertical_fields.csv` (the same layout as golden_v1.5 in the bucket).

Send a screenshot and wait.

### 24b -- first: who else reads the fields or the scorer

`development` has code this story's files were not checked against (the
confirmation classifier and its eval came with the pull). If any of it
reads the must-capture fields or the field scorer, the new formats reach it
too. This lists every file that does (paths only):

```powershell
Get-ChildItem -Recurse -Include *.py app, evals, scripts | Select-String -Pattern "field_value_agrees|value_agrees|from evals\.agent_eval\.score import|evals\.agent_eval import score|must_capture" -List | ForEach-Object { $_.Path.Replace((Get-Location).Path + '\', '') } | Sort-Object
```

Expected, exactly these (the `evals\dataset` ones are untracked here):

- `app\extraction\extract.py`
- `evals\adk_eval\metrics.py`
- `evals\agent_eval\baseline.py`, `cases.py`, `drive.py`, `run.py`,
  `score.py`
- `evals\dataset\export_adk.py`, `fix_contact_outcome.py`,
  `fix_field_values.py`, `fix_left_material.py`, `profile_source.py`
- `evals\extract_eval\run.py`

The `evals\dataset` lines may differ (that folder is not in git). Any other
file outside `evals\dataset` (for example under `app\voice_notes_agent` or
`evals\confirmation_eval`): stop and send the screenshot; it is read before
the key goes up. Send the screenshot either way.

### 24c -- upload it, then use it here

```powershell
gcloud storage cp "C:/tmp/golden_v1.6/*" gs://sellntell-eval-np/golden_v1.6/
gcloud storage ls gs://sellntell-eval-np/golden_v1.6/
Copy-Item C:/tmp/golden_v1.6/golden_v1.evalset.json, C:/tmp/golden_v1.6/golden_v1.6.manifest.json evals/v1/ -Force
Select-String -Path evals/v1/golden_v1.evalset.json -Pattern '"eval_set_id": "[^"]*"' | Select-Object -First 1 | ForEach-Object { $_.Matches[0].Value }
uv run pytest tests/ -q
Remove-Item -Recurse C:/tmp/golden_v1.6
```

Expected:

- The bucket lists the four files under `golden_v1.6/`.
- The id is now `sellntell_golden_v1.6`.
- Tests: 472 passed, 1 xfailed (the tests that read the key pass on v1.6
  too).
- The copy in C:/tmp is deleted: the key holds customer notes, and the
  bucket and evals/v1 are its only places.

Send a screenshot and wait.

## Step 25 -- the agent baseline on v1.6 (no model calls)

The committed baseline was made on v1.5; with v1.6 every agent run would
end INVALID. Its five runs are re-scored from their saved rows and the
baseline is exported again. The agent fills no must-capture fields and v1.6
changes only field values, so every number should stay what it was (full
85.1 / 92.0 / 7.8 / 83.6 / 77.3); only the key's checksum changes.

```powershell
uv run python -m evals.agent_eval.baseline show
$runs = (Get-Content evals/baselines/golden_v1.json -Raw | ConvertFrom-Json).source_run -split ", " | ForEach-Object { ($_ -split "/")[0] }
$runs
foreach ($r in $runs) { uv run python -m evals.agent_eval.run full --rescore "evals/runs/$r" | Select-String -Pattern "VERDICT|scoring:" }
uv run python -m evals.agent_eval.baseline export ($runs | ForEach-Object { "evals/runs/$_/rescore-full" }) --allow-noisy quick:disposition
uv run python -m evals.agent_eval.baseline show
git status --short
```

Expected:

- `$runs` prints five run names.
- Each re-score prints a `scoring:` line and a VERDICT line. `scoring: 0
  summaries to judge` is normal (the verdicts are saved with the run); a
  number above 0 means the judge model is called for those, which is fine
  on this machine.
- The export prints `written: ...golden_v1.json`.
- The second `baseline show` prints the same numbers as the first.
- `git status --short`: ` M evals/baselines/golden_v1.json` plus the three
  `??` items. Don't commit yet (Step 28).

Send a screenshot of both `baseline show` outputs and wait.

## Step 26 -- the two extract() runs re-scored on v1.6 (no model calls)

A re-score writes over the run's scores, so each run is copied first and
the copy is re-scored; the original keeps its v1.5 scores for the
comparison.

```powershell
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3346-field-values/tools"
foreach ($t in "verdict_changes.py", "field_check.py") { Invoke-WebRequest "$raw/$t" -OutFile "C:/tmp/$t" -UseBasicParsing; "$((Get-FileHash C:/tmp/$t).Hash.Substring(0,12)) $t" }
$dev = "extract-20261116-230453"; $last = "extract-20261124-010326"
foreach ($r in $dev, $last) { Copy-Item -Recurse "evals/runs/$r" "evals/runs/$r-v16"; uv run python -m evals.extract_eval.run --rescore "evals/runs/$r-v16" | Select-String -Pattern "re-scoring|INVALID|written" }
uv run python C:/tmp/verdict_changes.py "evals/runs/$dev" "evals/runs/$dev-v16"
uv run python C:/tmp/verdict_changes.py "evals/runs/$last" "evals/runs/$last-v16"
uv run python C:/tmp/field_check.py "$last-v16" "$dev-v16"
uv run python C:/tmp/field_check.py "$dev-v16"
```

Expected:

- The hashes: `1B876B4F554C verdict_changes.py`, `1EA7B95C53C3
  field_check.py`.
- Each re-score prints `re-scoring run 1/3` to `3/3` and no INVALID.
- `verdict_changes.py` lists, per field, the rows that changed verdict
  (ids and counts only). The expected kinds: format and scorer misses turn
  right (U-01, U-06, U-09; the eight corrected key values, HS-005's U-06
  among them), and on the last
  run the U-01 values that drop a stated "orders"/"approves" turn wrong
  (HL-005, HL-009, HS-011, IS-001, MH-010, TR-013, MH-002).
- `field_check.py` prints each field's right / missed / invented / wrong,
  the last run next to development's, then development's alone.

Send screenshots of all of it and wait. If a change is not one of the
expected kinds, the next command is the same tool with `--values` (screen
only, to read the values; never saved or sent anywhere).

### 26b -- verdict_changes again (the copies and re-scores are done)

The first `verdict_changes.py` stopped at its own guard on both runs: the
copy's name holds the original's, and the shorter name was stripped first,
leaving `-v16`. It now strips the longer name first.

```powershell
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3346-field-values/tools"
Invoke-WebRequest "$raw/verdict_changes.py" -OutFile C:/tmp/verdict_changes.py -UseBasicParsing; "$((Get-FileHash C:/tmp/verdict_changes.py).Hash.Substring(0,12))"
$dev = "extract-20261116-230453"; $last = "extract-20261124-010326"
uv run python C:/tmp/verdict_changes.py "evals/runs/$dev" "evals/runs/$dev-v16"
uv run python C:/tmp/verdict_changes.py "evals/runs/$last" "evals/runs/$last-v16"
```

Expected: the hash `1B876B4F554C`; each prints `before ..., after ...: 3
repeats`, then per field the rows that changed verdict (ids and counts
only). Send screenshots and wait.

## Step 27 -- one golden extract() run with the new prompt (model calls)

The same settings as AIML-3152's runs, on v1.6 with the new scorer:

```powershell
uv run python -m evals.extract_eval.run --model gemini-3.8-flash --thinking low --allow-labelling-model --dispositions
$new = (Get-ChildItem evals/runs -Directory -Filter "extract-*" | Where-Object { $_.Name -notlike "*-v16" } | Sort-Object Name | Select-Object -Last 1).Name
$new
Select-String -Path "evals/runs/$new/scorecard_golden.md" -Pattern "Disposition by|Cost:|^\| all|^\| event_type|^\| topic_status|^\| over_claimed|^\| disposition|^\| faithfulness|golden set differs|INVALID"
(Get-Content "evals/runs/$new/summary.json" -Raw | ConvertFrom-Json).sets.golden.value_accuracy
uv run python C:/tmp/field_check.py $new "$dev-v16"
```

Expected:

- No INVALID, and no "golden set differs" (the baseline is on v1.6 after
  Step 25).
- Event type, topic status and disposition about where AIML-3152 left them
  (disposition 28 of 28 by majority on its last run). A drop there means
  the field rules disturbed something else; send the screenshot and stop.
- `field_check.py` prints each field's counts on the new run, next to
  development's.

Send screenshots of all of it and wait. Then, for every field below 80%
right (the story's bar), the misses left get their cause in writing with
`field_causes.py` (ids and rule names only); `field_values.py` on screen
only if a row can't be decided without its values.

## Step 28 -- the pull request

Written once Step 27 is read. It will hold:

- First a fingerprint check of dev's `evals/README.md` against the version
  the edit is made on (as in Step 22), since others' work came with
  `development`.
- `evals/README.md`: the three places that name v1.5 move to v1.6 (the
  committed baseline, the 28 scored topics, the fetch command and the
  INVALID note); a short paragraph on how field values are scored (part by
  part, several items, "rep").
- The commit: `evals/baselines/golden_v1.json` (Step 25) and the README.
- The pull request title and description, with Step 26 and 27's numbers,
  and the known limits: the three notes with several next steps keep one;
  the story's AC2 says "inside v1.5", the key is v1.6 so the committed
  baseline keeps its key.
