# Your steps

Dev clone: `C:\Developer\sellNtell\sell-n-tell`. Do the steps in order; each ends with
what to send back.

AIML-3195 is merged into master (Jira Done). The dev stash `aiml3559-hold`
holds the AIML-3559 hold work and the untracked `evals/dataset/`,
`tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it (do not drop or pop it).

## Waiting on -- AIML-3403 only (nothing blocks AIML-3338)

Suresh has the Salesforce field questions. If there is no reply yet, add:

> Should we go ahead on this, or check these with the Salesforce team first?

## Now -- PR 28 (AIML-3338): answer Suresh's new comment

No code change, no run, no commit. Two parts, in this order.

### Part 1 -- PR 28 description: select all, paste this, Save

```markdown
## What changes

- **Prompt:** `extract()` now states the business's answers (listed below). The agent's prompt does not change.
- **Answer key v1.7:** carries the same answers: 3 topics, 4 event types, 20 field values. It is in the eval bucket; v1.6 is unchanged.
- **Agent baseline:** the same five runs, re-scored on v1.7.
- **Eval runner:** an `extract_eval` run with codes stops INVALID (exit 2) before any call when the reference data's codes differ from the repo's `dispositions.yaml`, since the prompt's code rule names codes by meaning.
- **Golden-wording check:** a contact named like the voice agent's "skip" intent is not read as a name when it is the first word of a Python comment outside `app/extraction/` ("# 1. Skip in ..."); it still is anywhere else on that line, in every other line and file, and anywhere under `app/extraction/`.

## The business's answers

| Subject | Rule |
|---|---|
| Contacts | Every customer person the rep spoke with, one item each. Not the front desk, and not someone named but not reached. If nobody was reached, the person the visit was for. |
| Orders | Placed before the visit: code 10, no commercial outcome. Placed during the visit: code 2, which wins over code 1. One the customer will place later: not code 2, no commercial outcome (the business says code 1; not in the prompt yet, AIML-3403). |
| Refusals | The reason's code wins over a quote. No fitting reason: code 3. |
| Quotes and other seller actions | A quote for the topic's products (given, asked for or to be sent): code 1 unless the customer refuses it. Any other seller action alone, such as sharing pricing, does not count. This is our reading of two answers together; the second half is not in the prompt (see HS-004 under Known limits). |
| Program sign-up | A program or rebate sign-up: code 3. |
| Other brands and vendors | Another brand or vendor preferred: code 5. Under contract elsewhere: code 4. Code 7 only for a stated brand or property guideline. |
| Substitutes | Other models of the campaign's own kind, talked about because the usual ones are unavailable, count as discussed. |

The prompt also says that interest alone is code 99. `dispositions.yaml` says that in its comment on code 1. The four examples in the prompt (looking at a product, liking it, asking about it, taking it to someone else to decide) are our reading, not an answer from the business. The last one follows how HS-009 is keyed.

## extract() against the agent (90 golden notes, key v1.7)

| | Agent (5 runs) | extract() (2 runs, 3 repeats each) | Only extract() right / only the agent right | p |
|---|---|---|---|---|
| Event type | 82.8 | 96.7 | 13 / 2 | 0.007 |
| Topic status | 92.5 | 99.6 | 9 / 1 | 0.022 |
| Over-claimed topics (lower is better) | 7.1 | 0.0 | | |
| Disposition | 79.3 | 95.4 | 5 / 2 | 0.45 |
| Faithfulness | 77.3 | 89.8 | 15 / 6 | 0.078 |
| P1 field recall | 0 | 93.4, 94.2 | | |
| P1 value accuracy (last repeat of each run) | no fields saved | 91.4, 87.1 | | |

The paired columns compare the majority answer per item; an item right in exactly half its repeats counts as wrong (`extract()` on IN-013 and IS-010). p is a sign test. Invented fields: 0.9% and 1.0%. Cost: about $4.43 per 1,000 notes, about $8.86 from 2027. Median call 3.9 s, p95 6.7 and 7.5 s.

## How to read the numbers

