# AIML-3152 -- Jeremy's answers in both prompts, then close

Jeremy answered: a quote the customer asks for, and a quote the rep will
send, are both Create Opportunity. The branch's rule said the opposite ("a
quote to be sent later is not code 1"), in the live agent's prompt too. This
is the last change on the branch: the rule in both prompts, then the runs
that show it, then the reply to Suresh.

## Done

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
Hi Jeremy, two quick confirmations on outcome codes, following your quote answers:

1. A quote together with another outcome on the same campaign, e.g. "Gave her a quote for the microwaves, she said it's too pricey", "...and she ordered 4", or "asked for a quote, but they're contracted elsewhere". We plan to record the other outcome (Pricing concerns, Order Placed, Contracted to a competitor), not Create Opportunity. OK?

2. A quote where no product or campaign is named, e.g. "She needs the quote updated to the new address." We plan not to count it toward any planned campaign, since nothing ties it to one. OK?
```

Send a screenshot of the sent message, and later of his answer.

## Step 20 -- new Jira story: the must-capture fields back to the caller

Suresh asked (Teams) whether returning the must-capture fields to the
caller, behind a flag that is off by default, is a planned ticket. It is
not: AIML-2962 only moves the UI and WebSocket to the session contract (and
removes the WebSocket's query parameters). Create this story in Jira under
AIML-2904 (Story, 3 points, Backlog, assignee you), and link it: "is
blocked by" AIML-3116, "relates to" AIML-2962 and AIML-3196.

Title:

```text
Return the must-capture fields to the caller when asked (off by default)
```

Description:

```text
extract() fills the must-capture fields for each visit (the fields in must-capture-fields.xlsx: the universal ones and the account vertical's). The caller gets none of them today. A caller that wants them asks when it creates the session: a query parameter on POST /api/sessions, return_fields, false by default, kept in session state with the other session inputs. On the session endpoint, not the WebSocket: AIML-2962 removes the WebSocket's query parameters. Needs AIML-3116 (extract() in the live flow): the fields exist in a live session only then.
```

Acceptance criteria:

```text
1. POST /api/sessions accepts the query parameter return_fields (true or false); missing means false; any other value gets a typed 4xx error.
2. The value is kept in session state and survives a restart (test).
3. With true, the record the caller receives carries the must-capture fields: field id to value, null when the rep did not state it. With false, no field value reaches the caller (a test for each).
4. The WebSocket takes no new query parameter.
5. The README states the parameter, its default and the fields' shape.
```

Send a screenshot of the created story (its key), and wait.

## Step 21 -- the reply to Suresh (Teams), after Step 20

Put the new story's key where it says AIML-XXXX, then send:

```text
Not planned yet: AIML-2962 only moves the UI and WebSocket to the session contract and removes the WebSocket's query parameters, and AIML-3196 changes the session's inputs (account, event, vertical, rep, topics), not what goes back to the caller. I've created AIML-XXXX for it, to follow AIML-3196 since both change POST /api/sessions: a return_fields query parameter on POST /api/sessions, false by default, kept in session state; when true, the must-capture fields go back to the caller with the record, and when false none do. It's on the session endpoint rather than the WebSocket because AIML-2962 removes the WebSocket's query parameters, and it needs extract() in the live flow (AIML-3116) first. OK with that, or would you rather have it on the WebSocket?
```

Send a screenshot of the sent message, and later of his answer.
