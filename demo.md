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

### 50b -- commit and push on dev (50a checked: 653 passed, 0 golden lines, 0 values moved)

```powershell
git add evals/agent_eval/score.py evals/README.md evals/agent_eval/run.py evals/extract_eval/run.py evals/golden_wording.py tests/test_agent_eval_score.py tests/test_golden_wording.py
git status --short
git commit -m "Review fixes: non-text values, -ies stems, back order, extra items counted, runners stop on golden wording"
git push
git log --oneline -1
```

### 50c -- replies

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
6. score.py `_SEVERAL` (U-01 several contacts): Added `extra_items` (rollup
   per field, scorecard column). Saved runs: U-01 has a second contact 2/192
   here (HL-004, MH-014 r3), 7/173 on development; U-09 23/86 here, where
   the prompt asks for every next step. One contact or all is a CRM question
   for Jeremy; the prompt change and its golden run follow his answer
   (AIML-3338).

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
