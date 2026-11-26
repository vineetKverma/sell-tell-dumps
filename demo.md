# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

Key v1.6 is in the bucket and in evals/v1; the agent baseline is re-scored
on it (numbers unchanged, `golden_v1.json` modified, not committed); both
extract() runs are re-scored as `-v16` copies, every changed verdict read;
two scorer fixes (score.py and its test downloaded, 482 passed, not
committed); one golden run with the new prompt done. Jeremy's quote answer only affects AIML-3338.

Each step ends with a screenshot; wait for the check before the next one.
Every step runs on the branch, from this folder:

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git branch --show-current          # feature/AIML-3346-field-values
$dev = "extract-20261116-230453"; $last = "extract-20261124-010326"
```

## Step 27d -- the U-09 scorer fix, then the runs re-scored (no model calls)

The values read in 27c: 11 of U-09's 28 misses were the same next step
scored wrong -- the key's "let me know" against the model's "let rep know"
(the owner rule has the model write "rep"), and a verb in another form
("sending"/"send", "putting"/"put"). Fixed in `evals/agent_eval/score.py`
with 12 new test cases; a full stop at the end of a word no longer counts
either. The golden run and development's copy are re-scored.

```powershell
$new = "extract-20261126-181651"
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3346-field-values/sell-n-tell"
foreach ($f in "evals/agent_eval/score.py", "tests/test_agent_eval_score.py") { Invoke-WebRequest "$raw/$f" -OutFile $f -UseBasicParsing }
fp evals/agent_eval/score.py tests/test_agent_eval_score.py
uv run pytest tests/ -q
foreach ($r in $new, "$dev-v16") { uv run python -m evals.extract_eval.run --rescore "evals/runs/$r" | Select-String -Pattern "re-scoring|INVALID|written" }
(Get-Content "evals/runs/$new/summary.json" -Raw | ConvertFrom-Json).sets.golden.value_accuracy
uv run python C:/tmp/field_check.py $new "$dev-v16" | Select-String -Pattern "^== "
```

Expected:

- `fp`: `7387c17806cb evals/agent_eval/score.py`, `d7476dc3fafc
  tests/test_agent_eval_score.py`.
- Tests: 492 passed, 1 xfailed.
- Each re-score prints `re-scoring run 1/3` to `3/3` and no INVALID.
- `field_check` prints one `==` line per field; U-09 about right 78, wrong
  7 (was 67 / 18). The other fields as before or a row or two better (the
  full stop).

Send the screenshot and wait.

## Step 28 -- the pull request

Written once Step 27 is read. It will hold:

- First a fingerprint check of dev's `evals/README.md` against the version
  the edit is made on, since others' work came with `development`.
- `evals/README.md`: the places that name v1.5 move to v1.6 (the committed
  baseline, the 28 scored topics, the fetch command and the INVALID note);
  a short paragraph on how field values are scored (part by part, several
  items, "rep").
- The commit: `evals/baselines/golden_v1.json` and the README.
- The pull request title and description, with the re-score and golden run
  numbers, and the known limits: the three notes with several next steps
  keep one; the story's AC2 says "inside v1.5", the key is v1.6 so the
  committed baseline keeps its key.
