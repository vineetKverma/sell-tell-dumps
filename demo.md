# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed); its steps come
back after AIML-3195.

Round 2 fixes are on the branch as 59af7f3 (924 passed, 1 xfailed on dev),
and all round 2 replies are posted. The bucket's other environments and the
upload role are in AIML-3559 (backlog, 3 points); Sainitheesh has the message.
Suresh has his answer about Jeremy's chat.

## Step 33 -- Jeremy follow-up: sent

One small edit: point 1 lost its closing "Is that right?". Edit the message
and add it after the rebate-program line, so he knows point 1 needs a
yes or no.

## Step 34 -- Jira: unblock AIML-3338 and AIML-3403, with a comment each

Unblocking is right now: most answers are in, and the work can start (after
AIML-3195). The two open answers are needed only for AIML-3338's key fix
script and AIML-3403's U-04 rule, both late in each story.

AIML-3338:

> Unblocked: Jeremy answered Contact (everyone the note names), blank when nothing applies, an order before the visit (Recently Purchased) and the priority of positive outcomes on one topic.
> Next: starts after AIML-3195; two follow-ups with him (a quote plus a negative outcome, the Commercial outcome field) are needed before the key fix script runs.

AIML-3403:

> Unblocked: Jeremy answered U-01 (every contact the note names) and that a blank field is right when nothing applies.
> Next: runs after AIML-3338's key v1.7; his Commercial outcome answer is needed before the U-04 rule.

## Step 35 -- why the PR shows "0 builds": ask Suresh

Checked on dev: prj-hds-np-data has no Cloud Build trigger, and its recent
builds belong to another team's project, submitted by hand (an uploaded
source, no trigger, no branch). Nothing builds sell-n-tell, so the "1+ build
passed" merge check can't pass on its own.

Send Suresh (Teams):

> Hi Suresh, the sell-n-tell PR can't meet the "1+ build passed" merge check: no build has run for it, and there's no Cloud Build trigger for sell-n-tell in prj-hds-np-data. How do PRs here get their build? Is there a trigger elsewhere, or do we run cloudbuild.yaml by hand? Thanks!

Send his answer.

## Next

Left: Suresh verifies rounds 1 and 2 on the PR. Resolve each thread only
after he says it is verified. AIML-3116 steps come here after that.
