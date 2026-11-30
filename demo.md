# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

The PR is open from `feature/AIML-3346-field-values` (commit 72144c4). The
reviewer's ten comments are fixed in the files below: scorer, tests, README,
a committed golden-wording check, and golden names replaced in older tests
and comments. The prompt the model sees is unchanged (same bytes), so no new
golden run: the two saved runs are re-scored, and the PR's numbers are
rewritten from that output.

Each step ends with a screenshot; wait for the check before the next one.
Every step runs on the branch, from this folder:

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git branch --show-current          # feature/AIML-3346-field-values
$dev = "extract-20261116-230453"; $new = "extract-20261127-163227"
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3346-field-values/sell-n-tell"
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
```

## Step 40 -- the review fixes: take the files, test, check, re-score both runs

```powershell
git status --short
git log --oneline -1
$files = "app/extraction/extract.py", "evals/agent_eval/score.py", "evals/README.md", "tests/test_agent_eval_score.py", "tests/test_extraction.py", "tests/test_adk_eval_metrics.py", "tests/test_prompt_rules.py", "tests/test_dataset_topup.py", "tests/test_extract_eval_runner.py", "evals/golden_wording.py", "tests/test_golden_wording.py"
$before = $files[0..8]; fp @before
foreach ($f in $files) { Invoke-WebRequest "$raw/$f" -OutFile $f -UseBasicParsing }
fp @files
uv run pytest tests -q | Select-Object -Last 1
uv run python -m evals.golden_wording | Select-Object -Last 1
uvx ruff@0.17.6 check evals/agent_eval/score.py evals/golden_wording.py tests/test_golden_wording.py --statistics
foreach ($r in $new, "$dev-v16") { uv run python -m evals.extract_eval.run --rescore "evals/runs/$r" | Select-String -Pattern "re-scoring|INVALID|written" }
uv run python -m evals.extract_eval.compare "evals/runs/$dev-v16" "evals/runs/$new"
uv run python C:/tmp/field_check.py $new | Select-String -Pattern "^== "
uv run python C:/tmp/field_check.py "$dev-v16" | Select-String -Pattern "^== "
```

Expected:

- `git status` shows only the untracked dataset scripts; the last commit is
  72144c4.
- Before the download: `516412611008` extract.py, `71baa4a5cb37` score.py,
  `4d0e9f1e8980` README.md, `6dc4a2200853` test_agent_eval_score.py,
  `85394da11d94` test_extraction.py, `8c7c8fe35010` test_adk_eval_metrics.py,
  `2086020ef24f` test_prompt_rules.py, `48eaeeff85ac` test_dataset_topup.py,
  `f33960f5d363` test_extract_eval_runner.py. If any differs, stop and send
  it.
- After: `6d4f1f211982` extract.py, `cd3ab83d571e` score.py, `dc42e53d3509`
  README.md, `4e25f11c1f0c` test_agent_eval_score.py, `bfba6ccbc9f9`
  test_extraction.py, `16a22d206d67` test_adk_eval_metrics.py,
  `ec7d23e94c8d` test_prompt_rules.py, `d8362f2d2169` test_dataset_topup.py,
  `9aec65ca64b7` test_extract_eval_runner.py, `ac8fe7018739`
  golden_wording.py, `c5dd3348b5dd` test_golden_wording.py.
- Tests: no failures; 21 more passed than the last run (542 if the same
  tests skip as before).
- `0 quoted strings are golden wording (29 files)`.
- ruff: no PLR0912 and no PLR2004 in score.py.
- Both re-scores written, no INVALID. Send `compare` and both `field_check`
  screenshots (numbers and ids only). U-04 and U-07 can move on both
  branches: a key that is only a category is now held to the answer's
  category. The PR's tables are rewritten from these numbers.

Do not commit yet.
