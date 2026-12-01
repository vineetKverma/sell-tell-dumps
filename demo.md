# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

The PR is open from `feature/AIML-3346-field-values`; the review fixes are
committed and pushed on dev (47b8ac8, 12 files; ebbae10, the -ed / -ing
category forms; a736542, review round 2: 7 files; Step 52 adds 3). Review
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

All six checked locally. Fixed: a number answer is read as text, a dict
or list no longer raises and does not agree; "tries"/"tried" stem to "try" and "warranty" matches
"warranties"; `_GOES_BACK` dropped ("back order" is backorder everywhere);
the extract and agent runners run the golden-wording check before any model
call and stop INVALID (exit 2) on a hit, `--require-data` for a gate; the
scorer counts values with more items than the key (`extra_items`, and a
"more items than key" column in the scorecard's per-field table). The
module split (field_values.py) is a follow-up. Locally 782 passed.

### 50c -- Suresh's six comments and the replies

All six replies are posted. Resolve each thread only after Suresh says
"verified".

#### 1. score.py -- module size (posted)

> Non-blocking suggestion: score.py was 307 lines before this PR and is 785
> now. The field-value comparison (stemmer, negation scope, authority, owner
> and category rules, `_PART_RULES`) is about 500 of them (L103-L618) and
> shares no state with the event-type/topic/disposition scoring below it.
> Moving it to `evals/agent_eval/field_values.py`, with `field_value_agrees`
> re-exported from `score.py`, would keep score.py readable and let its
> tests live in their own file. Fine as a follow-up if it would hold up this
> PR.

Reply: Agreed; a follow-up so these threads keep their line numbers --
listed in AIML-3338.

#### 2. score.py -- non-text values (posted)

> Nit: values are no longer coerced to text before `_parts_agree` reads
> `actual.count("|")`. Ran: a dict for U-06 (`{"competitor": "Acme",
> "objection": "price"}`) -> `AttributeError`, where the target commit
> returned False (U-01 had the same crash at 72144c4; the `_items` coercion
> fixed it only for the `_SEVERAL` fields). `score_case` has no try around
> this call, so one odd value from the live agent raises out of scoring. A
> one-line `actual = actual if isinstance(actual, str) else str(actual or
> "")` at the top of `field_value_agrees` keeps the old tolerance.

Reply (posted; edit it to this after Step 52 -- "as at the target commit"
was wrong: the base read a list or number as text):

Done at the top of `field_value_agrees`: a number is read as its text, a
dict or list returns False instead of raising, and an empty list or dict
counts as not stated; tests cover each.

#### 3. score.py `_stem` -- tries/tried, warranty (posted)

> Small regression from the `_base` vowel check: `tr` has no vowel, so
> `tries` / `tried` now stem to `tri` while `try` stays `try` (the previous
> version gave `try` for all three). The same ending bites the category
> list: `warranty` is the only category ending in y, and `_spelled` only
> adds `(?:e?s)?` (L435), so key `warranty` vs `warranties on the
> compressors` -> False.
>
> Suggest letting the `ies` / `ied` branch skip the vowel check (the `y` it
> adds is the vowel), and `warrant(?:y|ies)` for that category.

Reply: Done: the ies/ied branch skips the vowel check (tries/tried = try),
and "warranty" matches "warranties".

#### 4. score.py `_GOES_BACK` (posted)

> Mine to own: the "sent back order again" case in my earlier comment was
> contrived, and this verb list is a lot of code for it (about 25 verbs,
> several with `\w*`), with its own misses. Ran with key `backorder`:
> `supplier put back order on hold, due Friday` -> False and `customer got
> back order notice for compressors` -> False, both plausible ways to say
> something is on backorder.
>
> The prompt has the model write the category word "backorder", so the
> merge only matters for free wording like development's. I'd drop
> `_GOES_BACK` and its check in `_one_word` plus the one test row (accepting
> the rare "sent it back order again" false positive), or cut the list to
> the few verbs that really go with "back" (`sent`, `came`, `returned`).

Reply: Dropped with its check and rows; "back order" is backorder
everywhere; your two examples are test rows, "sent it back order again" a
README limit.

#### 5. golden_wording.py -- runs unattended (posted)

> Thanks for committing this. As written it still can't run unattended:
> `main()` returns 0 ("nothing checked") when the golden set is missing,
> the pytest test skips, and Cloud Build runs `pytest tests/` where the set
> is never present. So the check only happens if someone remembers the
> README line after editing a prompt.
>
> The eval runners (`evals.extract_eval.run`, `evals.agent_eval.run`)
> already need the golden set, so they could call `hits(files(),
> load_cases(...))` in their preflight and end INVALID (exit 2, like a
> changed golden set) on a hit. A `--require-data` flag that exits non-zero
> when the set is absent would also make it usable as a gate. Either keeps
> the check where the data lives.

Reply: Both eval runners now run it before any model call and stop INVALID
(exit 2) on a hit, a test for each; `--require-data` exits 2 without the
golden set.

#### 6. score.py `_SEVERAL` -- U-01 several contacts (posted)

> U-01 in `_SEVERAL` accepts several contacts, but the prompt says "The
> contact" (singular, extract.py L168) and only asks for "; " between
> outcomes and next steps, so nothing tells the model it may list two
> people, or how. Two consequences:
>
> 1. A two-contact answer is scored as correct but isn't a format the
>    prompt defines (what should the CRM do with `Alex | | unknown; Jordan |
>    buyer | orders`?).
> 2. Extra items aren't held against an answer (already true for U-04/U-09
>    per the README), so with U-01 added no stated field is penalised for
>    listing more than the key has. Ran: key `Alex | | orders` vs `Jordan |
>    | unknown; Pat | | approves; Alex | | orders` -> True; same shape for
>    U-09.
>
> Could the prompt say one contact (the main one), or all of them with "; ",
> whichever the CRM field wants? And would an `extra_items` count in the
> rollup (answers with more items than the key) be cheap to add, so hedging
> shows up instead of passing silently?

