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

## Now -- AIML-3338 PR: new description, then the reply to Suresh

The fix is pushed as `08a52b6`. Paste in this order, so the reply matches the page.
Do not resolve the thread; wait for Suresh to say verified.

### Part 1 -- PR description: select all, paste this, Save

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
| Orders | Placed before the visit: code 10, no commercial outcome. Placed during the visit: code 2, which wins over code 1. One the customer will place later: not code 2, no commercial outcome. |
| Refusals | The reason's code wins over a quote. No fitting reason: code 3. |
| Program sign-up | A program or rebate sign-up: code 3. |
| Other brands and vendors | Another brand or vendor preferred: code 5. Under contract elsewhere: code 4. Code 7 only for a stated brand or property guideline. |
| Substitutes | Other models of the campaign's own kind, talked about because the usual ones are unavailable, count as discussed. |

The prompt also says that interest alone (looking at a product, liking it, asking about it, taking it to someone else to decide) is code 99. That is not a new answer: `dispositions.yaml` already says so in its comment on code 1.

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

The paired columns compare the majority answer per item; p is a sign test. Invented fields: 0.9% and 1.0%. Cost: about $4.43 per 1,000 notes, about $8.86 from 2027. Median call 3.9 s, p95 6.7 and 7.5 s.

## How to read the numbers

- **Disposition:** the gain is not proven; 29 topics are too few.
- **p values:** not corrected for four tests. Corrected, only event type stays below 0.05.
- **Not the same start:** `extract()` was given the answers the key now holds; the agent was not. On key v1.6 the agent had 85.1 for event type and 83.6 for disposition.
- **Same model:** the model under test also helped label the key and judges faithfulness, so its scores may be flattering.
- **Wording chosen on these notes:** this flatters the prompt, the code 99 sentence most of all. Nine made-up notes (interest, a quote, a refusal, a sign-up, an order and others, 5 repeats each) were all right with it. Summary wording worth about 5 points of faithfulness was left out because it lowered event type.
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

The drop to 40 and 41 came from this PR's prompt, not from noise. An earlier version of this text said neither sentence moved topics off 99; that was read from 3 repeats and was wrong. Two later probes used the golden run's own call (judge off) with 10 repeats per prompt:

| | Key says 99 | Key has a real code | Both |
|---|---|---|---|
| Prompt before this PR (probe 1) | 151/160 | 103/130 | 254/290 |
| Prompt after the first review (probe 1) | 129/160 | 130/130 | 259/290 |
| Prompt after the first review (probe 2) | 135/160 | 129/130 | 264/290 |
| Prompt now (probe 2) | 157/160 | 125/130 | 282/290 |

- **IS-001** (code 1, 9 of 10 in probe 1): mostly "Codes 1 and 2 need the customer's positive response", which made interest look like code 1. Without that line: 3 of 10. The line is gone; a refusal still wins over a quote.
- **IS-002** (not discussed, 8 of 10 in probe 1): the new topic and field rules together with the new code rules; 1 of 10 with either alone.
- **HS-009** (code 3, 2 of 10 in probe 1): none without the refusal sentence. That sentence stays, as it is the business's answer.
- **Now:** IS-001, IS-002, HS-009 and MH-001 are right in all 6 golden repeats.
- **Still wrong at times:** HS-004 gets code 1 in 1 of 3 repeats of each run. IN-013 was right in all 3 repeats of one run and code 1 in all 3 of the other. These are the only topics given a real code where the key says 99.
- **The cost:** IS-010 is marked not discussed in 3 of 6 golden repeats and 5 of 10 in probe 2, as often as before this PR (5 of 10 in probe 1). That is every miss where the key has a real code. In probe 2 this left the new wording at 125 of 130 real codes, under the 127 set as its limit beforehand. It was taken because no topic got a wrong code in exchange.
- The probes were one-off scripts, not in the repo.

## Known limits

