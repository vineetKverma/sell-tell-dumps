# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`. Do the steps in order; each
ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed); its steps come
back after AIML-3195.

The AIML-3195 PR is at 0985638 (rounds 1-3 replied; round 4 fix pushed). The dev stash
`aiml3559-hold` holds the AIML-3559 hold work and the untracked
`evals/dataset/`, `tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it.

## Now -- AIML-3195 review round 4 (1 comment)

Fix in poc commit f2833af: a manifest write that failed with a 5xx, 408, 429
or RetryError now says it "may not have been updated (run check ...)"; 403 and
expired credentials keep the firm wording. A 412 on a write of our own that
already landed (same manifest, same file bytes) is no longer reported as a
conflict. Local: 1063 passed, 1 xfailed; ruff clean.

Done on dev: fingerprints match; 927 passed, 1 xfailed; ruff clean; `check`
unchanged; the diff covers 2 files.

Pushed on dev as 0985638.

### 4. Reply

Click "Add comment now", not "Start review" (a review stays hidden until it
is submitted).

> Fixed: 5xx, 429 and RetryError now say "may not have been updated (run check ...)"; 403 and credentials stay firm. A 412 on our own landed write is now checked (same manifest, same file bytes) and not reported as a conflict. Tests cover each.

### 5. Teams (group chat with Bobby and Likhit): ask Likhit to nudge Jeremy

> Thanks Likhit, that worked: Jeremy answered most of it and both stories are unblocked. Two small follow-ups are left, which I sent him in a direct chat (copied below). Could you remind him when you see him? A short answer like "1: yes, 2: the negative one" is all we need. Thanks!
>
> 1. Commercial outcome (one value per visit, separate from Topic Feedback): fill it only when something was ordered or quoted in the visit, e.g. "She ordered 4 microwaves today" → Order placed: 4 microwaves; an order from last week, a future order or a program sign-up → blank. Is that right?
> 2. A quote plus a negative outcome on one topic, which wins? "Gave her a quote; she said it's too pricey" → Pricing concerns, or Create Opportunity? "Under contract with another supplier" → Contracted to buy from competitor, or Create Opportunity?

### 6. Then: Jira, unblock AIML-3338 and AIML-3403

Move each out of Blocked and add the comment.

AIML-3338:

> Unblocked: Jeremy answered Contact (everyone the note names), blank when nothing applies, an order before the visit (Recently Purchased) and the priority of positive outcomes on one topic.
> Next: starts after AIML-3195; two follow-ups with him (a quote plus a negative outcome, the Commercial outcome field) are needed before the key fix script runs.

AIML-3403:

> Unblocked: Jeremy answered U-01 (every contact the note names) and that a blank field is right when nothing applies.
> Next: runs after AIML-3338's key v1.7; his Commercial outcome answer is needed before the U-04 rule.

## Later (not now)

- Rebuild AIML-3559's sell-n-tell branch on top of round 3 (new files will
  come from poc; the stash `aiml3559-hold` also holds the untracked dataset
  files, so restore those from it, do not drop it). The rebuilt create must
  also set the hold when a retried write turns out to be ours (D-147).
- Waiting on Suresh: his "verified" on rounds 1-4 on the AIML-3195 PR (resolve each
  thread only after he says it is verified), and his answer on PRs into
  development getting no build.
- Waiting on Jeremy: the two follow-ups.
- Waiting on Sainitheesh: approval of the AIML-3559 infra PR.
