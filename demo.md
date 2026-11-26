# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

Commit 51100de (scorer, baseline on v1.6, README) is pushed on
`feature/AIML-3346-field-values`; `development` has not moved. The pull
request is not raised yet: the check before it found first names from the
golden notes in lines this story added (two prompt examples, the scorer
tests). They are replaced with names in no note, so the prompt changes by
two names and the golden run is made again on it. Jeremy's open quote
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

## Step 29 -- names out of the prompt and tests, one more golden run

```powershell
fp app/extraction/extract.py tests/test_agent_eval_score.py
```

Expected `606b26433566 app/extraction/extract.py`, `d7476dc3fafc
tests/test_agent_eval_score.py`. Anything else: stop and send the
screenshot. If both match:

```powershell
foreach ($f in "app/extraction/extract.py", "tests/test_agent_eval_score.py") { Invoke-WebRequest "$raw/$f" -OutFile $f -UseBasicParsing }
fp app/extraction/extract.py tests/test_agent_eval_score.py
uv run pytest tests/ -q
git diff --stat
uv run python -m evals.extract_eval.run --model gemini-3.8-flash --thinking low --allow-labelling-model --dispositions
$new2 = (Get-ChildItem evals/runs -Directory -Filter "extract-*" | Where-Object { $_.Name -notlike "*-v16" } | Sort-Object Name | Select-Object -Last 1).Name
$new2
Select-String -Path "evals/runs/$new2/scorecard_golden.md" -Pattern "Disposition by|Cost:|^\| all|^\| event_type|^\| topic_status|^\| over_claimed|^\| disposition|^\| faithfulness|^\| field_|golden set differs|INVALID"
(Get-Content "evals/runs/$new2/summary.json" -Raw | ConvertFrom-Json).sets.golden.value_accuracy
uv run python C:/tmp/field_check.py $new2 "$dev-v16" | Select-String -Pattern "^== "
```

Expected:

- `fp` after the download: `78eac4848ab4 app/extraction/extract.py`,
  `b5f8690ea070 tests/test_agent_eval_score.py`.
- Tests: 492 passed, 1 xfailed.
- `git diff --stat`: these two files only (4 lines in extract.py: three
  names in two examples).
- The run: no INVALID, no "golden set differs"; numbers near the last run
  (U-01 88.0, U-04 95.3, U-06 88.9, U-07 84.6, U-09 91.8; P1 89.0). A field
  under 80% or a headline drop: stop and send the screenshot.

Send screenshots of all of it and wait. Don't commit yet; the pull request
text follows with this run's numbers.
