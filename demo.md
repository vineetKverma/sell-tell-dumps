# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

Key v1.6 is in the bucket and in evals/v1; the agent baseline is re-scored
on it (numbers unchanged, `golden_v1.json` modified, not committed); both
extract() runs are re-scored as `-v16` copies, every changed verdict read;
scorer fixes (score.py and its test downloaded, 492 passed, not
committed); one golden run with the new prompt, re-scored. Jeremy's quote
answer only affects AIML-3338.

Each step ends with a screenshot; wait for the check before the next one.
Every step runs on the branch, from this folder:

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git branch --show-current          # feature/AIML-3346-field-values
$dev = "extract-20261116-230453"; $last = "extract-20261124-010326"
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3346-field-values/sell-n-tell"
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
```

## Step 28a -- the README, and the numbers for the pull request

Step 27 is read: U-09 78 right of 85 (91.8%), every field over 80%, P1
value accuracy 89.0. The README names the key v1.6 and says how field
values are scored. Check dev's README is the version it was edited from,
then take it:

```powershell
$new = "extract-20261126-181651"
fp evals/README.md
```

Expected `830f9c76a34c evals/README.md`. Anything else: stop, someone
changed it on `development`; send the screenshot. If it matches:

```powershell
Invoke-WebRequest "$raw/evals/README.md" -OutFile evals/README.md -UseBasicParsing
fp evals/README.md
uv run python C:/tmp/field_check.py "$dev-v16" | Select-String -Pattern "^== "
Select-String -Path "evals/runs/$new/scorecard_golden.md" -Pattern "Disposition by|Cost:|^\| all|^\| event_type|^\| topic_status|^\| over_claimed|^\| disposition|^\| faithfulness|^\| field_|^\| P1"
git status --short
```

Expected:

- `5ef91c543be5 evals/README.md`.
- Development's five `==` lines (re-scored with the same scorer).
- The scorecard lines of the golden run.
- `git status --short`: ` M evals/README.md`, ` M evals/agent_eval/score.py`,
  ` M evals/baselines/golden_v1.json`, ` M tests/test_agent_eval_score.py`,
  plus the three `??` items. Don't commit yet.

Send the screenshot and wait. The commit, the pull request text and the
Jira line follow.

