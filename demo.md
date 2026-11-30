# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

The PR is open from `feature/AIML-3346-field-values` (commit 72144c4). The
reviewer's ten comments are fixed in the files below: scorer, tests, README,
a committed golden-wording check, and golden names replaced in older tests
and comments. The prompt the model sees is unchanged (same bytes), so no new
golden run: the two saved runs are re-scored, and the PR's numbers are
rewritten from that output.

Steps 40a-40d are done on dev: files taken (fingerprints match), 542 passed,
no golden wording, ruff clean for this story, both runs re-scored, the 7 changed values listed. tests/test_dataset_topup.py is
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

## Step 40f -- the shape of each changed value (no model call)

40e found 7 values that changed verdict: branch U-01 HL-004 r3, MH-014 r3,
U-07 IN-001 r1 (all wrong -> right); development U-01 MH-004 r1 and r2
(right -> wrong), MH-011 r1 (wrong -> right), U-07 HL-010 r3 (right ->
wrong). The script now also prints each one's shape: the "|" count of key
and answer, which parts agree, and the answer's category words -- never the
words of a value.

```powershell
Invoke-WebRequest "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/511bb106257200d1616fa2c2934188e755af169e/tools/field_flips.py" -OutFile C:/tmp/field_flips.py -UseBasicParsing
fp C:/tmp/field_flips.py
uv run python C:/tmp/field_flips.py "evals/runs/$new" "evals/runs/$dev-v16" --why
```

Expected: `d86c1311c32f` field_flips.py (the link names the commit, so no
cached copy); the same 7 lines as 40e, each with its
shape in brackets. Send the screenshot.

## Step 40g -- after the causes are checked (later)

1. The PR description's two tables and drops updated from Step 40d (text
   given here then).
2. Commit and push on dev, when agreed: the eleven files, one commit.
3. Post the ten replies (in the review list), then wait for the reviewer's
   "verified" before resolving each thread.

Do not commit yet.
