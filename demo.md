# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

The PR is open from `feature/AIML-3346-field-values` (commit 72144c4). The
reviewer's ten comments are fixed in the files below: scorer, tests, README,
a committed golden-wording check, and golden names replaced in older tests
and comments. The prompt the model sees is unchanged (same bytes), so no new
golden run: the two saved runs are re-scored, and the PR's numbers are
rewritten from that output.

Steps 40a-40d are done on dev: files taken (fingerprints match), 542 passed,
no golden wording, ruff clean for this story, both runs re-scored, the 7 changed values and their shapes listed. tests/test_dataset_topup.py is
not a dev file: never commit it.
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

## Step 41 -- two scorer rules adjusted: take the files, test, re-score, check the flips

40f gave each changed value's shape. Four verdicts were right (HL-004,
MH-014, MH-011: two contacts, the key's first; IN-001: U-07 items). Two
were scorer gaps, now fixed: MH-004 (name and role before one "|", read as
a wrong role) -- an answer with an unexpected "|" count now agrees if either
reading (in parts or whole) does; HL-010 ("back order" inside an item) --
"back order" is one word except after a verb that goes with "back". Three
files change; the link names the commit, so no cached copy.

```powershell
$rawc = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/89e34e9235f3b5407379377003771885ae5d49e6/sell-n-tell"
$f41 = "evals/agent_eval/score.py", "evals/README.md", "tests/test_agent_eval_score.py"
foreach ($f in $f41) { Invoke-WebRequest "$rawc/$f" -OutFile $f -UseBasicParsing }
fp @f41
uv run pytest tests -q | Select-Object -Last 1
uv run python -m evals.golden_wording | Select-Object -Last 1
foreach ($r in $new, "$dev-v16") { uv run python -m evals.extract_eval.run --rescore "evals/runs/$r" | Select-String -Pattern "re-scoring|INVALID|written" }
uv run python -m evals.extract_eval.compare "evals/runs/$dev-v16" "evals/runs/$new"
uv run python C:/tmp/field_check.py $new | Select-String -Pattern "^== "
uv run python C:/tmp/field_check.py "$dev-v16" | Select-String -Pattern "^== "
uv run python C:/tmp/field_flips.py "evals/runs/$new" "evals/runs/$dev-v16" --why
```

Expected:

- `6bc0486c59eb` score.py, `74790594a041` README.md, `94832bba5011`
  test_agent_eval_score.py.
- Tests: 549 passed, 1 xfailed (7 new rows). `0 quoted strings are golden
  wording`.
- Both re-scores written, no INVALID; `compare` rows as in 40d.
- field_check: branch as in 40d (U-01 right 176, U-07 right 34);
  development U-01 right 151, U-07 right 24 (MH-004 and HL-010 back to
  right); U-04, U-06, U-09 unchanged.
- field_flips (against 72144c4): branch the same 3 lines; development only
  MH-011 r1 wrong -> right. Send the screenshots.

## Step 42 -- after the numbers are checked (later)

1. The PR description's two tables and drops updated from Step 40d (text
   given here then).
2. Commit and push on dev, when agreed: the eleven files, one commit.
3. Post the ten replies (in the review list), then wait for the reviewer's
   "verified" before resolving each thread.

Do not commit yet.
