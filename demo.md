# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

The PR is open from `feature/AIML-3346-field-values` (commit 72144c4). Review
round 1's ten comments and the internal rounds' findings are fixed; nothing
is committed on dev yet. The extract() prompt's bytes are unchanged, so no new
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

## Step 45 -- the comma-list rule, answer side taken out

The last screenshots: 629 passed, 0 golden lines; IN-001 U-07 now right on
all three branch repeats (its key read as 3 items, each found) and on
development r2; IS-003's answers hold "missing item". But development U-04
went 47 -> 48: HL-015 r3 (one answer item starting with "order placed")
was found by the new reading of an answer's comma list as items, and that
same reading made "return/credit, order placed in error" count as "order
placed" -- the reviewer's case with a comma for the colon. So only the key
is split now (IN-001's is the only one); an answer's items are its "; "
parts, as the prompt asks; and a key's list is also found whole in one
answer item that holds every word of it (no word negated on one side).

```powershell
$rawc = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/e01494cec321eb443dec27e0cb6995d4408f46ad"
$f45 = "evals/agent_eval/score.py", "evals/README.md", "tests/test_agent_eval_score.py"
fp @f45 C:/tmp/field_flips.py
foreach ($f in $f45) { Invoke-WebRequest "$rawc/sell-n-tell/$f" -OutFile $f -UseBasicParsing }
Invoke-WebRequest "$rawc/tools/field_flips.py" -OutFile C:/tmp/field_flips.py -UseBasicParsing
fp @f45 C:/tmp/field_flips.py
uv run pytest tests -q | Select-Object -Last 1
uv run python -m evals.golden_wording | Select-Object -Last 1
foreach ($r in $new, "$dev-v16") { uv run python -m evals.extract_eval.run --rescore "evals/runs/$r" | Select-String -Pattern "INVALID|written" }
uv run python C:/tmp/field_check.py $new | Select-String -Pattern "^== "
uv run python C:/tmp/field_check.py "$dev-v16" | Select-String -Pattern "^== "
uv run python C:/tmp/field_flips.py "evals/runs/$new" "evals/runs/$dev-v16" --why --case HL-015 | Select-String -Pattern "==|U-07|U-04"
```

Expected:

- Before: `a1b738f125a9` score.py, `e9da41e339a2` README.md,
  `4667d26bddb3` test_agent_eval_score.py, `102a05eafe92` field_flips.py.
  After: `dd0c3a8fd7b6` score.py, `2f545a174345` README.md,
  `c489954c0761` test_agent_eval_score.py, `496bde0b176f` field_flips.py.
- Tests: 633 passed, 1 xfailed (4 more rows). `0 lines hold golden
  wording (42 files)`. Both re-scores written, no INVALID.
- field_check: branch as last time (U-01 176/16, U-04 59/3, U-06 10/4,
  U-07 36/3, U-09 78/8); development U-04 back to 47 right, 19 wrong, the
  rest as last time (U-01 150/23, U-06 13/5, U-07 28/11, U-09 69/16).
- field_flips: branch HL-004, MH-014 (U-01), IN-001 r1-r3 (U-07, key items
  found, found, found); development HS-006, MH-011 (U-01), HL-015 r3 (U-04,
  right -> wrong), IN-001 r2, IS-003 r1-r3 (U-07). Under `-- cases HL-015
  --`, its r3 U-04 key item "not found". Send the screenshot.

## Step 46 -- the confirmation eval, old and new prompt

The confirmation prompt's one example name changed last round, so its eval
runs with the old and the new prompt here (not run yet).

Old prompt and cases first, then the new (two model runs of 117 cases
each; the stash holds only those two files):

```powershell
git stash push -- app/voice_notes_agent/confirmation.py evals/confirmation_eval/confirmation_eval_cases.json
fp app/voice_notes_agent/confirmation.py
uv run python -m evals.confirmation_eval.run --output C:/tmp/conf_old.md | Select-String -Pattern "Gating Status|False Confirms|Crashes|Timeouts:|Overall Accuracy|CORR-009"
git stash pop
fp app/voice_notes_agent/confirmation.py evals/confirmation_eval/confirmation_eval_cases.json
uv run python -m evals.confirmation_eval.run --output C:/tmp/conf_new.md | Select-String -Pattern "Gating Status|False Confirms|Crashes|Timeouts:|Overall Accuracy|CORR-009"
git status --short
```

Expected: during the old run `64bbdc5a51ad` confirmation.py; after the pop
`5ea66f436ea7` confirmation.py and `fe63c44b7fe9` cases. Both runs: gating
passed, 0 false confirms, 0 errors, 0 timeouts; accuracy within a case or
two of each other (one run each). CORR-009 shows only if misclassified.
`git status` as before (the stash popped). Send the screenshots.

## Step 47 -- after Steps 45-46: update the PR, commit on dev, reply (later)

Draft: rewritten from Steps 45-46 if they differ. Against 72144c4 the branch
changes 5 values (HL-004, MH-014: two contacts, the key's found, no
authority in either; IN-001 r1-r3: U-07, a key listing issues with commas,
each found), development 7 (MH-011: two contacts, the key's second;
HS-006: its answer states "orders", the note none; HL-015: one item
starting "order placed" with the credit only in its detail; IN-001 r2;
IS-003 x3: the category in the plural). U-01 answers right only by one of
the two readings: 2 on development, none saying an authority.

### 47a -- replace the PR description with this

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
  with, compared exactly (however its words are joined, or plural), then
  the detail with its numbers; U-01, U-04, U-07, U-09 hold several items,
  each read on its own (a key listing categories with commas too); the rep
  as owner must be named alone; word matching with filler words, regular word forms and "me"/"we"
  = "rep"; a key word negated on one side only fails (a negation stops at
  punctuation; "unable", "neither ... nor" read). Known limits in the
  README.
- Answer key v1.6 (bucket `golden_v1.6`, manifest lists the 8 edits): field
  values only. Agent baseline re-scored on it, unchanged (it fills no
  fields, so this is not a test of the scorer).
- `evals/golden_wording.py` (and a test): nothing in the app (both
  prompts), scorer, README or tests is a golden note's wording, key value or
  name. Golden names left by earlier stories in tests, comments and the
  confirmation prompt's example replaced.
- README: key v1.6, how field values are scored, known limits.
- Confirmation prompt (`confirmation.py`): one example name was a golden
  contact name; replaced, and the confirmation eval case that repeats it.
  Confirmation eval, old and new prompt, one run each: (Step 45 numbers).

Results (golden set, 90 notes x 3 repeats, gemini-3.8-flash, key v1.6;
development re-scored on the same key and scorer). Value accuracy = right /
scored.

| field | this branch | development |
|---|---|---|
| U-01 contact | 176/192 = 91.7% | 150/173 = 86.7% |
| U-04 commercial outcome | 59/62 = 95.2% | 47/66 = 71.2% |
| U-06 objection / competitor | 10/14 = 71.4% | 13/18 = 72.2% |
| U-07 service issue | 36/39 = 92.3% | 28/39 = 71.8% |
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

### 47b -- commit and push on dev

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

### 47c -- reply on each thread (then wait for "verified" before resolving)

1. test_agent_eval_score.py (test ids): Split per field; commented rows
   carry ids; the U-04 row moved; your probe rows added.
2. score.py `_stem`: Fixed: an ending stays when no vowel is left; "back
   order" isn't merged after a verb that goes with "back". Test rows for
   both; the stem's remaining over-merges are README limits.
3. score.py `_parts_agree` (ruff): Now a per-part comparator table; PLR0912
   and the new PLR2004s are gone (score.py is below its count before the PR).
4. extract.py (wording check): Committed as evals/golden_wording.py with a
   test; it reads the app (both prompts), scorer, README and tests: both
   quote types, every line, key names. It found golden names left by earlier
   stories (tests, comments, one confirmation-prompt example), all replaced.
5. score.py `_item_agrees`: All v1.6 U-01/U-09 keys have pipes; a pipeless
   key now goes through the part rules anyway. The category an answer starts
   with is compared exactly (joined or plural spellings allowed); free
   wording must hold the key's category, not negated.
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
    does, but a key's "unknown" authority must hold in both; contacts in one
    answer are read one by one. No-pipe "order desk clerk" is a known limit.

### 47d -- Jira (AIML-3346), two lines

Done: PR review fixes (field scorer rules, golden-wording check committed, README limits); both runs re-scored: U-01/04/07/09 over 80%, U-06 71.4% (development 72.2%).
Next: reviewer verification, then merge.
