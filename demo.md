# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

The PR is open from `feature/AIML-3346-field-values`; the review fixes are
committed and pushed on dev (47b8ac8, 12 files; ebbae10, the -ed / -ing
category forms). Review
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

## Step 50 -- Suresh's second review round (six threads)

All six checked locally. Fixed: an answer that is not text no longer
raises and does not agree (as at the target commit); "tries"/"tried" stem to "try" and "warranty" matches
"warranties"; `_GOES_BACK` dropped ("back order" is backorder everywhere);
the extract and agent runners run the golden-wording check before any model
call and stop INVALID (exit 2) on a hit, `--require-data` for a gate; the
scorer counts values with more items than the key (`extra_items`, and a
"more items than key" column in the scorecard's per-field table). The
module split (field_values.py) is a follow-up. Locally 782 passed.

### 50a -- take the files, test, re-score, count

```powershell
$rawc = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/d7cdfea240ced7fcc199294d551198fad3827260"
$f50 = "evals/agent_eval/score.py", "evals/README.md", "evals/agent_eval/run.py", "evals/extract_eval/run.py", "evals/golden_wording.py", "tests/test_agent_eval_score.py", "tests/test_golden_wording.py"
fp @f50
foreach ($f in $f50) { Invoke-WebRequest "$rawc/sell-n-tell/$f" -OutFile $f -UseBasicParsing }
Invoke-WebRequest "$rawc/tools/extra_items.py" -OutFile C:/tmp/extra_items.py -UseBasicParsing
fp @f50 C:/tmp/extra_items.py
uv run pytest tests -q | Select-Object -Last 1
uv run python -m evals.golden_wording --require-data | Select-Object -Last 1
foreach ($r in $new, "$dev-v16") { uv run python -m evals.extract_eval.run --rescore "evals/runs/$r" | Select-String -Pattern "INVALID|written" }
uv run python C:/tmp/field_check.py $new | Select-String -Pattern "^== "
uv run python C:/tmp/field_check.py "$dev-v16" | Select-String -Pattern "^== "
uv run python C:/tmp/field_flips.py "evals/runs/$new" "evals/runs/$dev-v16" --why
uv run python C:/tmp/extra_items.py "evals/runs/$new" "evals/runs/$dev-v16"
```

Expected:

- Before (the dev commit ebbae10): `010946d22e51` score.py,
  `38ea3a0bc7d2` README.md, `124bd63ffad9` agent_eval/run.py,
  `8b29d8369d27` extract_eval/run.py, `1c27dbb64e7f` golden_wording.py,
  `79744e433d9e` test_agent_eval_score.py, `81e9bb08ca79`
  test_golden_wording.py. If any differs, stop and send the screenshot.
  After: `3002eb20d930`, `6e29d66854f5`, `925299c3e5ec`, `d55045a0e748`,
  `b4613603f01b`, `c03259132cdc`, `a9e395bc712e`, and `046ff2092838`
  extra_items.py.
- Tests: 653 passed, 1 xfailed (12 new). `0 lines hold golden wording
  (42 files)` (exit 0 with the data). Both re-scores written, no INVALID.
- field_check / field_flips: values can move where an answer says "back
  order" after a verb, "warranties", or an "-ies"/"-ied" word; each change
  is listed against ebbae10 with its shape. If nothing moved, the numbers
  stay as the PR table.
- extra_items: per field, how many captured values list more items than
  the key, and the ids. Send the screenshots.

### 50b -- commit and push on dev (after the 50a check)

```powershell
git add evals/agent_eval/score.py evals/README.md evals/agent_eval/run.py evals/extract_eval/run.py evals/golden_wording.py tests/test_agent_eval_score.py tests/test_golden_wording.py
git status --short
git commit -m "Review fixes: non-text values, -ies stems, back order, extra items counted, runners stop on golden wording"
git push
git log --oneline -1
```

### 50c -- replies (draft; the U-01 one gets 50a's counts)

1. score.py (move to field_values.py): Agreed; a follow-up so these
   threads keep their line numbers -- listed in AIML-3338.
2. score.py (non-text values): Done at the top of `field_value_agrees`: an
   answer that isn't text returns False (as at the target commit) instead of
   raising; a test covers a dict, a list, None and a number.
3. score.py `_stem` / `warranty`: Done: the ies/ied branch skips the vowel
   check (tries/tried = try), and "warranty" matches "warranties".
4. score.py `_GOES_BACK`: Dropped with its check and rows; "back order" is
   backorder everywhere; your two examples are test rows, "sent it back
   order again" a README limit.
5. golden_wording.py (unattended): Both eval runners now run it before any
   model call and stop INVALID (exit 2) on a hit, a test for each;
   `--require-data` exits 2 without the golden set.
6. score.py `_SEVERAL` (U-01 several contacts): Added the count: values with
   more items than the key (`extra_items`, per-field column); on the saved
   runs (50a). One contact or all is a CRM question for Jeremy; the prompt
   change and its golden run follow his answer.

### 50d -- Jira and the question for Jeremy

Add to AIML-3338 (reply 1 and 6 say so):
- Move the field-value rules out of score.py into
  evals/agent_eval/field_values.py, `field_value_agrees` re-exported, its
  tests in their own file.
- U-01: one contact or all of them ("; "), per Jeremy's answer; prompt
  change, new golden run, scorer to match.

To Jeremy (Teams):

> For U-01 (contact), should the CRM get only the main contact the rep spoke
> with, or every contact named in the note? The prompt asks for one today;
> some answers list two.
