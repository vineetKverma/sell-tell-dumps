# AIML-3338 -- the business's answers, key v1.7, the proof against the agent

AIML-3346 is merged. This story's branch: `feature/AIML-3338-answers-key-v17`.
Jeremy's open answers (a quote plus another outcome; U-01; the three U-04
questions) are still pending, so the key fix script and the golden run wait.
What does not depend on them goes first: answers 3, 7 and 8 in extract()'s
prompt (item 1), checked with four made-up notes (the golden key has no
"stays 7" case to check against).

Each step ends with a screenshot; wait for the check before the next one.
No commit on dev until told.

## Step 1 -- the branch, the prompt answers, the probe

1a done: the branch is made from development at ce3cb31. That is the
AIML-3011 merge (Dharon's), which landed after AIML-3346's (b1bf6c4).

### 1a-check -- what AIML-3011 changed, before taking any file

The files in 1b are built on AIML-3346's merge, without AIML-3011. If
AIML-3011 changed any of them, taking them would undo its changes.

```powershell
git diff --stat b1bf6c4 ce3cb31
fp app/extraction/extract.py tests/test_extraction.py evals/README.md
uv run pytest tests -q | Select-Object -Last 1
```

(Define `fp` first: the first line of 1b.)

Expected: the list of files AIML-3011 changed; if none of the three is in
it, the fingerprints are `6d4f1f211982`, `bfba6ccbc9f9`, `6e29d66854f5`, and
1b goes ahead. The test count is the new base (AIML-3011 added tests): 1b's
expected count is that number plus 2. Send the screenshot either way.

### 1b -- take the files, test, run the probe

```powershell
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
$rawc = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/cc4073e92c0f8adff21362b74ead3e8d45583bf2"
$f1 = "app/extraction/extract.py", "tests/test_extraction.py", "evals/README.md"
fp @f1
foreach ($f in $f1) { Invoke-WebRequest "$rawc/sell-n-tell/$f" -OutFile $f -UseBasicParsing }
fp @f1
Invoke-WebRequest "$rawc/tools/answers_probe.py" -OutFile C:/tmp/answers_probe.py -UseBasicParsing
fp C:/tmp/answers_probe.py
git status --short
uv run pytest tests -q | Select-Object -Last 1
uv run python -m evals.golden_wording | Select-Object -Last 1
uv run python C:/tmp/answers_probe.py --model gemini-3.8-flash
```

Expected:

- Before: `6d4f1f211982` extract.py, `bfba6ccbc9f9` test_extraction.py,
  `6e29d66854f5` README.md. If any differs, stop and send the screenshot.
  After: `5594cad1256e`, `1a9bbafceaac`, `5252bf774ad8`; the probe
  `600d1f4a2029`.
- `git status`: the three files modified (plus the usual untracked ones).
- Tests: 694 passed, 1 xfailed (2 new). Wording check: 0 lines.
- Probe: 12 lines and `12/12 as expected` -- answer 7 code 5, its control
  code 7, answer 8 discussed, its control not discussed. Any MISS: send
  the screenshot; the prompt wording is adjusted before anything else.

## Later steps (after Jeremy's answers)

- The key fix script (v1.7: every key edit, field ones included) and its
  test; upload to gs://sellntell-eval-np/golden_v1.7/.
- Read the four summaries the judge flags (HL-008, IS-007, MH-014, TR-007).
- One extract() golden run (3 repeats); the agent baseline re-exported on
  v1.7 (five full runs); the paired report for Suresh.

---

# Jira text: AIML-3338 corrected description and acceptance criteria (paste if not done yet)

How it splits: AIML-3338 keeps the business's answers, the one key version
(v1.7) and the proof against the agent. The new story takes the field
work: the field answers in the prompt and scorer, the IS-009 rule, the
value-accuracy gate and the scorer's clean-up. All questions go to the
product manager in one message, so v1.7 carries every key edit and the key
changes once. The new story starts after AIML-3338 (it is measured on
v1.7).

---

## Story 1 -- AIML-3338 (replace the description and the acceptance criteria)

Title (unchanged): extract(): the business's last answers, the answer-key
corrections, and the proof that it replaces the agent

Story points: 5 (unchanged).

### Description

The product manager's answers to the last questions decide how extract()
codes quotes, brand preference and related products, and several labels in
the answer key depend on them or on the event-type rule already given.
This story applies the answers, makes one more key version with every
correction found so far, and re-measures, so extract() goes into the live
flow with the business's rules. The field work AIML-3346 left is the next
story.

1. Prompt: the answers to questions 7 ("ownership wants a different brand":
   code 5 or 7) and 8 (other dispensers under a janitorial essentials
   campaign: discussed or not) go into extract()'s prompt; answer 3
   (another brand or vendor preferred = code 5) is stated as well.
   Answers 5 and 6 (a customer asking for a quote, a rep offering one:
   Create Opportunity) shipped in AIML-3152's quote rule.
2. The product manager's last answers, all before the key fix script runs,
   so the key changes once:
   - asked, waiting: a quote plus another outcome on one topic, which code
     wins (our plan: the other outcome);
   - asked, waiting: U-01, the main contact only or every contact the
     note names (he is checking with his architect whether Salesforce
     links several Contacts to one Event in our instance);
   - to ask: U-04 outcomes outside its four categories, kept or dropped
     (with TR-001's stated start of ordering); an order placed before the
     visit, a U-04 value or not; the field sheet's "or none" wording.
3. Answer key v1.7, made from golden_v1.6 (AIML-3346's), with one fix
   script and its test, uploaded to gs://sellntell-eval-np/golden_v1.7/:
   - topics and event types: MH-002 (answer 7);
     IN-013's topic (answer 8); the event type of IS-010, IS-011, IS-014
     and MH-013 to Meeting, by the confirmed event-type rule (Meeting if
     the rep mentions interacting with anyone, named or not: each note
     records what the customer said or asked). IS-005 and TR-004 stay
     On-site visit (an order placed, a quote given, no interaction
     mentioned).
   - fields, from AIML-3346: IS-014's U-06 spelling; IN-011's and
     MH-002's left-out objections (U-06); TR-001's relative date (U-09)
     and its U-04 per the answer; IN-001's U-07 key, a list written with
     commas, to "; "; orders placed before the visit keyed one way
     (HL-009, HS-012 and HS-014 against IN-008), per the answer.
4. The four summaries the faithfulness judge flags in every repeat (HL-008,
   IS-007, MH-014, and TR-007, which development does not get flagged) are
   read and their cause written down; a prompt fix only where the cause is
   extract()'s.
5. Re-measure: one extract() golden run (3 repeats) against development;
   the agent baseline re-exported on v1.7 (five full runs), since a key
   change makes every agent run against the old baseline INVALID. Then a
   paired extract()-against-agent report for the architect on every
   score, with how many more labelled topics disposition needs to be
   significant (today 27 against 24 of 28 by majority, p = 0.25).
6. Answers 7 and 8 are in. 7: "ownership decided on a different brand" is
   another brand or vendor preferred, code 5 (not 7). 8: other dispensers
   talked about because the current ones are unavailable count as
   discussing the janitorial essentials campaign.

   Key changes for item 3: MH-002's first topic 7 -> 5; IN-013's topic ->
   discussed, code 99 (interest in other options has no code of its own,
   as the code list already says); U-03 follows both.

   Prompt for item 1: answer 7 with a control (a real brand or property
   guideline stays 7); answer 8 with a control (a different product range
   stays not discussed).

   Still open: the item-2 answers. The fix script runs once, after them.

### Acceptance Criteria

1. Answers 3, 7 and 8 are in extract()'s prompt, each with a unit test and
   a control case that must not change (a real brand or property
   guideline stays 7; a different product range stays not discussed); the
   answer on a quote plus another outcome too, with its test.
2. Every item-2 question has a recorded answer (in decisions.md).
3. golden_v1.7 is in the bucket with a manifest listing every edit in
   item 3; each edit matches the answers and the event-type rule; the fix
   script's test passes.
4. HL-008, IS-007, MH-014 and TR-007 each have a written cause for the
   flagged summary.
5. The final extract() run is reported against development on every score;
   every topic, event type and field value it gets wrong has a written
   cause.
6. The agent baseline is re-exported from five full runs on v1.7 and
   committed; the README figures match; the full test suite passes.
7. The paired extract()-against-agent report is shared with the architect,
   with the number of labelled topics disposition needs to be significant.

AIML-3403 (the field story) is created as written; nothing to change.

---

## Teams to Jeremy -- the last three questions (U-04)

> Hi Jeremy, three last ones, all on the Commercial outcome field. Today it
> takes one of four outcomes: Order placed, Quote created, Quote pending
> approval, Return/credit.
>
> 1. When the outcome fits none of the four -- for example "they'll start
>    ordering from us next month" or "they signed up for the rebate
>    program" -- should the field stay empty, or hold the outcome in a few
>    words?
> 2. An order placed before the visit -- for example "checked on the order
>    she placed last week" -- should the field say Order placed, or only
>    for an order placed during the visit?
> 3. The field sheet says the field is an order or a quote "or none". We
>    leave it empty when there is nothing. Is empty fine for the CRM, or
>    does it expect the word "none"?
>
> Something like "1: empty, 2: during the visit only, 3: empty is fine"
> works perfectly. Thanks!
