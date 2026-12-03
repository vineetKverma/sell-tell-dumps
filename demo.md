# AIML-3338 -- the business's answers, key v1.7, the proof against the agent

Branch: `feature/AIML-3338-answers-key-v17` (dev: from development at
ce3cb31). Every question is with Jeremy (quote plus another outcome; U-01,
he is asking his architect; the three U-04 questions). The key fix, the
golden run and the agent baseline wait for his answers and run once. What
does not depend on him is done first, so nothing is run twice.

## Done

- Step 1: answers 3, 7 and 8 in extract()'s prompt (on dev, not committed):
  828 passed, 1 xfailed; wording 0 lines; probe 12/12.

## To do now (while Jeremy answers)

### Step 2 (dev) -- why the judge flags four summaries (item 4)

Read-only, no model calls, on the AIML-3346 final run. Prints counts only.

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git branch --show-current          # feature/AIML-3338-answers-key-v17
Invoke-WebRequest "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/96b3b64074d28798ea3781935d30d92447833db0/tools/faith_read.py" -OutFile C:/tmp/faith_read.py -UseBasicParsing
fp C:/tmp/faith_read.py
uv run python C:/tmp/faith_read.py extract-20261127-163227
uv run python C:/tmp/faith_read.py extract-20261127-163227 HL-008 IS-007 MH-014 TR-007
```

Expected: the file `50367f03e609` (define `fp` as in Step 1 if the shell is
new). The first run lists the cases flagged in all 3 repeats; the second
prints, for each statement the judge called unsupported, its share of words
in the note and where it comes from. Send the screenshot of the output
only. If needed, `--show` prints the statements: read them on the dev
screen only, never in a screenshot.

### Local (me) -- no dev step until they are ready

- The key v1.7 fix script and its test, with every edit that does not
  depend on Jeremy (MH-002 7 -> 5, IN-013 discussed 99, IS-010 / IS-011 /
  IS-014 / MH-013 to Meeting, IS-014's U-06 spelling, IN-011's and MH-002's
  U-06, TR-001's U-09 date, IN-001's U-07 list). His answers add their
  edits; it runs once.
- The paired extract()-against-agent report, ready to run on the final run,
  with the number of labelled topics disposition needs to be significant.

## After Jeremy answers

1. Record each answer in decisions.md; add its key edits (and any prompt
   rule) to the fix script.
2. Dev: run the fix script once, upload golden_v1.7 to
   gs://sellntell-eval-np/golden_v1.7/.
3. Dev: one extract() golden run (3 repeats); the agent baseline
   re-exported on v1.7 (five full runs); the paired report for Suresh.
4. Commit on dev and open the PR.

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
   - asked, waiting: U-04 outcomes outside its four categories, kept or dropped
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
