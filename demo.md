# AIML-3152 -- Jeremy's answers in both prompts, then close

Jeremy answered: a quote the customer asks for, and a quote the rep will
send, are both Create Opportunity. The branch's rule said the opposite ("a
quote to be sent later is not code 1"), in the live agent's prompt too. This
is the last change on the branch: the rule in both prompts, then the runs
that show it, then the reply to Suresh.

## Done

- Step 20: AIML-3362 created (return the must-capture fields to the caller,
  off by default), under AIML-2904.
- Step 17: the reply to Suresh's "all three are resolved"; all comments
  answered and the description updated.
- Step 14: Suresh's fifth comment: README committed and pushed (b5d1f1e;
  426 passed, 1 xfailed), reply posted, description replaced. Left
  unresolved until his "verified".
- Step 9: the reply to Suresh's fourth comment posted and the description
  replaced.
- Last commit pushed: bccbfe3 (the quote cues named correctly); 426 passed,
  1 xfailed. The code for AIML-3152 is complete.
- Final commits pushed to the PR: 56ef13e (Jeremy's quote answers in both
  prompts) and 3ad03e5 (review fixes); 426 passed, 1 xfailed.
- Jeremy answered 5-8; Suresh's quote cases read from the existing runs (the
  false code 1s came from the branch's own cue, all on quotes for other
  products; development had none).
- Step 1: the six files (fingerprints matched), 425 passed, 1 xfailed; the
  quote probe (probe-20261123-225611) right in 80 of 80.
- Step 3: the new wording moved IN-008 (code 2 in 9 of 9 with the old rule,
  4 of 10 with the new one).
- Step 2, extract() part: extract-20261123-225849, disposition 27 of 28 by
  majority (development 27), HL-005 now right, IN-008 the one miss.
- Step 4: the same rule in the old "only when" frame: IN-008 code 2 in 7 of
  10 (5 of 10 with the wording now), every quote case right in both; 122 of
  125 against 120 of 125. extract() takes the "only when" frame.
- Step 5: the two files (fingerprints matched), 425 passed, 1 xfailed;
  extract-20261124-010326, disposition 28 of 28 by majority (development 27),
  IN-008 right 2 of 3.
- Step 2 and Step 6: both agent runs PASS (full-20261123-230355,
  full-20261124-014538); HL-005 and MH-006 right in both; code 1 on 2 and 3
  quotes for other products.
- Step 7: committed and pushed on the branch (56ef13e); 425 passed, 1
  xfailed (a first run had the watchdog timing test fail once; it is not one
  of the six files and passed on the re-run).
- Step 7 (local review fixes): six fingerprints matched; HANDOFF.md is not
  in the repo; 426 passed, 1 xfailed; `baseline show` confirms full 85.1 /
  92.0 / 7.8 / 83.6 / 77.3 (5 runs), quick disposition 44.4-77.8 and out of
  the quick verdict.

## Step 10 -- only after Suresh writes "verified" (or approves)

Nothing to do until then. If he asks for anything else, send a screenshot of
his comment first.

When he has verified:

1. Resolve each of his comment threads on the pull request.
2. Click Merge, choose "Squash", and use this commit message:

```text
AIML-3152: evidence by sentence number, the business rules in extract() and the agent's quote rule, answer key v1.5
```

3. In Jira, move AIML-3152 to Done.

Send a screenshot of the merged pull request.

## AIML-3346 (while Suresh reviews; nothing here touches the branch)

Done:

- Step 11: the field-miss count on extract-20261124-010326 against
  development: U-01 145 right of 192, U-04 57 of 73, U-06 5 of 18, U-07 27
  of 42, U-09 48 of 101.
- Step 12: the cause of each miss by fixed rules (field_causes.py); the
  missed and invented rows read against the note.
- Step 13: the 88 rows no rule decided (43 case and field pairs), read
  against the notes. Every one of the 144 misses now has a cause. If
  C:/tmp/field_values.txt is still on dev, delete it:
  `Remove-Item C:/tmp/field_values.txt`
- Step 15: the loose matches: 19 U-01 values scored right drop a stated
  "orders"/"approves" (7 notes); the rest read against the notes. Delete
  the output if still there: `Remove-Item C:/tmp/field_lenient.txt`
- Step 19: the bucket holds golden_v1, golden_v1.2 to golden_v1.5,
  reference, review, synthetic, topup; no golden_v1.6 yet. golden_v1.5 has
  four files: golden_v1.5.manifest.json, golden_v1.evalset.json,
  universal_fields.csv, vertical_fields.csv. golden_v1.6 follows the same
  layout.

Every other question is answered from our own sources (decisions D-102):
the contact is the person the rep came for even when not reached (the
field sheet's U-02); several next steps or outcomes are all recorded; a bare
"Will follow up" is not a next step; the owner is "rep" when the rep does
it; "Sending Q!" is a quote created; the scorer compares slot by slot; the
corrected key is golden_v1.6, uploaded by you; AIML-3346 re-scores the agent
baseline on it. Nothing goes to Suresh.

The fixes start on a branch from development after AIML-3152 merges. Before
that: Step 16 (Jeremy confirms two quote rules; AIML-3338 needs it, not
AIML-3346).

## Step 16 -- two confirmations from Jeremy (Teams)

Our PR replies say these two quote cases go to Jeremy first, and Suresh
called the second the business's call. Both have a planned answer, so this
asks him to confirm, not to decide from scratch. Send this as it is:

```text
Hi Jeremy, two quick confirmations about quotes. Your earlier answers made a quote for a campaign's products "Create Opportunity". These two cases aren't covered by them, and we have a planned answer for each; a yes or no is enough.

1. A quote plus another outcome in the same conversation
Each campaign gets one outcome. Sometimes the note has a quote and something else:
- "Gave her a quote for the microwaves; she said it's too pricey."
- "Gave her a quote for the microwaves, and she ordered 4."
- "She asked for a quote, but they're under contract with another supplier."
Our plan: record the other outcome (Pricing concerns, Order Placed, Contracted to buy from competitor) instead of Create Opportunity, because it says more about where the deal stands. Is that right? If not, which should win?

2. A quote with no product named
Example: "She needs the quote updated to the new address." Nothing in the note says what the quote is for, so we can't tell which planned campaign it belongs to.
Our plan: don't record it against any of the planned campaigns. Is that right? If not, how should we treat it?
```

Send a screenshot of the sent message, and later of his answer.

## Step 21 -- tell Suresh about AIML-3362 (Teams)

Send this as a reply to his message:

```text
Created AIML-3362 for it: a return_fields query parameter on POST /api/sessions, false by default; when true, the must-capture fields go back to the caller with the record. It needs extract() in the live flow (AIML-3116) first.
```

Send a screenshot of the sent message, and later of his answer.
