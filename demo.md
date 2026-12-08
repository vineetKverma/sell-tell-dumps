# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 13 -- Jira: finish AIML-3446

AIML-3446 is created. Two things left on it, if not done yet: link it
"blocks" AIML-3195, and add the hds-agent-infra PR URL as a web link.

## Step 14 -- Teams: Sainitheesh's reply on the checkov finding

The CI build fails only at checkov, on CKV_GCP_62 for the new bucket (asked
him to pick (a) inline skip or (b) a log bucket). Send: his reply. The fix is
then a third commit on the same branch, and the builds re-run.

## Step 15 -- Bitbucket: the PR's build results (after the fix)

The hds-agent-infra PR is open with Sainitheesh as reviewer. When the two
Cloud Build runs (`cb-agentops-infra-ci` and `cb-agentops-infra-np-pr-plan`)
have finished, send:

- the result of each run (and the log lines of a failed one),
- the plan comment(s) posted on the PR,
- the three Wiz IaC findings (click "Wiz IaC Scanner").

I'll then give you the plan and check summary to add to the PR description.
