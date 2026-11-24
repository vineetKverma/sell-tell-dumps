# AIML-3152 -- Jeremy's answers in both prompts, then close

Jeremy answered: a quote the customer asks for, and a quote the rep will
send, are both Create Opportunity. The branch's rule said the opposite ("a
quote to be sent later is not code 1"), in the live agent's prompt too. This
is the last change on the branch: the rule in both prompts, then the runs
that show it, then the reply to Suresh.

## Done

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

## Step 17 -- FIRST: reply to Suresh's "all three are resolved"

Post this as a reply under his comment:

```text
Thanks. The baseline re-take is on AIML-3338's list in the description ("the re-runs and the agent baseline on the corrected key"). The precedence/no-products comment is answered on behavioral_rules.yaml: both are under Known limits and go to Jeremy first.
```

Then resolve that thread: "all three are resolved" is his verified for it.
Leave the behavioral_rules.yaml thread open until he confirms it too.

Send a screenshot of the posted reply and the resolved thread, and wait.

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

The fixes start on a branch from development after AIML-3152 merges. Before
that, three things to gather, in this order: Step 16 (Jeremy), Step 18
(Suresh), Step 19 (the bucket). Step 17 and Step 10 (the PR) run alongside.

## Step 16 -- four questions to Jeremy (Teams)

His earlier answers covered topics, outcome codes and the event type. Two
of these are about the fields (AIML-3346), two about quote cases his quote
answers leave open (Suresh's fifth comment). Send this as it is:

```text
Hi Jeremy, four questions: two on the CRM fields we fill from a rep's note, two on quotes that your earlier answers leave open.

1. Contact (name, role, whether they order or approve): sometimes the rep went to see someone but did not speak with them, e.g. "Stopped by for Dana, she was off today." Should Dana be recorded as the contact, or is the contact only someone the rep actually spoke with?

2. Next step (action, owner, date) and commercial outcome: a note can have more than one, e.g. "I'll send the price list; she'll check with her manager by Friday", or "Entered an order; submitted a credit case for the missing item." Should we record all of them, or one? If one, which: for next steps the rep's own or the first mentioned; for outcomes, which wins?

3. A quote together with another outcome on the same campaign, e.g. "Gave her a quote for the microwaves, she said it's too pricey", or "...and she ordered 4", or "asked for a quote, but they're contracted elsewhere". Which outcome do we record: Create Opportunity (the quote), or the other one (Pricing concerns, Order Placed, Contracted to a competitor)?

4. A quote where no product is named, e.g. "She needs the quote updated to the new address." If nothing ties it to a planned campaign, should it count toward that campaign as Create Opportunity, or not at all?
```

Send a screenshot of the sent message, and later of his answer.

## Step 18 -- our own decisions, to Suresh (Teams)

These are technical choices, not business meaning, so they are his call. Each
has a recommendation. Send this as it is:

```text
Hi Suresh, AIML-3346 (must-capture field misses): the analysis is done on the last AIML-3152 run. Every one of the 144 wrong, missed or invented values of U-01, U-04, U-06, U-07 and U-09 has a cause: same information but a format or scorer mismatch 70, model 39, key 13, our two rule sets disagree 3, business questions 16 (sent to Jeremy), open 3. Before I start, seven decisions; my recommendation is in brackets.

1. A bare "Will follow up" (no action, no date): a next step (U-09) or not? The key's labelling rule says not, extract()'s prompt says record it. [Not: the business's field sheet says only if explicitly stated.]

2. Next-step owner when the rep is the unstated subject ("Will call credit"): empty or "rep"? The key does both today (7 rows). ["rep", the same rule in the key and the prompt.]

3. U-04 for "Sending Q!": quote created, or not yet? [Quote created: the quote exists.]

4. The scorer finds one text inside the other, so 19 U-01 values it scores right drop an "orders"/"approves" the note states. I would compare U-01, U-06 and U-09 slot by slot (and accept the rep's "me" as "rep"), each rule with a test that a truly different value still fails, and re-score development's run with it so both sides use one scorer. OK? [Yes.]

5. Key corrections: rewrite golden_v1.5 in the bucket (the story says "inside v1.5"), or publish golden_v1.6 the way v1.2 to v1.5 were made? [v1.6, so v1.5 stays what the committed agent baseline was made on.]

6. Any key change makes every agent run INVALID until the baseline is re-scored on that key (agent_eval/run.py checks the key's checksum). Re-score the five baseline runs and re-export in AIML-3346 (saved rows, no model calls), or leave agent runs INVALID until AIML-3338's re-export? [Re-score in AIML-3346.]

7. Who uploads a new key to gs://sellntell-eval-np: can I, or should you?
```

Send a screenshot of the sent message, and later of his answer.

## Step 19 -- what the eval bucket holds (read-only)

Before deciding where the corrected key goes (Step 18, point 5): which key
versions are in the bucket and their files. Read-only: it lists names,
sizes and dates, no file contents.

```powershell
gcloud storage ls gs://sellntell-eval-np/
gcloud storage ls -l gs://sellntell-eval-np/golden_v1.5/
```

Send a screenshot of the output, and wait.
