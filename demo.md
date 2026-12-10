# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 17 -- Jira: comment on AIML-3446

Edit the existing comment (pencil icon) to, or add a new one:

> Fixed both CI failures (inline checkov skip agreed with Sainitheesh; a one-line app_manifest fix for release files with both a service image and job images); all builds pass and Sainitheesh has finished the review. Next: merge once the infra team fixes master, then check the bucket in prj-hds-np-data.

## Step 16 -- optional, while Sainitheesh reviews: the plan from the build log

On the PR, click the cb-agentops-infra-np-pr-plan build, open its log and
search for `Plan:` (one line per stack: identity, workload, access). Send a
screenshot of those lines, plus any `will be created` / `will be updated` /
`will be destroyed` lines for the workload stack. Not blocking.

## Step 18 -- dev, after the infra PR is merged: check the bucket

Don't create the bucket by hand: the workload apply that runs on merge
creates it, and a hand-made one would make that apply fail. Once the
`cb-agentops-infra-np-workload-apply` build for the merge commit is green,
in PowerShell on dev:

    gcloud storage buckets describe gs://hds-sellntell-reference-dev --project prj-hds-np-data --format="yaml(name,location,uniform_bucket_level_access,public_access_prevention,versioning_enabled,labels)"
    gcloud storage buckets get-iam-policy gs://hds-sellntell-reference-dev --format="yaml(bindings)"

Expected: location US-CENTRAL1, uniform access true, public access
prevention enforced, versioning true, the four labels; and a binding of
roles/storage.objectViewer for sa-sellntell-dev-run. Send both outputs.

