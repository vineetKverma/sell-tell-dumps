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

## What the review asked, and what changed

Ten comments on the PR, all reproduced locally and fixed (the full list,
each with its change and reply: `sell-n-tell/docs/review_3346_round1.md`):

1. Tests: one test per field, readable ids, the reviewer's 17 probe rows.
2. Stem: an ending stays when no vowel is left ("bring"); "back order"
   merged only where the category stands.
3. `_parts_agree`: a per-part table; the new ruff findings gone.
4. The golden-wording check committed (`evals/golden_wording.py` + a test);
   golden names left by earlier stories replaced in tests and comments.
5. A category-only U-04/U-07 key held to the answer's category; a pipeless
   U-01/U-09 key compared on the parts it has.
6. A test reads the real U-04 description ("or none" conflict shown); the
   brittle count assert replaced.
7. U-04 categories-or-null: README known limit, business question to AIML-3338.
8. README: the agent baseline is no evidence for the field scorer.
9. U-07 holds several items in the scorer.
10. An answer with any "|" read in parts, padded to the field's count.

Files: extract.py (two comments only; the prompt's bytes are unchanged),
score.py, README.md, golden_wording.py (new), and the tests
test_agent_eval_score.py, test_extraction.py, test_golden_wording.py (new),
test_adk_eval_metrics.py, test_prompt_rules.py, test_dataset_topup.py,
test_extract_eval_runner.py.

## Step 40a -- the branch is where the PR is

```powershell
git status --short
git log --oneline -1
$files = "app/extraction/extract.py", "evals/agent_eval/score.py", "evals/README.md", "tests/test_agent_eval_score.py", "tests/test_extraction.py", "tests/test_adk_eval_metrics.py", "tests/test_prompt_rules.py", "tests/test_dataset_topup.py", "tests/test_extract_eval_runner.py", "evals/golden_wording.py", "tests/test_golden_wording.py"
$before = $files[0..8]; fp @before
```

Expected: only the untracked dataset scripts; last commit 72144c4;
`516412611008` extract.py, `71baa4a5cb37` score.py, `4d0e9f1e8980`
README.md, `6dc4a2200853` test_agent_eval_score.py, `85394da11d94`
test_extraction.py, `8c7c8fe35010` test_adk_eval_metrics.py, `2086020ef24f`
test_prompt_rules.py, `48eaeeff85ac` test_dataset_topup.py, `f33960f5d363`
test_extract_eval_runner.py. If any differs, stop and send it.

## Step 40b -- take the files

```powershell
foreach ($f in $files) { Invoke-WebRequest "$raw/$f" -OutFile $f -UseBasicParsing }
fp @files
git status --short
```

Expected: `6d4f1f211982` extract.py, `cd3ab83d571e` score.py,
`dc42e53d3509` README.md, `4e25f11c1f0c` test_agent_eval_score.py,
`bfba6ccbc9f9` test_extraction.py, `16a22d206d67` test_adk_eval_metrics.py,
`ec7d23e94c8d` test_prompt_rules.py, `d8362f2d2169` test_dataset_topup.py,
`9aec65ca64b7` test_extract_eval_runner.py, `ac8fe7018739`
golden_wording.py, `c5dd3348b5dd` test_golden_wording.py. `git status`: the
nine files modified, the two new ones untracked.

## Step 40c -- tests (the wording check and ruff are done)

Done: `0 quoted strings are golden wording (25 files)`; ruff 6 findings in
score.py, all older than this story (7 before it), no PLR0912 or PLR2004.
Not done: pytest stopped with `1 error` before any test ran. The likely
cause is tests/test_dataset_topup.py, which 40b downloaded but which is not a
dev file (the module it imports is not on dev). Show the error, remove that
file, run the tests again:

```powershell
uv run pytest tests -q 2>&1 | Select-String -Pattern "^ERROR|Error" | Select-Object -First 3
Remove-Item tests/test_dataset_topup.py
git status --short
uv run pytest tests -q | Select-Object -Last 1
```

Expected: the error names tests/test_dataset_topup.py; after removing it,
`git status` shows the eight modified files and the untracked
golden_wording.py, test_golden_wording.py and dataset scripts (no
test_dataset_topup.py); tests: no failures, 21 more passed than the last
run (542 if the same tests skip as before). If the error names another
file, stop and send it.

## Step 40d -- re-score both runs (no model call)

```powershell
foreach ($r in $new, "$dev-v16") { uv run python -m evals.extract_eval.run --rescore "evals/runs/$r" | Select-String -Pattern "re-scoring|INVALID|written" }
uv run python -m evals.extract_eval.compare "evals/runs/$dev-v16" "evals/runs/$new"
uv run python C:/tmp/field_check.py $new | Select-String -Pattern "^== "
uv run python C:/tmp/field_check.py "$dev-v16" | Select-String -Pattern "^== "
```

Expected: both re-scores written, no INVALID. Send `compare` and both
`field_check` screenshots (numbers and ids only). U-04 and U-07 can move on
both branches (a category-only key is now held to the answer's category);
the PR's tables are rewritten from these numbers.

## Step 40e -- after the numbers are checked (later)

1. The PR description's two tables and drops updated from Step 40d (text
   given here then).
2. Commit and push on dev, when agreed: the eleven files, one commit.
3. Post the ten replies (in the review list), then wait for the reviewer's
   "verified" before resolving each thread.

Do not commit yet.
