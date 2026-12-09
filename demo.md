# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 14 -- Bitbucket: add commit 4 to the PR description (pushed, 6f1d2eb)

If not done yet, under the "Commit 3, checkov:" bullet, add:

    Commit 4, release files:
    - app_manifest read each release file with coalesce(yamldecode(...), {}), which fails when the file holds both a service image and job images (their values have different types). It now uses merge, which takes any shape and still turns an empty file into {}. Found by the new buckets fixture, the first with both; no real app has both today.

## Step 15 -- Bitbucket: the PR's build results (after commit 4)

The hds-agent-infra PR is open with Sainitheesh as reviewer. When the two
Cloud Build runs (`cb-agentops-infra-ci` and `cb-agentops-infra-np-pr-plan`)
have finished, send:

- the result of each run (and the log lines of a failed one),
- the plan comment(s) posted on the PR,
- the three Wiz IaC findings (click "Wiz IaC Scanner").

I'll then give you the plan and check summary to add to the PR description.
