# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

Key v1.6 is in the bucket and in evals/v1; the agent baseline is re-scored
on it (numbers unchanged, `golden_v1.json` modified, not committed); both
extract() runs are re-scored as `-v16` copies, every changed verdict read;
scorer fixes, README (downloaded, 492 passed, not committed); one golden
run with the new prompt, re-scored and read. Jeremy's quote
answer only affects AIML-3338.

Each step ends with a screenshot; wait for the check before the next one.
Every step runs on the branch, from this folder:

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git branch --show-current          # feature/AIML-3346-field-values
$dev = "extract-20261116-230453"; $last = "extract-20261124-010326"
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3346-field-values/sell-n-tell"
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
```

## Step 28b -- commit, push, pull request, Jira

```powershell
git add evals/README.md evals/agent_eval/score.py evals/baselines/golden_v1.json tests/test_agent_eval_score.py
git status --short
git commit -m "Field scoring on key v1.6: scorer fixes, baseline, README"
git push
git log --oneline -3
```

Expected: the four files staged (the three `??` items stay untracked), one
commit, pushed. Then open the pull request from
`feature/AIML-3346-field-values` into `development`.

**Title**

AIML-3346: must-capture field formats, part-by-part value scoring, key v1.6

**Description**

What changed

- `extract()` prompt: U-01 is "name | role | authority" (authority only when
  the rep says it; a job title is not buying authority), U-06 "competitor |
  objection", U-09 "action | owner | date" with the owner "rep" when the rep
  does it; U-04 and U-07 start with their category; several outcomes or next
  steps are all recorded, "; " between them; a bare "follow up" is not a next
  step; a quote the customer only asks for is not "quote created".
- Scorer (`field_value_agrees`): the parts compared one by one; U-01's
  authority by its word; U-04/U-07 category, then detail; every item of the
  key matched in U-04/U-09; a next step's action and an objection compared
  word by word (filler dropped, verbs by stem, "me"/"we" = "rep"); "back
  order" = "backorder"; a full stop is not part of a word.
- Answer key v1.6 (bucket `golden_v1.6`, with a manifest listing each edit):
  8 must-capture values the analysis found wrong in v1.5 -- HS-007's role,
  HL-003 and HS-015's owner, HL-010 and HS-009's category, HL-015 and
  MH-011's second outcome, HS-005's spelling. Field values only: no topic,
  event type or code moves.
- Agent baseline re-scored on v1.6 from its five saved runs: every number
  the same; only the key's checksum changes.
- README: key v1.6, and how field values are scored.

Results (golden set, 90 notes x 3 repeats, gemini-3.8-flash, thinking low;
`development` re-scored on the same key and scorer)

| field | this branch | development |
|---|---|---|
| U-01 contact | 88.0% | 86.7% |
| U-04 commercial outcome | 95.3% | 72.7% |
| U-06 objection / competitor | 88.9% | 61.1% |
| U-07 service issue | 84.6% | 61.5% |
| U-09 next step | 91.8% | 81.2% |

Value accuracy (right of the values both sides filled). Every field is over
80%. P1 value accuracy 89.0. Against the agent baseline: event type 93.0,
topic status 98.5, over-claimed 1.0, faithfulness 88.5, field recall P1
94.1 improved; disposition 96.4 (81 of 84) and invented fields 1.5 within
noise. Cost $4.13 per 1,000 notes.

Acceptance criteria

1. Every wrong or missed U-01/04/06/07/09 value of the last golden run has
   a cause: prompt format, scorer, key, or the model's own miss.
2. Each fix has a unit test (`test_extraction.py` for the prompt,
   `test_agent_eval_score.py` for the scorer).
3. The golden run above reports per-field value accuracy against
   `development`; no field is under 80%.

Known limits

- The criteria say key corrections inside v1.5; they went into v1.6, so the
  committed baseline names the key it is scored on.
- HL-004, IS-009 and TR-008 state more than one next step; the key keeps
  one, and an extra step is not held against an answer, so the others are
  not checked on these three.
- Key fixes found in the last run, left for AIML-3338's key update: IN-011
  and MH-002 state an objection the key leaves out (6 of U-06's 7 invented
  values), IS-014 keeps the note's misspelling, TR-001's date is relative.
- U-01: on 7 notes the key states "orders" or "approves" and the model does
  not -- the prompt now asks for authority only when the rep says it.
- The word comparison is light: a verb with another root ("try back" for
  "follow up") still fails, and a part contained in the key's part passes.
- IS-002's topic was "not discussed" in all 3 repeats (1 of 3 before): a
  borderline mention, the only disposition miss by majority.

**Jira (AIML-3346), two lines**

Done: prompt field formats, part-by-part field scorer, key v1.6 uploaded, agent baseline re-scored; golden run: every field over 80% (U-09 91.8%), PR raised.
Next: review.

Send the screenshot of the push and the pull request, and wait.
