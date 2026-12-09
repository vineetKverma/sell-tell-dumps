# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 17 -- Jira: comment on AIML-3446

Edit the existing comment (pencil icon) to, or add a new one:

> Fixed both CI failures (inline checkov skip agreed with Sainitheesh; a one-line app_manifest fix for release files with both a service image and job images); all builds pass and the PR is with Sainitheesh for review. Next: approval and merge, then check the bucket in prj-hds-np-data.

## Step 16 -- optional, while Sainitheesh reviews: the plan from the build log

On the PR, click the cb-agentops-infra-np-pr-plan build, open its log and
search for `Plan:` (one line per stack: identity, workload, access). Send a
screenshot of those lines, plus any `will be created` / `will be updated` /
`will be destroyed` lines for the workload stack. Not blocking.
