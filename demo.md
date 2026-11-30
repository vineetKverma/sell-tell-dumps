# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

The PR is open from `feature/AIML-3346-field-values` (commit 72144c4). Review
round 1's ten comments and round 2's findings are fixed; nothing is
committed on dev yet. The extract() prompt's bytes are unchanged, so no new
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

Files for the PR (12): extract.py (two comments only), score.py, README.md,
golden_wording.py (new), confirmation.py (one example name),
confirmation_eval_cases.json (the same name), and the tests
test_agent_eval_score.py, test_extraction.py, test_golden_wording.py (new),
test_adk_eval_metrics.py, test_prompt_rules.py, test_extract_eval_runner.py.

## Step 44 -- update the PR, commit on dev, reply

Numbers final (Step 43b: 575 passed; both runs re-scored with the reviewed
scorer). Against 72144c4 the branch changed 3 values (HL-004, MH-014: two
contacts, the key's found, no authority in either reading; IN-001: U-07
items), development 2 (HS-006: its answer states "orders", the note none;
HL-015: one item starting "order placed" with the credit only in its
detail). U-01 answers right only by one of the two readings: 2 on the
branch, 2 on development, none saying an authority.

### 44a -- replace the PR description with this

What changed

- `extract()` prompt: U-01 "name | role | authority", U-06 "competitor |
  objection", U-09 "action | owner | date" (owner "rep" when the rep does
  it); U-04 and U-07 start with their category; several outcomes or next
  steps all recorded; a quote the customer only asks for is not "quote
  created". No example is a golden note's wording or key value.
- Scorer (`field_value_agrees`): U-01, U-06, U-09 compared part by part
  (an answer with an unexpected "|" count read in parts or whole, either
  agreeing, but U-01's "unknown" authority ruled out in both; a negated
  authority is not said); U-04 / U-07 by the category the answer starts
  with, compared exactly, then the detail; U-04, U-07, U-09 hold several
  items; word matching with filler words, regular word forms and "me"/"we"
  = "rep"; a key word negated on one side only fails (a negation stops at
  punctuation). Known limits in the README.
- Answer key v1.6 (bucket `golden_v1.6`, manifest lists the 8 edits): field
  values only. Agent baseline re-scored on it, unchanged (it fills no
  fields, so this is not a test of the scorer).
- `evals/golden_wording.py` (and a test): nothing in the app (both
  prompts), scorer, README or tests is a golden note's wording, key value or
  name. Golden names left by earlier stories in tests, comments and the
  confirmation prompt's example replaced.
- README: key v1.6, how field values are scored, known limits.

Results (golden set, 90 notes x 3 repeats, gemini-3.8-flash, key v1.6;
development re-scored on the same key and scorer). Value accuracy = right /
scored.

| field | this branch | development |
|---|---|---|
| U-01 contact | 176/192 = 91.7% | 149/173 = 86.1% |
| U-04 commercial outcome | 59/62 = 95.2% | 47/66 = 71.2% |
| U-06 objection / competitor | 10/14 = 71.4% | 13/18 = 72.2% |
| U-07 service issue | 34/39 = 87.2% | 24/39 = 61.5% |
| U-09 next step | 78/86 = 90.7% | 69/85 = 81.2% |

| metric | this branch | development |
|---|---|---|
| event type | 92.2 | 91.1 |
| topic status | 98.7 | 99.5 |
| over-claimed | 1.0 | 0.0 |
| disposition | 96.4 | 95.2 |
| faithfulness | 88.5 | 90.7 |
| field recall P1 | 93.3 | 91.1 |
| invented fields | 1.3 | 1.6 |
| cost per 1,000 notes | $4.13 | $3.60 |

Drops against development

- U-06 71.4 vs 72.2: of 4 wrong, 3 are the key's misspelling (IS-014 x3)
  and 1 the model's wording (IS-001); 4 more left empty (IN-009 x3, IS-001),
  which value accuracy does not count.
- U-04 left empty 7 times vs 3: IS-009 is the model's miss (an existing
  quote with changes asked for); TR-001 and IN-008 are scored wrong on
  development too.
- Faithfulness -2.2 (same-model judge, moves between runs) and cost +15%
  (a longer prompt).