- **Contact fallback:** when the rep met only someone with no name and no role and the person the visit was for was out, the contact rule and the "unnamed counts as met" rule meet. On a made-up note of that kind the model is right 7 times in 10. Saying "nobody at all, not even someone unnamed" settles it but turns one-line notes that name nobody into Meetings (event type right 6 of 12 instead of 11 on the two such golden cases), so the wording stays.
- **Misses:** 54 were wrong in most repeats in this PR's first run. 34 are the model's, 12 are the same meaning scored as wrong, 4 are event type, topic or code, and 4 are open to question in the key. The largest group is who orders or approves (7). Field prompt and scorer work is AIML-3403.
- **No call time limit:** `extract()` sets no client timeout. Slow calls in the first run (up to 84 s) did not come back (p95 7.5 s or less since the first review); a time limit goes in before `extract()` is on the live path (AIML-3116).
- **Not stated in the prompt:** that a later order is code 1, and what a quote gets when the note records no reaction to it. Both are left to AIML-3403.

## Checks

949 tests pass (1 expected failure), and the golden-wording check finds nothing.
```

### Part 2 -- the reply

**Comment (reply under Suresh in the catch-all thread):** "Thanks, that answers where each number comes from. One thing is still open ..."
**File:** `app/extraction/extract.py` (lines 228-231)
**Reply:**

> Neither: the drop was real and came from our prompt. The probe makes the same call as the golden run, but 3 repeats were too few and our earlier answer was wrong. With 10 repeats, the prompt before this PR gets 151 of 160 on key-99 and the reviewed one 129.
>
> IS-001 came mostly from "Codes 1 and 2 need the customer's positive response", read as "interest is code 1". HS-009 came from the refusal sentence. HS-004 was wrong once in 10, too rare to pin on a sentence. MH-001 was the model's own "not discussed" (nothing in `rejected`), also once in 10.
>
> Rather than accept the trade, I changed the wording: that line is out, and interest alone is now code 99. Two golden runs of the new prompt give 47 and 44 of 48 on key-99, and 38 and 37 of 39 on real codes. What is left (HS-004, IN-013, IS-010) is in the description.

### Part 3 -- Jira comment on AIML-3338

> Done: fixed the drop on topics that need manual review (code 99) and confirmed it with two golden runs.
> Next: Suresh to verify, then merge.

Tell me "posted" when the three are done.

## Later (not now)

### Waiting and next

- AIML-3338: fix pushed; description and reply to post, then Suresh verifies.
  Resolve each thread after Suresh says verified.
- AIML-3403, on hold until Andy replies (its dev work is in the stash
  `aiml3403-move`; keep it). Still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1) and one golden run.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow).
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- AIML-3581: all replies posted; waiting for Suresh. Resolve each thread after
  he says verified. When it merges, the AIML-3559 branch moves onto master and
  its PR is raised.

### AIML-3559 and AIML-3581 messages (skip any you already sent)

#### Part 1 -- Teams, to Sainitheesh

> Hi Sainitheesh, a question on AIML-3559. The infra part is merged and the ticket is closed, but the other half, the hold on each version file in the sell-n-tell upload command, is not in master yet. It is built and checked on dev (an overwrite is refused). I'll open the sell-n-tell PR for it once AIML-3581 merges, as both change the same file.
>
> Are we allowed to reopen AIML-3559 for this, or should I create a new ticket?

#### Part 2 -- Jira comment (can go now)

AIML-3581:

> Done: second review round pushed (upload options come from the kinds list, a refusal names the missing kind).
> Next: Suresh to verify, then merge.

#### Part 3 -- after Sainitheesh answers

If he says reopen: move AIML-3559 to In Progress and add this comment. If he says
new ticket: leave AIML-3559 as it is and tell me; the story text comes here.

> Reopened: the infra part is merged, but the upload hold is not in sell-n-tell master yet; it is built and checked on dev.
> Next: raise its PR once AIML-3581 is merged, as both change the same file.
