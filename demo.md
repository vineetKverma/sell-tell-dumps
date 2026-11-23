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

Read on this machine against the notes. Two of the misses are business
questions (7 and 8 below). The event-type misses are already covered by the
rule Jeremy gave (confirmed by Tobi for him in October): Meeting if the rep
mentions interacting with anyone, named or not; otherwise On-site visit. They
are key corrections, not a new question. The rest are model errors that
AIML-3338 and a new field story explain.

## Step 6 -- done: Jeremy answered 7 (another brand preferred, code 5) and 8 (yes)

## Step 6a -- a comment on AIML-3338 in Jira (the description stays)

```text
Answers 7 and 8 are in. 7: "ownership decided on a different brand" is another brand or vendor preferred, code 5 (not 7). 8: other dispensers talked about because the current ones are unavailable count as discussing the janitorial essentials campaign.
Key changes for item 2: MH-002's first topic 7 -> 5; IN-013's topic -> discussed, code 99 (interest in other options has no code of its own, as the code list already says); U-03 follows both.
Prompt for item 1: answer 7 with a control (a real brand or property guideline stays 7); answer 8 with a control (a different product range stays not discussed).
Still open: answers 5 and 6 (quotes). The fix script runs once, after them.
```

## Step 6b -- only if 5 and 6 are still unanswered: a reminder to Jeremy (Teams, the same chat)

```text
Hi Jeremy, the only ones left are 5 and 6 from earlier, both about quotes: 5. the customer asks for a quote on the campaign's products; 6. the rep says they'll send a quote nobody asked for. Is each 1 (Create Opportunity) or 99 (Outcome not covered)? Something like "5: 1, 6: 99" is perfect. Thanks!
```

## Step 7 -- the AIML-3338 story in Jira (replace the description and the acceptance criteria; 5 points)

**Description**

```text
The product manager's answers to the last questions decide how extract() codes quotes, brand preference and related products, and several labels in the answer key depend on them or on the event-type rule already given. This story applies the answers, corrects the key inside v1.5, and re-measures, so extract() goes into the live flow with the business's rules.

1. Prompt: the answers to questions 5 (the customer asks for a quote on the campaign's products), 6 (the rep offers a quote nobody asked for), 7 ("ownership wants a different brand": code 5 or 7) and 8 (other dispensers under a janitorial essentials campaign: discussed or not) go into extract()'s prompt; answer 3 (another brand or vendor preferred = code 5) is stated as well.
2. Answer key, inside v1.5, with a fix script and its test, uploaded to gs://sellntell-eval-np/golden_v1.5/: HL-005 (answer 5); MH-002 (answer 7); IN-013's topic (answer 8); the event type of IS-010, IS-011, IS-014 and MH-013 to Meeting, by the confirmed event-type rule (Meeting if the rep mentions interacting with anyone, named or not): each note records what the customer said or asked. IS-005 and TR-004 stay On-site visit (an order placed, a quote given, no interaction mentioned).
3. The four summaries the faithfulness judge flags in every repeat (HL-008, IS-007, MH-014, and TR-007, which development does not get flagged) are read and their cause written down; a prompt fix only where the cause is extract()'s.
4. Re-measure: one extract() golden run (3 repeats) against development; the agent baseline re-exported on the corrected key (five full runs), since a key change makes every agent run against the old baseline INVALID.
```

**Acceptance criteria**

```text
1. Answers 3 and 5-8 are in extract()'s prompt, each with a unit test and a control case that must not change (a quote for other products; the rep asking for an order).
2. The seven labels in item 2 match the answers and the event-type rule in golden_v1.5 in the bucket; the fix script's test passes.
3. HL-008, IS-007, MH-014 and TR-007 each have a written cause for the flagged summary.
4. The final extract() run is reported against development on every score; every topic and event type it gets wrong has a written cause.
5. The agent baseline is re-exported from five full runs on the corrected key and committed; the README figures match; the full test suite passes.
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
