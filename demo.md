# AIML-3152 -- closing it, and AIML-3338

No commands on the dev machine. What is left is in Teams, Jira and the pull
request.

## Done

- `development` merged in; review rounds one, two and three fixed
  (`3bc5683`, `15a1bb2`, `1e24a26`); agent baseline from five runs committed
  (`1e24a26`).
- `extract()` re-run on the final code (`extract-20261122-210606`); the 21 of
  28 agent run explained (HS-002, the coverage reply).
- Questions 5 and 6 sent to Jeremy, no reply yet; follow-up story AIML-3338
  created.
- The replies on all of Suresh's comments and the new PR description posted.

## Step 4 -- the two inline replies (if either is missing)

On the pull request, find each comment (both are on files and may show
"Outdated", because the file changed after the comment; Reply still works).
Post only the reply that is not there yet. Do not resolve.

Under "Medium: the disposition limit is set from three identical runs" (on
`evals/baselines/golden_v1.json`):

```text
Option (a): a metric named with --allow-noisy now leaves the verdict even when the runs agree (an unknown name is refused), quick:disposition is out, and two more full runs make five. Full disposition 75.0-85.7, limit 14.4; one new run got 21/28 and the three-run limit flagged it REGRESSION, as you expected (cause in the description).
```

Under "Low: "ft." now never ends a sentence" (on `app/extraction/extract.py`):

```text
Fixed as suggested: "ft." ends a sentence unless a lowercase word follows, so "Pool is 40 ft. Wants heaters." is two; tests for that and the deck case. None of the 90 golden notes splits differently because of sq., ft. or no.
```

## Step 5 -- done: the gap report

Read on this machine against the notes. Three of the misses are business
questions (7-9 below); the rest are model errors that AIML-3338 and a new
field story explain.

## Step 6 -- questions 7, 8 and 9 to Jeremy (Teams, the same chat, one message)

```text
Hi Jeremy, three more, and that's all from our side:

7. From your answer 3 (another brand or vendor preferred = code 5): ownership decided on a different brand of refrigerators instead of ours. Is that 5 (Buying from preferred vendor already) or 7 (Does not meet brand/property guidelines)?

8. The note gives the customer's answer but doesn't say who the rep spoke with ("Not ready to order ice melt", "Order placed for 10 appliances", "Needs help closing out last year's invoices"). Is that a Meeting (the rep talked with the customer) or an On-site visit?

9. The campaign is janitorial and cleaning essentials. The rep and the customer talked about other dispensers (e.g. Spartan dispensers) because the current ones aren't available. Does that count as discussing the campaign?

Something like "7: 5, 8: Meeting, 9: yes" works perfectly. Thanks!
```

## Step 7 -- the AIML-3338 story in Jira (replace the description and the acceptance criteria; 5 points)

**Description**

```text
The product manager's answers to the last questions decide how extract() codes quotes, brand preference, visits where no contact is named, and related products; ten labels in the answer key depend on them. This story applies the answers, corrects the key inside v1.5, and re-measures, so extract() goes into the live flow with the business's rules.

1. Prompt: the answers to questions 5 (the customer asks for a quote on the campaign's products), 6 (the rep offers a quote nobody asked for), 7 ("ownership wants a different brand": code 5 or 7), 8 (the customer's answer is recorded but no contact is named: Meeting or On-site visit) and 9 (other dispensers under a janitorial essentials campaign: discussed or not) go into extract()'s prompt; answer 3 (another brand or vendor preferred = code 5) is stated as well.
2. Answer key, inside v1.5, with a fix script and its test, uploaded to gs://sellntell-eval-np/golden_v1.5/: HL-005 (answer 5); MH-002 (answer 7); the event type of IS-005, IS-010, IS-011, IS-014, MH-013 and TR-004 (answer 8); IS-010's topic (answers 1 and 8); IN-013's topic (answer 9).
3. "Revisit <topic>" notes (IS-010): a focused experiment, only if answer 8 leaves IS-010 not discussed; the wording changes only if its corrected label is not given steadily.
4. The four summaries the faithfulness judge flags in every repeat (HL-008, IS-007, MH-014, and TR-007, which development does not get flagged) are read and their cause written down; a prompt fix only where the cause is extract()'s.
5. Re-measure: one extract() golden run (3 repeats) against development; the agent baseline re-exported on the corrected key (five full runs), since a key change makes every agent run against the old baseline INVALID.
```

**Acceptance criteria**

```text
1. Answers 3 and 5-9 are in extract()'s prompt, each with a unit test and a control case that must not change (a quote for other products; the rep asking for an order).
2. The ten labels match the answers in golden_v1.5 in the bucket; the fix script's test passes.
3. IS-010 gets its corrected label in every repeat of the final golden run, or the cause is written down.
4. HL-008, IS-007, MH-014 and TR-007 each have a written cause for the flagged summary.
5. The final extract() run is reported against development on every score; every topic and event type it gets wrong has a written cause.
6. The agent baseline is re-exported from five full runs on the corrected key and committed; the README figures match; the full test suite passes.
```

## Step 7b -- a new story in Jira: must-capture field accuracy (3 points)

**Title**

```text
extract(): must-capture field misses -- causes and fixes before the live flow saves them
```

**Description**

```text
The live flow will save extract()'s must-capture fields to the CRM (the agent saves none today). On the last golden run (3 repeats, key v1.5) five universal fields carry most of the misses (development misses them as much or more):
- U-09 next step: 39 wrong values and 9 missed, 45 right
- U-01 contact identity: 31 wrong values and 18 missed, 143 right
- U-06 objection and competitor: 11 wrong values and 3 missed, 4 right
- U-07 service issue: 11 wrong values, 28 right
- U-04 commercial outcome: 10 wrong values and 3 missed, 56 right
Some "wrong values" are the scorer's wording rules, some are the model's. This story finds which, case by case, and fixes what is extract()'s.

1. For each of the five fields, every miss classified: the model's value is wrong, the key's value is wrong, or the scorer does not match two equal values.
2. Fixes: prompt or schema wording for model errors; key corrections inside v1.5 for key errors; scorer rules for matching errors, each with a unit test.
3. One extract() golden run against development after the fixes.
```

**Acceptance criteria**

```text
1. Every wrong or missed value of U-01, U-04, U-06, U-07 and U-09 in the last golden run has a written class (model, key or scorer).
2. Each fix has a unit test; key corrections are inside v1.5.
3. The golden run after the fixes reports each field's value accuracy against development; any field still below 80% right has its remaining cause written down.
```

## Step 8 -- after Suresh's "verified": resolve and merge AIML-3152

1. Read each whole thread, then resolve the ones Suresh has verified.
2. Merge with **Squash**, as the earlier PRs; message:
   `AIML-3152: evidence by sentence number, the business rules in extract(), key v1.5`
3. Move AIML-3152 to Done in Jira.

Send a screenshot after the merge.
