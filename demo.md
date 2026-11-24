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

The fixes start on a branch from development after AIML-3152 merges. Before
that, two more things to gather: Step 15 and Step 16.

## Step 15 -- which "right" values are right only loosely

The scorer counts a value right when one text is inside the other, so a
model value with the name only can pass against a key with name and role.
Before the scorer changes, this counts those values. Read-only, no model
calls, no commit.

```powershell
cd C:/Developer/sellNtell/sell-n-tell
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3152-extract-followup"
Invoke-WebRequest "$raw/tools/field_lenient.py" -OutFile C:/tmp/field_lenient.py -UseBasicParsing
(Get-FileHash C:/tmp/field_lenient.py).Hash.Substring(0, 12)
uv run python C:/tmp/field_lenient.py extract-20261124-010326 --values > C:/tmp/field_lenient.txt
Get-Content C:/tmp/field_lenient.txt
```

- The hash must print `D7C978FF284D` (`C:/tmp/field_causes.py` from Step 12
  must still be there).
- The first block has ids and counts; the part after "values of the flagged
  rows" prints values: screenshots only, do not paste it anywhere else.
- Send screenshots of all of it, then delete the output:
  `Remove-Item C:/tmp/field_lenient.txt`

## Step 16 -- four questions to Jeremy (Teams)

His earlier answers covered topics, outcome codes and the event type. Two
of these are about the fields (AIML-3346), two about quote cases his quote
answers leave open (Suresh's fifth comment). Send this as it is:

```text
Hi Jeremy, four questions: two on the CRM fields we fill from a rep's note, two on quotes that your earlier answers leave open.

1. Contact (name, role, whether they order or approve): sometimes the rep went to see someone but did not speak with them, e.g. "Stopped by for Dana, she was off today." Should Dana be recorded as the contact, or is the contact only someone the rep actually spoke with?

2. Next step (action, owner, date): a note can have more than one, e.g. "I'll send the price list; she'll check with her manager by Friday." Should we record all of them, or one? If one, which: the rep's own, or the first mentioned?

3. A quote together with another outcome on the same campaign, e.g. "Gave her a quote for the microwaves, she said it's too pricey", or "...and she ordered 4", or "asked for a quote, but they're contracted elsewhere". Which outcome do we record: Create Opportunity (the quote), or the other one (Pricing concerns, Order Placed, Contracted to a competitor)?

4. A quote where no product is named, e.g. "She needs the quote updated to the new address." If nothing ties it to a planned campaign, should it count toward that campaign as Create Opportunity, or not at all?
```

Send a screenshot of the sent message, and later of his answer.
