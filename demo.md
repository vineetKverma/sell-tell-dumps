# AIML-3338 -- your steps

Dev clone: `C:\Developer\sellNtell\sell-n-tell`. Do the steps in order; each ends with
what to send back.

AIML-3195 is merged into master (Jira Done). The dev stash `aiml3559-hold`
holds the AIML-3559 hold work and the untracked `evals/dataset/`,
`tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it (do not drop or pop it).

## Waiting on -- AIML-3403 only (nothing blocks AIML-3338)

Suresh has the Salesforce field questions. If there is no reply yet, add:

> Should we go ahead on this, or check these with the Salesforce team first?

## Now -- AIML-3338: replace the PR description

The PR is open. On the PR: the three dots (top right) -> Edit, clear the
description, paste this, save. One line per bullet, so do not re-wrap it.

```markdown
## What changes

- **Prompt:** `extract()` now states the business's answers (listed below). The agent's prompt does not change.
- **Answer key v1.7:** carries the same answers: 3 topics, 4 event types, 20 field values. It is in the eval bucket; v1.6 is unchanged.
- **Agent baseline:** the same five runs, re-scored on v1.7.
- **Golden-wording check:** no longer reads the app's own commands ("skip", "cancel") as contact names.

## The business's answers

| Subject | Rule |
|---|---|
| Contacts | Every customer person the rep spoke with, one item each. Not the front desk, and not someone named but not reached. If nobody was reached, the person the visit was for. |
| Orders | Placed before the visit: code 10, no commercial outcome. Placed during the visit: code 2, which wins over code 1. |
| Refusals | The reason's code wins over a quote. No fitting reason: code 3. |
| Other brands and vendors | Another brand or vendor preferred: code 5. Under contract elsewhere: code 4. Code 7 only for a stated brand or property guideline. |
| Substitutes | Other models of the campaign's own kind, talked about because the usual ones are unavailable, count as discussed. |

## extract() against the agent (90 golden notes, key v1.7)

| | Agent (5 runs) | extract() (3 repeats) | Only extract() right / only the agent right | p |
|---|---|---|---|---|
| Event type | 82.8 | 96.1 | 14 / 1 | 0.001 |
| Topic status | 92.5 | 99.0 | 9 / 1 | 0.02 |
| Over-claimed topics (lower is better) | 7.1 | 0.3 | | |
| Disposition | 79.3 | 89.7 | 5 / 2 | 0.45 |
| Faithfulness | 77.3 | 87.0 | 15 / 5 | 0.04 |
| P1 field recall | 0 | 93.1 | | |
| P1 value accuracy | no fields saved | 89.8 | | |

The paired columns compare the majority answer per item; p is a sign test. Invented fields: 0.9%. Cost: $4.41 per 1,000 notes, $8.82 from 2027.

## How to read the numbers

- **Disposition:** the gain is not proven; 29 topics are too few.
- **p values:** not corrected for four tests. Corrected, only event type stays below 0.05.
- **Not the same start:** `extract()` was given the answers the key now holds; the agent was not. On key v1.6 the agent had 85.1 for event type and 83.6 for disposition.
- **Same model:** the model under test also helped label the key and judges faithfulness, so its scores may be flattering.
- **Wording chosen on these notes:** this flatters the prompt a little. Summary wording worth about 5 points of faithfulness was left out because it lowered event type.
- **Not in the golden set:** no note has a contract or a refused quote. Those rules were checked on made-up notes only.

## extract() before and after this change (same key)

| | Two runs before | This change |
|---|---|---|
| Event type | 95.3, 96.9 | 96.1 |
| Disposition | 87.4, 89.7 | 89.7 |
| Disposition, key has a real code | 82.1, 84.6 | 97.4 |
| Disposition, key says 99 | 91.7, 93.8 | 83.3 |
| Faithfulness | 88.5, 88.9 | 87.0 |
| P1 field recall | 92.5, 91.7 | 93.1 |

- **Better:** the codes of IN-008 and MH-002 went from always wrong to always right.
- **Not better:** IN-013's code is still wrong. TR-001's later order, right before, is now read as an order placed in 2 of 3 repeats.

## Known limits

- **Misses:** 54 are wrong in most repeats. 34 are the model's, 12 are the same meaning scored as wrong, 4 are event type, topic or code, and 4 are open to question in the key. The largest group is who orders or approves (7). Field prompt and scorer work is AIML-3403.
- **Slow calls:** 1, 10 and 18 of 90 calls took over 10 s in the three repeats, 84 s at most. The same notes and prompt go out each time, so the prompt does not explain the rise. The median is 4.6 s, against 3.2 to 3.5 s before; the longer prompt may be part of that.
- **Code list:** the prompt gives nine code numbers a meaning, while the list is versioned in the bucket. A test holds the repo's list to the prompt. If the bucket's list differs from the repo's, `reference upload` and `reference check` report it but do not refuse it.
- **Not stated in the prompt:** that a later order is code 1 (the one golden note keyed this way, HS-003, is right in every repeat), and what a quote gets when the note records no reaction to it.

## Checks

948 tests pass (1 expected failure), and the golden-wording check finds nothing.
```

## Later (not now)

### Waiting and next

- AIML-3338 after the PR is open: Jira update, then the review.
- AIML-3403 after AIML-3338 (it is measured on key v1.7): on hold until the
  Salesforce team answers the five field questions.
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- Sainitheesh's ask (after AIML-3338): the app must ignore manifest kinds it does
  not know (today a fifth kind stops it at the next restart). Small change in
  reference.py + tests, its own PR to master, before the AIML-3559 rebuild.
- After that: rebuild AIML-3559's sell-n-tell branch on top of it (new files will
  come from poc; the stash `aiml3559-hold` also holds the untracked dataset
  files, so restore those from it, do not drop it). The rebuilt create must
  also set the hold when a retried write turns out to be ours (D-147).