- **Disposition:** the gain is not proven; 29 topics are too few.
- **p values:** not corrected for four tests. Corrected, only event type stays below 0.05.
- **Not the same start:** `extract()` was given the answers the key now holds; the agent was not. On key v1.6 the agent had 85.1 for event type and 83.6 for disposition.
- **Same model:** the model under test also helped label the key and judges faithfulness, so its scores may be flattering.
- **Wording chosen on these notes:** this flatters the prompt, the code 99 sentence most of all. Nine made-up notes (interest, a quote, a refusal, a sign-up, an order and others, 5 repeats each) were all right with it, but also without it, so they show no gain. The same holds for the quote notes in probe 3 below. One made-up note there does show a loss ("come back to it", in that section). Summary wording worth about 5 points of faithfulness was left out because it lowered event type.
- **Not in the golden set:** no note has a contract or a refused quote. Those rules were checked on made-up notes only; the contract one before the last wording change, which did not touch its sentence.

## extract() before this PR and now (same key, v1.7)

| | Before this PR (2 runs) | First run of this PR | After the first review | Now (2 runs) |
|---|---|---|---|---|
| Event type | 95.3, 96.9 | 96.1 | 95.0 | 97.3, 96.1 |
| Disposition | 87.4, 89.7 | 89.7 | 92.0 | 97.7, 93.1 |
| Disposition, key has a real code | 32/39, 33/39 | 38/39 | 39/39 | 38/39, 37/39 |
| Disposition, key says 99 | 44/48, 45/48 | 40/48 | 41/48 | 47/48, 44/48 |
| Faithfulness | 88.5, 88.9 | 87.0 | 87.8 | 90.4, 89.3 |
| P1 field recall | 92.5, 91.7 | 93.1 | 93.6 | 93.4, 94.2 |

## The topics the key says are 99

The drop to 40 and 41 came from this PR's prompt, not from noise. An earlier version of this text said neither sentence moved topics off 99; that was wrong. Three later probes used the golden run's own call (judge off) with 10 repeats per prompt:

| | Key says 99 | Key has a real code | Both |
|---|---|---|---|
| Prompt before this PR (probe 1) | 151/160 | 103/130 | 254/290 |
| Prompt after the first review (probe 1) | 129/160 | 130/130 | 259/290 |
| Prompt after the first review (probe 2) | 135/160 | 129/130 | 264/290 |
| Prompt now (probe 2) | 157/160 | 125/130 | 282/290 |
| Prompt now (probe 3) | 155/160 | 126/130 | 281/290 |
| Prompt now (golden runs) | 91/96 | 75/78 | 166/174 |

- **IS-001** (code 1, 9 of 10 in probe 1): mostly "Codes 1 and 2 need the customer's positive response", which made interest look like code 1. Without that line: 3 of 10. The line is gone; a refusal still wins over a quote. Right in all 6 golden repeats now.
- **IS-002** (not discussed, 8 of 10 in probe 1): the new topic and field rules together with the new code rules; 1 of 10 with either alone. Right in all 6 golden repeats now.
- **HS-009** (code 3): 2 of 10 with the refusal sentence, 0 of 10 without; too few to name a cause. That sentence stays, as it is the business's answer. Right in all 6 golden repeats now.
- **HS-004 is a new miss:** never wrong before this PR (0 of 16 repeats, and 0 of 30 in probe 3), code 1 in 7 of 46 now (2 of 10 in probe 2, 2 of 6 in the golden runs, 3 of 30 in probe 3). The note only says that pricing was shared; the model probably reads it as a quote given. The key's 99 follows the business's rule that a seller action alone, with no positive response from the customer, does not count. A clause for it was tried and costs more than it fixes (next section).
- **IN-013 is not settled:** code 1 in 0 of 10 in probe 2, 4 of 10 in probe 3 and 3 of 6 golden repeats, all in one run. For the prompt as it is now, the golden runs' 91/96 is the number to use, not a probe's.
- **IS-010 is the cost:** the model answers not discussed in 3 of 6 golden repeats, 5 of 10 in probe 2 and 14 of 30 in probe 3; before this PR 5 of 10 and 18 of 30. That is every miss where the key has a real code. The prompt after the first review had it right 20 times in 20, so the last wording change gave that back. Either half of the change does it: the interest sentence added on its own (10 of 10 wrong), or the positive-response line taken out on its own (18 of 30). In the prompt as it is now, the interest sentence is not the cause: 14 of 30 with it, 18 of 30 without. The note says nothing about interest; it is two short fragments, and small wording changes in the code rule move it between 0 and 28 of 30.
- **How the wording was chosen:** probe 2 compared three wordings. None met both limits set beforehand; this one got 125 of 130 real codes against a limit of 127. It was taken because no topic with a real code got a wrong code in exchange. Its lead over the next wording (157 to 151 on key-99) is within the spread: the same prompt moved 6 items between the two probes.
- **Not explained:** a first codes probe (3 repeats, earlier wordings of this prompt) read 43 and 44 of 48, above every block of 3 repeats in probe 1 (37, 40, 39; those blocks are for the prompt after the first review, so not the same wording).
- **To repeat the counts:** `uv run python -m evals.extract_eval.run --model gemini-3.8-flash --thinking low --allow-labelling-model --dispositions --repeats 10 --reference gs://<bucket>` at any commit of this PR; the scorecard prints both counts (this also runs the judge). The three probe scripts are attached to this PR, not in the repo, because they swap sentences of one version of the prompt: `key99_probe.py` and `key99_fix_probe.py` run at `ad5cce2`, the commit before the last wording change; `quote_order_probe.py` runs at `51ea411` with `key99_probe.py` in the same folder.

