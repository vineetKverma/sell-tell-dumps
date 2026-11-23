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

## Step 5 -- every extract() miss, before any more questions (read-only, minutes)

Before question 7 goes to Jeremy, one read-only report over the last two
golden runs: every case `extract()` gets wrong (event type, topic status,
disposition, faithfulness, fields), on this branch and on `development`. It
shows whether any miss is a business question rather than a model error, so
all questions go to Jeremy in one message. No model calls.

Run in `C:/Developer/sellNtell/sell-n-tell`:

```powershell
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3152-extract-followup"
Invoke-WebRequest "$raw/tools/gap_check.py" -OutFile C:/tmp/gap_check.py -UseBasicParsing
(Get-FileHash C:/tmp/gap_check.py).Hash.Substring(0, 12)
uv run python C:/tmp/gap_check.py extract-20261122-210606 extract-20261116-230453
```

- The hash must be `C3A29FC603F0`.
- The report prints case ids, topic numbers, event types, codes and counts
  only (no note text, no field values, no summaries), so all of it can be
  sent.

Send the whole output and wait. Hold question 7 until then.

## Step 6 -- question 7 to Jeremy (Teams, the same chat; after Step 5)

```text
Hi Jeremy, one more, from your answer 3 (another brand or vendor preferred = code 5). One note says the property's ownership decided on a different brand of refrigerators instead of ours. Is that 5 (Buying from preferred vendor already) or 7 (Does not meet brand/property guidelines)? "7: 5" or "7: 7" works. Thanks!
```

## Step 7 -- the AIML-3338 story in Jira

Replace the title, the description and the acceptance criteria with the text
below. Keep it at 3 points.

**Title**

```text
extract(): apply the business's answers 5-7 and correct the answer key
```

**Description**

```text
The product manager's answers to the last three questions decide how extract() codes quotes and brand preference, and four labels in the answer key depend on them. This story applies the answers, corrects the key inside v1.5, and re-measures, so extract() goes into the live flow with the business's rules.

1. Prompt: put the answers to question 5 (the customer asks for a quote on the campaign's products), question 6 (the rep offers a quote nobody asked for) and question 7 ("ownership wants a different brand": code 5 or 7) into extract()'s prompt, and state answer 3 (another brand or vendor preferred = code 5).
2. Answer key, inside v1.5: HL-005 follows answer 5; IS-010 becomes not discussed (answer 1: discussed only if someone at the customer was spoken to about it); MH-002 follows answer 7. Fix script with its test; upload to gs://sellntell-eval-np/golden_v1.5/.
3. "Revisit <topic>" notes (IS-010): a focused experiment; change the wording only if IS-010's corrected label is not given steadily.
4. Re-measure: one extract() golden run (3 repeats) against development; the agent baseline re-exported on the corrected key (five full runs), since a key change makes every agent run against the old baseline INVALID.
```

**Acceptance criteria**

```text
1. Answers 3, 5, 6 and 7 are in extract()'s prompt, each with a unit test and a control case that must not change (a quote for other products; the rep asking for an order).
2. HL-005, IS-010 and MH-002 match the answers in golden_v1.5 in the bucket; the fix script's test passes.
3. IS-010 gets its corrected label in every repeat of the final golden run, or the cause is written down.
4. The final extract() run is reported against development on every score; every topic it gets wrong has a written cause.
5. The agent baseline is re-exported from five full runs on the corrected key and committed; the README figures match; the full test suite passes.
```

## Step 8 -- after Suresh's "verified": resolve and merge AIML-3152

1. Read each whole thread, then resolve the ones Suresh has verified.
2. Merge with **Squash**, as the earlier PRs; message:
   `AIML-3152: evidence by sentence number, the business rules in extract(), key v1.5`
3. Move AIML-3152 to Done in Jira.

Send a screenshot after the merge.