Tried and dropped: prompt rules for U-04 (earlier orders, existing quotes)
added 12 invented values; a U-06 rule scored 75.0% and 78.6% on two runs
but did not fix its target and is within the runs' spread.

For AIML-3338: IS-014's spelling; IN-011 and MH-002's left-out objections;
TR-001's relative date and its "order placed"; orders placed before the
visit keyed both ways; the U-04 prompt rule for existing quotes; whether
U-04 should keep outcomes outside its four categories; the field sheet's
U-04 "or none"; a baseline from runs with fields filled, with
value_accuracy gated.

### 44b -- commit and push on dev

```powershell
git add app/extraction/extract.py app/voice_notes_agent/confirmation.py evals/confirmation_eval/confirmation_eval_cases.json evals/README.md evals/agent_eval/score.py evals/golden_wording.py tests/test_adk_eval_metrics.py tests/test_agent_eval_score.py tests/test_extract_eval_runner.py tests/test_extraction.py tests/test_golden_wording.py tests/test_prompt_rules.py
git status --short
git commit -m "Review fixes: field scorer rules, golden-wording check"
git push
git log --oneline -1
```

Expected: the twelve files staged; untracked only evals/dataset/ and the two
test_dataset_fix_ files (never test_dataset_topup.py, which is gone); push
succeeds. Send the screenshot.

### 44c -- reply on each thread (then wait for "verified" before resolving)

1. test_agent_eval_score.py (test ids): Split per field; commented rows
   carry ids; the U-04 row moved; your probe rows added.
2. score.py `_stem`: Fixed: an ending stays when no vowel is left; "back
   order" isn't merged after a verb that goes with "back". Test rows for both.
3. score.py `_parts_agree` (ruff): Now a per-part comparator table; PLR0912
   and the new PLR2004s are gone (score.py is below its count before the PR).
4. extract.py (wording check): Committed as evals/golden_wording.py with a
   test that runs it where the golden set is; its first run found golden
   names left by earlier stories, all replaced.
5. score.py `_item_agrees`: All v1.6 U-01/U-09 keys have pipes; a pipeless
   key now goes through the part rules anyway. A category-only U-04/U-07 key
   is held to the answer's category.
6. test_extraction.py ("or none"): A test now reads the real catalog's U-04
   description, so the conflict shows; the sheet fix is in AIML-3338. Count
   assert replaced by two `in` checks.
7. extract.py (U-04 intent): Intended for this story; in the README's known
   limits, and the business question is in AIML-3338 next to TR-001.
8. golden_v1.json (baseline): Agreed: the README now says the baseline isn't
   evidence for the scorer; a fields-filled baseline gating value_accuracy
   is in AIML-3338.
9. score.py `_SEVERAL`: Added U-07 in the scorer, so no prompt change or new
   run.
10. score.py `_parts_agree` (fewer pipes): Done: the right "|" count reads
    in parts, none reads whole, any other count agrees if either reading
    does (padding alone marked complete but misplaced answers wrong on the
    re-score). No-pipe "order desk clerk" is pinned as a known limit.

Round 2 (the comment with the findings list), one reply:

Thanks -- all reproduced and fixed, each with test rows: the "unknown"
authority now holds in both readings (U-01 answers right by one reading
only: 2 per run, none with an authority); the category is the known one an
answer starts with, compared exactly, free wording must hold it un-negated;
a negation covers only its next two words up to punctuation; negated
authority not said, "ordering" read; "us" is not the rep acting; add/off
kept (other stem pairs and the back-order verb list are README limits). The
wording check now reads app/**/*.py and *.yaml, both quote types, every line
and U-09 owners; it found one golden name in the confirmation prompt,
replaced. U-06 line fixed (IS-014 x3 + IS-001 wrong; IN-009 x3 + IS-001
missed). The demo.md list is fixed; test_dataset_topup.py is local-only, not
on dev or in CI. Re-scored: branch unchanged; development U-01 149/173, U-04
47/66.

### 44d -- Jira (AIML-3346), two lines

Done: PR review fixes (field scorer rules, golden-wording check committed, README limits); both runs re-scored: U-01/04/07/09 over 80%, U-06 71.4% (development 72.2%).
Next: reviewer verification, then merge.