## The interest sentence, the quote rule and shared pricing (probe 3)

Two additions to the prompt were tried, alone and together: "(a quote for the topic's products is still code 1)" after the interest sentence, and "Sharing a price or a price list is not a quote." after the quote rule. The pass rule was fixed before the run. 0 of 2,360 calls failed.

| Prompt | Key says 99 | Key has a real code | HS-004 given code 1 | IS-010 not discussed | IS-002 not discussed |
|---|---|---|---|---|---|
| Before this PR | not run | not run | 0/30 | 18/30 | not run |
| Now, without the interest sentence | not run | not run | 0/30 | 18/30 | not run |
| Now | 155/160 | 126/130 | 3/30 | 14/30 | 0/10 |
| Now, with the quote words | 154/160 | 116/130 | 0/30 | 28/30 | 3/10 |
| Now, with the price sentence | 150/160 | 123/130 | 0/30 | 18/30 | 8/10 |
| Now, with both | 150/160 | 130/130 | 0/30 | 0/30 | 4/10 |

- **A quote still wins over interest.** Made-up notes, 10 repeats each: the customer asks for a quote, takes a given quote to the owner, or has a sent quote waiting on a manager's approval. All are code 1 in 10 of 10, with and without the interest sentence.
- **A price asked for is code 99, not 1.** "She asked what they would cost": 99 in 10 of 10 now, 9 of 10 without the sentence and 9 of 10 before this PR. The script listed 1 as the expected answer (shown, not scored). The business's answer names a quote asked for; whether a price asked for counts as one is our reading, not the business's.
- **The IS-010 drop shows on a second note of the same shape.** A made-up two-line note, written like IS-010, that ends "Come back to hand dryers." (code 3 expected; shown, not scored) is marked not discussed in 6 of 10 now, 4 of 10 without the interest sentence, 1 of 10 before this PR and 0 of 10 with both additions.
- **Neither addition is taken.** Against the limits set beforehand:
  - **Quote words:** fail on real codes without IS-010 (115 of 120, limit 117), on IS-010, on IS-002, and on HS-003 (99 instead of 1 in 4 of 10).
  - **Price sentence:** fails on IS-002.
  - **Both:** fails only on IS-002.
  - **Now:** passes, with HS-004 exactly at its limit (3 of 30). One limit is "no topic wrong 3 of 10 more often than now", which the current prompt cannot fail, so the rule favours it.
  - HL-010 was also wrong once in 10 with the quote words (99) and once with the price sentence (not discussed).
- **"Both" is a close call.** Against the current prompt it removes the IS-010 drops (14 of 30 to 0) and the HS-004 wrong codes (3 of 30 to 0), and adds IS-002 drops (0 to 4 of 10) and IN-013 wrong codes (4 to 6 of 10; IN-013 is unstable). The totals are level (280 of 290 against 281). By the reason used for the last wording change (a dropped topic is not a wrong code) it could have been taken. The difference is the total: that change raised it from 264 to 282 of 290 in the same probe, while "both" does not raise it. It also failed a limit set before the run, and taking it would need new golden runs. AIML-3403 tries it first.
- **The other golden notes that mention a quote** (14 notes with no coded topic, IS-009 among them, 5 repeats): no topic was wrong with any of the four prompts they were run on. The script prints only topics that were wrong, so these notes have no lines in its output.

## Known limits

