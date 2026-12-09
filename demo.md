# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 14 -- Bitbucket: last paragraph of the PR description

Replace the "Plan and checks: expected np plan ..." paragraph with:

    Plan and checks: all builds pass on the latest commit. CI (cb-agentops-infra-ci): terraform fmt, validate and test (app_manifest 18 runs, app_workload including the new bucket run), tflint, checkov (one inline skip, CKV_GCP_62) and the python tests. The np plan build (cb-agentops-infra-np-pr-plan) passes; it posted no comment on the PR, so the plan is in its build log. Expected: identity and access no change; workload adds the bucket and its grant and updates the sellntell-dev service with the new variable; prod no change.

## Step 15 -- Teams: Sainitheesh, ready for review

> Hi Sainitheesh, the infra PR is ready for review: all builds pass now. Two more commits since you last looked: the inline checkov skip you picked, and a one-line fix in app_manifest (a release file with both a service image and job images broke coalesce; it now uses merge). The plan build passes but posted no PR comment; the plan is in its build log. The description is updated.

## Step 16 -- optional, while he reviews: the plan from the build log

On the PR, click the cb-agentops-infra-np-pr-plan build, open its log and
search for `Plan:` (one line per stack: identity, workload, access). Send a
screenshot of those lines, plus any `will be created` / `will be updated` /
`will be destroyed` lines for the workload stack. Not blocking.