Reply: Added `extra_items` (rollup per field, scorecard column). Saved runs:
U-01 has a second contact 2/192 here (HL-004, MH-014 r3), 7/173 on
development; U-09 23/86 here, where the prompt asks for every next step. One
contact or all is a CRM question for Jeremy; the prompt change and its
golden run follow his answer (AIML-3338).

### 50d -- Jira and the question for Jeremy

Where: open AIML-3338 in Jira and add these three bullets to its description,
in the list of work carried over from AIML-3346 (replies 1 and 6 point
there):

- Move the field-value rules out of score.py into
  evals/agent_eval/field_values.py, `field_value_agrees` re-exported, its
  tests in their own file.
- U-01: one contact or all of them ("; "), per Jeremy's answer; prompt
  change, new golden run, scorer to match.
- When the agent stages through extract(): its blank values ("None.")
  become null as extract()'s do (today the scorer reads them as blank, the
  agent's record keeps them); give the shared rule a public name
  (is_not_stated) in extract.py for the scorer to import.

To Jeremy (Teams):

> Hi Jeremy, a quick question on the Contact field we fill from a rep's
> visit note.
>
> When a note mentions more than one person, should the CRM get only the
> main contact, or everyone the note names?
>
> Example note: "Met the chef and the owner. The chef places the weekly
> orders; the owner signs off on anything over $5,000."
>
> - Option A, main contact only: Chef (places orders)
> - Option B, everyone: Chef (places orders); Owner (approves large
>   purchases)
>
> Today we ask for one contact, but now and then the system lists two. If
> it's A, how should the main one be picked: the person the rep mostly
> talked to, or the one who makes the buying decision?

## Step 51 -- PR description, three small edits

The numbers don't change (the re-score after round 2 flipped nothing); only
the text catches up with round 2. In the PR description:

1. In the `evals/golden_wording.py` bullet, after "...confirmation prompt's
   example replaced." add:

   > Both eval runners run it before any model call and stop INVALID
   > (exit 2) on a hit; `--require-data` makes it usable as a gate.

2. In the Scorer bullet, before "Known limits in the README." add:

   > Answers with more items than the key are counted (`extra_items`, per
   > field in the rollup and the scorecard), not held against them; a
   > number answer is read as text, a dict or list does not agree, an
   > empty one is not stated.

   And under the README's known limits (or in the PR's limits line):

   > A list answer does not agree even when its one item would (at the
   > base it was read as text and could agree).

3. At the end of "For AIML-3338", replace "a baseline from runs with fields
   filled, with value_accuracy gated." with:

   > a baseline from runs with fields filled, with value_accuracy gated;
   > moving the field-value rules to field_values.py; U-01 one contact or
   > all (a question to Jeremy).

## Step 52 -- internal check of round 2: three files

Fixed: the extra-items test no longer needs the golden data (it failed in
CI without it); the extract runner tests skip the wording scan (the suite
was about 4x slower); a number answer is read as text, as at the base; an
empty list or dict is not a stated value, and text is blank exactly when
extract() would null it (the scorer imports its rule), so a "-" in the
record is scored as a value. No model run; whether a saved value moves is read from the re-score below.

### 52a -- take the files, test, re-score

```powershell
$rawc = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/054529c583ebe33d3779c00114ca368514a1a487"
$f52 = "evals/agent_eval/score.py", "tests/test_agent_eval_score.py", "tests/test_extract_eval_runner.py"
fp @f52
foreach ($f in $f52) { Invoke-WebRequest "$rawc/sell-n-tell/$f" -OutFile $f -UseBasicParsing }
fp @f52
Measure-Command { uv run pytest tests -q | Select-Object -Last 1 | Out-Host } | Select-Object -ExpandProperty TotalSeconds
foreach ($r in $new, "$dev-v16") { uv run python -m evals.extract_eval.run --rescore "evals/runs/$r" | Select-String -Pattern "INVALID|written" }
uv run python C:/tmp/field_check.py $new | Select-String -Pattern "^== "
uv run python C:/tmp/field_check.py "$dev-v16" | Select-String -Pattern "^== "
uv run python C:/tmp/field_flips.py "evals/runs/$new" "evals/runs/$dev-v16" --why
```

Expected:

- Before (the dev commit a736542): `3002eb20d930` score.py,
  `c03259132cdc` test_agent_eval_score.py, `9aec65ca64b7`
  test_extract_eval_runner.py. If any differs, stop and send the
  screenshot. After: `b075bb830343`, `40cf39b58b49`, `44ecf7a26173`.
- Tests: 689 passed, 1 xfailed (36 new), in well under the last run's time.
- Both re-scores written, no INVALID; field_check counts and field_flips:
  send the screenshots; an answer can move only if it is a number, an
  empty list or dict, or text extract() would null. The PR's numbers stand only if nothing moved.

### 52b -- commit and push on dev (after the 52a check)

```powershell
git add evals/agent_eval/score.py tests/test_agent_eval_score.py tests/test_extract_eval_runner.py
git status --short
git commit -m "Scorer: numbers read as text, an empty list or dict not stated; tests run without the golden data and skip the wording scan"
git push
git log --oneline -1
```

### 52c -- after the push

- Edit the posted P2-2 reply to the text in 50c (thread 2).
- Make the PR description edits in Step 51.
