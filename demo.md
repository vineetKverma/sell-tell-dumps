# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 5 -- Teams: FYI to Suresh (if not sent yet; this replaces the earlier text)

> Hi Suresh, FYI on AIML-3195: the reference data gets its own bucket in prj-hds-np-data, not a folder in the eval bucket, so the app's service account never gets read access to the golden notes. Each file version goes in its own folder with a manifest naming the current ones. Sainitheesh asked that the bucket and its access go in through agent-infra, so I'll raise that PR there. Shout if you'd rather do it differently.

## Step 12 -- Bitbucket: the build on the pushed branch

hds-agent-infra is pushed (`33896dd`, `acd4a71`). Open
https://bitbucket.org/fm_ebiz/hds-agent-infra/pipelines and look for a run on
`feature/AIML-3195-app-buckets`.

- If there is one: send its result, and for each failed or warning step, the
  log lines around the failure (fmt, `terraform test`, tflint, checkov, pytest,
  and any plan step).
- If there is none: say so; the build may only start on a PR, and I'll give
  you the PR text to open it with.
