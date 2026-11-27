# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

Commit 72144c4 is pushed on dev and `development` has not moved; it is
the PR's code, measured by run extract-20261127-163227. Two more runs tried
prompt rules for U-04 and U-06; none held, so the working copy goes back to
72144c4 (Step 39) and the PR opens with nothing more to commit.

Each step ends with a screenshot; wait for the check before the next one.
Every step runs on the branch, from this folder:

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git branch --show-current          # feature/AIML-3346-field-values
$dev = "extract-20261116-230453"; $last = "extract-20261124-010326"
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3346-field-values/sell-n-tell"
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
```

## Story text (paste over AIML-3346's Description and Acceptance Criteria)

**Description**

The live flow will save extract()'s must-capture fields to the CRM (the
agent saves none today). On the golden run before this story (3 repeats,
key v1.5) five universal fields carried most of the misses (development
missed them as much or more):

- U-09 next step: 39 wrong values and 9 missed, 45 right
- U-01 contact identity: 31 wrong values and 18 missed, 143 right
- U-06 objection and competitor: 11 wrong values and 3 missed, 4 right
- U-07 service issue: 11 wrong values, 28 right
- U-04 commercial outcome: 10 wrong values and 3 missed, 56 right

Some "wrong values" were the scorer's wording rules, some the key's, some
the model's. This story finds which, case by case, and fixes each where it
belongs.

1. For each of the five fields, every miss classified: the prompt's format,
   the model's own miss, the key's value, or the scorer not matching two
   equal values.
2. Fixes: the prompt's field formats for model errors; key corrections in a
   new key version (v1.6, with a manifest of each edit, v1.5 left as it
   was); scorer rules for matching errors, each with a unit test. The agent
   baseline is re-scored on v1.6 from its saved runs.
3. One extract() golden run against development after the fixes, both
   scored on v1.6 with the same scorer.

**Acceptance Criteria**

1. Every wrong or missed value of U-01, U-04, U-06, U-07 and U-09 in the
   last golden run has a written cause (prompt, model, key or scorer).
2. Each fix has a unit test; key corrections are in key v1.6 with a
   manifest, and the agent baseline is re-scored on it.
3. The golden run after the fixes reports each field's value accuracy
   against development; any field still below 80% right has its remaining
   cause written down. Key fixes found but not made are listed for
   AIML-3338.

## Step 39 -- back to the measured prompt, open the pull request

```powershell
git checkout -- app/extraction/extract.py tests/test_extraction.py
git status --short
fp app/extraction/extract.py tests/test_extraction.py
git fetch
git log --oneline HEAD..origin/development
git log --oneline -1
```

Expected: `git status` shows only the untracked dataset scripts;
`516412611008` extract.py, `85394da11d94` test_extraction.py (as in commit
72144c4); the `HEAD..origin/development` line prints nothing; the last
commit is 72144c4. Then open the PR from `feature/AIML-3346-field-values`
into `development` with the title and description below, post the Jira
lines, and send the screenshots.

**Title**

AIML-3346: must-capture field formats, part-by-part value scoring, key v1.6

**Description**

What changed

- `extract()` prompt: U-01 "name | role | authority", U-06 "competitor |
  objection", U-09 "action | owner | date" (owner "rep" when the rep does
  it); U-04 and U-07 start with their category; several outcomes or next
  steps all recorded; a quote the customer only asks for is not "quote
  created". No example is a golden note's wording or key value.
- Scorer (`field_value_agrees`): compares these fields part by part, with
  word matching that allows filler words, regular word forms and "me"/"we"
  = "rep", and fails a negation on one side only.
- Answer key v1.6 (bucket `golden_v1.6`, manifest lists the 8 edits): field
  values only. Agent baseline re-scored on it; its numbers are unchanged.
- README: key v1.6 and how field values are scored.

Results (golden set, 90 notes x 3 repeats, gemini-3.8-flash, key v1.6;
development re-scored on the same key and scorer). Value accuracy = right /
scored.

| field | this branch | development |
|---|---|---|
| U-01 contact | 174/192 = 90.6% | 150/173 = 86.7% |
| U-04 commercial outcome | 59/62 = 95.2% | 48/66 = 72.7% |
| U-06 objection / competitor | 10/14 = 71.4% | 13/18 = 72.2% |
| U-07 service issue | 33/39 = 84.6% | 24/39 = 61.5% |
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

- U-06 71.4 vs 72.2: 3 of the 4 wrong are the key's misspelling (IS-014);
  the rest are model misses (IN-009, IS-001).
- U-04 left empty 7 times vs 3: IS-009 is the model's miss (an existing
  quote with changes asked for); TR-001 and IN-008 are scored wrong on
  development too.
- Faithfulness -2.2 (same-model judge, moves between runs) and cost +15%
  (a longer prompt).

Tried and dropped: prompt rules for U-04 (earlier orders, existing quotes)
added 12 invented values; a U-06 rule scored 75.0% and 78.6% on two runs
but did not fix its target and is within the runs' spread.

For AIML-3338 (key fixes): IS-014's spelling; IN-011 and MH-002's left-out
objections; TR-001's relative date and its "order placed"; orders placed
before the visit keyed both ways; the U-04 prompt rule for existing quotes.

**Jira (AIML-3346), two lines**

Done: review fixes (golden values and note wording out of the prompt, scorer and both test files; scorer negation, word-form and authority gaps closed); golden run against development: U-01/04/07/09 over 80%, U-06 71.4% (development 72.2%) with causes written (key spelling for AIML-3338); PR raised.
Next: review.
