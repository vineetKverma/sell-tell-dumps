# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

The PR is open from `feature/AIML-3346-field-values` (commit 72144c4). The
reviewer's ten comments are fixed in the files below: scorer, tests, README,
a committed golden-wording check, and golden names replaced in older tests
and comments. The prompt the model sees is unchanged (same bytes), so no new
golden run: the two saved runs are re-scored, and the PR's numbers are
rewritten from that output.

Steps 40a-40d are done on dev: files taken (fingerprints match), 542 passed,
no golden wording, ruff clean for this story, both runs re-scored. tests/test_dataset_topup.py is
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

## Step 40e -- which values changed verdict (no model call)

The 40d re-score moved two fields (branch U-01 174 -> 176 right, U-07 33 ->
34; development U-01 150 -> 149, U-07 24 -> 23; U-04, U-06, U-09 and every
metric in the PR table unchanged). Before the PR text changes, each moved
value needs its cause. The script scores the saved answers with the
committed scorer (72144c4) and the working copy's, and prints case ids,
fields and repeats whose verdict changed (no values).

```powershell
Invoke-WebRequest "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3346-field-values/tools/field_flips.py" -OutFile C:/tmp/field_flips.py -UseBasicParsing
fp C:/tmp/field_flips.py
uv run python C:/tmp/field_flips.py "evals/runs/$new" "evals/runs/$dev-v16"
```

Expected: `d0f560677775` field_flips.py; for the branch run, U-01 "now right" 2
more than "now wrong" and U-07 1 more; for development, U-01 and U-07 each 1
more "now wrong". Send the screenshot.

## Step 40f -- after the causes are checked (later)

1. The PR description's two tables and drops updated from Step 40d (text
   given here then).
2. Commit and push on dev, when agreed: the eleven files, one commit.
3. Post the ten replies (in the review list), then wait for the reviewer's
   "verified" before resolving each thread.

Do not commit yet.
