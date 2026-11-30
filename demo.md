# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

The PR is open from `feature/AIML-3346-field-values`; the review fixes are
committed and pushed on dev (47b8ac8, 12 files). Review
round 1's ten comments and the internal rounds' findings are fixed. The extract() prompt's bytes are unchanged, so no new
golden run: the saved runs are re-scored. tests/test_dataset_topup.py is not
a dev file: never commit it. Both rounds, each finding with its change and
reply: `sell-n-tell/docs/review_3346_round1.md` (local).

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
   not merged after a verb that goes with "back".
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
10. Right "|" count read in parts, none read whole, any other count either
    way.

Round 2 (the reviewer's probes of round 1's rules): an off "|" count can no
longer let U-01 claim an authority the key's "unknown" rules out; the
category is the known one an answer starts with, compared exactly; a
negation fails only when it negates a key word; a negated authority is not
said, "ordering" is; "us" is not the rep acting; "add"/"off" kept; the
wording check reads the agent prompt, single quotes and every line (it
found and replaced one golden name in the confirmation prompt); the PR's
U-06 line fixed.

Round 3 (the probes of round 2's rules): contacts in one answer read one by
one; "add"/"adding" agree again; the rep as owner named alone; "not
interested" = "no interest"; more negations ("unable", "neither ... nor",
"never, ever"); categories however joined or plural, a "no" answer is none,
a detail keeps its numbers; the wording check reads names in Title Case,
capitals and with "'s". Then (Step 45) a key that lists categories with
commas is read as items.

Files for the PR (12): extract.py (two comments only), score.py, README.md,
golden_wording.py (new), confirmation.py (one example name),
confirmation_eval_cases.json (the same name), and the tests
test_agent_eval_score.py, test_extraction.py, test_golden_wording.py (new),
test_adk_eval_metrics.py, test_prompt_rules.py, test_extract_eval_runner.py.

## Step 49 -- a category's -ed / -ing forms (internal review), re-score, commit

Step 48 found 4 of development's wrong U-07 values holding an inflected
category (HL-004 r1-r3 "backordered", HS-001 r2 "mispicked"), each right
if read; none on U-04, none on the branch, no "no," answers. So the scorer
now reads a category's -ed / -ing forms in free wording ("faucets
backordered", "door damaged"); an answer that starts with one is still no
category ("damaged door on backorder" holds "backorder"). Reworded
categories ("placed an order", "created a quote": 0 in both runs) are a
README limit.

### 49a -- take the files, test, re-score

```powershell
$rawc = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/b0f2069bec6029e744df9fea1f270f0aea10d27f"
$f49 = "evals/agent_eval/score.py", "evals/README.md", "tests/test_agent_eval_score.py"
fp @f49
foreach ($f in $f49) { Invoke-WebRequest "$rawc/sell-n-tell/$f" -OutFile $f -UseBasicParsing }
fp @f49
uv run pytest tests -q | Select-Object -Last 1
uv run python -m evals.golden_wording | Select-Object -Last 1
foreach ($r in $new, "$dev-v16") { uv run python -m evals.extract_eval.run --rescore "evals/runs/$r" | Select-String -Pattern "INVALID|written" }
uv run python C:/tmp/field_check.py $new | Select-String -Pattern "^== "
uv run python C:/tmp/field_check.py "$dev-v16" | Select-String -Pattern "^== "
uv run python C:/tmp/field_flips.py "evals/runs/$new" "evals/runs/$dev-v16" --why
uv run python C:/tmp/inflect_count.py "evals/runs/$dev-v16" "evals/runs/$new"
```

Expected:

- Before (the dev commit): `dd0c3a8fd7b6` score.py, `2f545a174345`
  README.md, `c489954c0761` test_agent_eval_score.py. After:
  `010946d22e51` score.py, `38ea3a0bc7d2` README.md, `79744e433d9e`
  test_agent_eval_score.py.
- Tests: 641 passed, 1 xfailed (8 new rows). `0 lines hold golden
  wording (42 files)`. Both re-scores written, no INVALID.
- field_check: branch as before (U-01 176/16, U-04 59/3, U-06 10/4, U-07
  36/3, U-09 78/8); development U-07 32 right, 7 wrong, the rest as before
  (U-01 150/23, U-04 47/19, U-06 13/5, U-09 69/16).
- field_flips (now against the dev commit): the branch 0 values changed;
  development 4, all U-07 wrong -> right: HL-004 r1-r3, HS-001 r2.
- inflect_count: development "0 hold an inflected category" (wrong U-07 7),
  branch 0. Send the screenshot.

### 49b -- commit and push on dev (after the 49a check)

```powershell
git add evals/agent_eval/score.py evals/README.md tests/test_agent_eval_score.py
git status --short
git commit -m "Scorer: a category's -ed/-ing forms in free wording"
git push
git log --oneline -1
```

Expected: three files staged; untracked only evals/dataset/ and the two
test_dataset_fix_ files. Send the screenshot.

### 49c -- PR description, two edits

In the results table, the U-07 row becomes:

| U-07 service issue | 36/39 = 92.3% | 32/39 = 82.1% |

In "What changed", the scorer bullet's "compared exactly (however its words
are joined, or plural)" becomes "compared exactly (however its words are
joined, or plural; in free wording also its -ed / -ing forms)".
