# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed); its steps come
back after AIML-3195.

Round 2 fixes are on the branch as 59af7f3 (924 passed, 1 xfailed on dev),
and all round 2 replies are posted. AIML-3559's hold is done on dev, not
committed (`feature/AIML-3559-version-holds`: 926 passed, hold check OK, v1
held, `check` unchanged); its PR goes up after AIML-3195 merges.

## Now -- AIML-3559 infra PR: create it and send the link

Done: branch pushed (28c0ec9, tests/test_apps.py passes); the PR form has the
title and the filled template. Left:

1. Under Reviewers add Sainitheesh, then Create.
2. Send Sainitheesh (Teams, with the PR link; he already knows you're raising it):

> Here it is: <PR link>. It adds the bucket setting for qa and prod only; nothing changes today. The overwrite protection is in the sell-n-tell upload command instead (a hold on each version file). Thanks!

Send a screenshot of the PR (and its build when it finishes).

## Later (not now)

- Jira: unblock AIML-3338 and AIML-3403, with these comments.

AIML-3338:

> Unblocked: Jeremy answered Contact (everyone the note names), blank when nothing applies, an order before the visit (Recently Purchased) and the priority of positive outcomes on one topic.
> Next: starts after AIML-3195; two follow-ups with him (a quote plus a negative outcome, the Commercial outcome field) are needed before the key fix script runs.

AIML-3403:

> Unblocked: Jeremy answered U-01 (every contact the note names) and that a blank field is right when nothing applies.
> Next: runs after AIML-3338's key v1.7; his Commercial outcome answer is needed before the U-04 rule.

- Waiting on Suresh: his check of rounds 1 and 2 on the AIML-3195 PR (resolve
  each thread only after he says it is verified), and his answer on PRs into
  development getting no build.
- Waiting on Jeremy: the two follow-ups.
- AIML-3559's sell-n-tell branch: its PR goes up after AIML-3195 merges.
