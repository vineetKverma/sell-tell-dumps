# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 12 -- Teams: Bobby, add AIML-3446 to the sprint

> Hi Bobby, could you add AIML-3446 to the current sprint? It's the hds-agent-infra change that creates the Cloud Storage bucket AIML-3195 needs; the PR is up and with Sainitheesh for review. Thanks!

## Step 12b -- Jira: comment on AIML-3195

> Loaders done: reference data is read from a versioned bucket at startup, with the version ids on every result. Blocked by AIML-3446 (the bucket in hds-agent-infra, PR in review); next, once it merges: upload v1 of the files and raise the sell-n-tell PR.

## Step 12c -- Jira: comment on AIML-3446

> hds-agent-infra PR raised (two commits: buckets for apps, and sell-n-tell's reference bucket for dev); the plan build passes, CI fails only at checkov on bucket access logging. Next: fix it the way Sainitheesh picks, re-run the builds, then review and merge.

## Step 13 -- Jira: finish AIML-3446

AIML-3446 is created. Two things left on it, if not done yet: link it
"blocks" AIML-3195, and add the hds-agent-infra PR URL as a web link.

## Step 14 -- Bitbucket and Teams: after commit 3 (pushed, 1b07ec8)

If not done yet: in the PR description, replace the checkov note with:

    checkov: the new bucket has an inline checkov:skip=CKV_GCP_62 (access logging) with its reason, agreed with Sainitheesh; the baseline is not edited.

And reply to Sainitheesh in Teams:

> Thanks, pushed the inline skip with its reason; the builds are re-running on the PR.

## Step 15 -- Bitbucket: the PR's build results (after commit 3)

The hds-agent-infra PR is open with Sainitheesh as reviewer. When the two
Cloud Build runs (`cb-agentops-infra-ci` and `cb-agentops-infra-np-pr-plan`)
have finished, send:

- the result of each run (and the log lines of a failed one),
- the plan comment(s) posted on the PR,
- the three Wiz IaC findings (click "Wiz IaC Scanner").

I'll then give you the plan and check summary to add to the PR description.
