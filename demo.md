# AIML-3152 -- Jeremy's answers in both prompts, then close

Jeremy answered: a quote the customer asks for, and a quote the rep will
send, are both Create Opportunity. The branch's rule said the opposite ("a
quote to be sent later is not code 1"), in the live agent's prompt too. This
is the last change on the branch: the rule in both prompts, then the runs
that show it, then the reply to Suresh.

## Done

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

## Step 9 -- the reply, then one row in the description

The reply needs to answer point 2 literally: the "will email quote" case is
HS-002, and it was never code 1 on development or in any branch run with a
rule. The table left it out (it listed only rows with a code 1), so one row
goes in.

### The reply (replace the text in the reply box with this, then Save)

```text
All three in the description: "no detectable difference", the quote table, and the rule as it ships (now the product manager's answers 5 and 6, in both prompts). Point 2: the "will email quote" case is HS-002 (key 99): development 99; the branch's quote cue with no rule gave it code 1 in 2 of 3 runs; with a rule, never code 1 (99 in 4 of 5, the fifth lost to the coverage reply; not 1 in both runs on the final rule). So that false code 1 came from the branch's own cue, not development; the table shows what the final rule still gives on other quotes.
```

Do not resolve it: wait for Suresh's "verified".

### The description (one edit)

On the pull request, click Edit. In the quote table, find the row that starts
with `| MH-003 |`. Put the cursor at the end of that row, press Enter, and
paste this one line:

```text
| HS-002 | to be sent, on other products (the case the rule was written for) | 99 | 99 | 99 in 4, the fifth not discussed (coverage reply) | not 1, not 1 | right 3 of 3 |
```

Then save.

Send a screenshot of the posted reply and wait.