- **Shared pricing read as a quote (HS-004):** code 1 where the key says 99, in 7 of 46 repeats; 0 of 46 before this PR. A wrong code like this one is not sent to manual review. The one-sentence fix makes IS-002 a dropped topic in 8 of 10, so it is not in this PR; AIML-3403 changes the prompt again and tries it there.
- **Topics dropped as not discussed (IS-010, IS-002):** this is the model's own answer: it says `not_discussed` or leaves the topic out (the saved runs cannot tell which). It is not the evidence check turning a discussed topic into `unconfirmed`. The golden runs have no `unconfirmed` topic, probes 1 and 2 recorded `not_discussed`, never `unconfirmed`, and in both notes any sentence the model could cite passes the check. So `extract()` does not flag these topics, and loosening the evidence rule would not bring them back; AIML-3403 should look at the prompt instead. Probe 3 counts the two statuses together, so its golden numbers alone do not show this.
- **Contact fallback:** when the rep met only someone with no name and no role and the person the visit was for was out, the contact rule and the "unnamed counts as met" rule meet. On a made-up note of that kind the model is right 7 times in 10. Saying "nobody at all, not even someone unnamed" settles it but turns one-line notes that name nobody into Meetings (event type right 6 of 12 instead of 11 on the two such golden cases), so the wording stays.
- **Misses:** 54 were wrong in most repeats in this PR's first run. 34 are the model's, 12 are the same meaning scored as wrong, 4 are event type, topic or code, and 4 are open to question in the key. The largest group is who orders or approves (7). Field prompt and scorer work is AIML-3403.
- **No call time limit:** `extract()` sets no client timeout. Slow calls in the first run (up to 84 s) did not come back (p95 under 8 s in every golden run since); a time limit goes in before `extract()` is on the live path (AIML-3116).
- **Codes check in the eval only:** the app does not compare the reference data's codes with the ones the prompt names. It needs that check before `extract()` is on the live path (AIML-3116).
- **Not stated in the prompt:** that a later order is code 1, and what a quote gets when the note records no reaction to it (a made-up note of that kind is code 1 in 10 of 10). Both are left to AIML-3403.

## Checks

949 tests pass (1 expected failure), and the golden-wording check finds nothing.
```

### Part 2 -- PR 28: one reply

If the earlier version is already posted, edit it and paste this over it.

**Comment:** "On IS-010 and IS-002, and why the HS-004 fix can't be tried cleanly ..."
**File:** none (general comment)
**Reply:**

> Thank you, that was worth checking. It's (a): the model says `not_discussed` or leaves the topic out (the saved runs can't tell which), and it is never `unconfirmed`. In both notes, any sentence the model could cite passes `grounded`. So your earlier point stands: `extract()` doesn't flag these. The code doesn't change, and the description now says this under "Known limits" for AIML-3403.

Do not resolve the thread; wait until Suresh says verified.
Tell me "all done" when both are posted.

## After that -- PR 29 (AIML-3581), if not merged yet

1. PR 29: resolve every thread that still shows a Resolve button. One is Suresh's nit
   on `reference.py` ("Following up on the earlier annotation thread ..."). Suresh asked
   for the open threads to be resolved, and this one is confirmed fixed.
2. PR 29 (AIML-3581): wait for the green tick next to Suresh's name, then Merge. If
   Bitbucket shows a failed check or asks for another approval, send a screenshot.
   If the tick does not come, Teams message to Suresh:

> Hi Suresh, thank you for the review on AIML-3581. The threads are resolved, but the PR doesn't show your approval yet. Could you please click Approve when you get a chance?

3. After the merge, comment on AIML-3581 and move it to Done:

```text
Done: merged to master; a manifest kind this version does not read is kept, not refused.
Next: nothing left here; the upload hold follows in AIML-3586.
```

## Later (not now)

### Waiting and next

- AIML-3338: waiting for Suresh after the replies. Resolve each thread after Suresh
  says verified.
- AIML-3403, on hold until Andy replies (its dev work is in the stash
  `aiml3403-move`; keep it). Still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1, pricing shared with no
  reaction is 99: HS-004) and one golden run. Try the quote words and the price sentence
  together first: they fix HS-004, IS-010 and the made-up "come back to it" note but drop IS-002 4 of 10.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow). It adds the app's check that the reference codes
  match the ones the prompt names, and a client time limit.
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- AIML-3586: after AIML-3581 merges, the hold branch becomes `feature/AIML-3586-holds`, moves onto master and
  its PR is raised.
