# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed); its steps come
back after AIML-3195.

Round 2 fixes are on the branch as 59af7f3 (924 passed, 1 xfailed on dev),
and all round 2 replies are posted. The bucket's other environments and the
upload role are in AIML-3559 (backlog, 3 points); Sainitheesh has the message.
Suresh has his answer about Jeremy's chat.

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

## Step 35 -- "0 builds": ask Suresh

Not ours alone: Suresh's own PR into development (#27) also has 0 builds and
the same two red checks, while the PR into master (#24) has a green build. So
builds seem to run only for PRs into master, and nothing builds a PR into
development. Checked on dev: prj-hds-np-data has no Cloud Build trigger, and its
recent builds belong to another team. Send Suresh (Teams):

> Hi Suresh, PRs into development (mine and your #27) never get a build, so "1+ build passed" can't pass; only PRs into master seem to. Should we merge into development without it, or is there a build to run? Thanks!

Send his answer.

## Step 36 -- AIML-3559: we raise the infra PR (Sainitheesh: "you can raise PR in agent-infra for this, will review")

What changes in the story, from reading hds-agent-infra (D-140):

1. Other environments: the platform already makes one bucket per active
   environment of the app, with the run account's read access. So when
   sell-n-tell gets qa or prod in its app.yaml, the bucket and grant come by
   themselves; the infra PR adds only `SELLNTELL_REFERENCE_BUCKET` under that
   environment's env, and v1 is uploaded there. Which environments
   sell-n-tell has today is in app.yaml on dev (it holds personal emails, so
   it is read there, not copied).
2. The upload role, as written, would not work: IAM only adds access. Per
   Sainitheesh's own terms for AIML-3446, uploads come from the ML admins
   group, which has storage admin on the whole np project, so a narrower role
   on the bucket takes nothing away. Two ways that do work:
   - (a) Recommended: the upload command puts a temporary hold on every
     version file it writes. Cloud Storage then refuses to overwrite or delete
     that file, for any account, until someone removes the hold on purpose.
     This is a code change in sell-n-tell only (no infra), with a test; to be
     checked on dev that the hold is set at upload and an overwrite is
     refused.
   - (b) Move uploads off the ML admins group onto a group without project
     storage admin, then add the bucket roles from the story. This takes away
     access the team uses today, so it's the platform team's call.

Waiting on your choice of (a) or (b); after that, the AIML-3559 description
and AC are updated to match, and the steps come here.

## Next

Left: Suresh verifies rounds 1 and 2 on the PR. Resolve each thread only
after he says it is verified. AIML-3116 steps come here after that.
