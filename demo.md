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

## Step 14 -- Bitbucket: the full PR description

Edit the PR description. Replace everything under "What this PR changes"
(down to "Agent details") with the text below; leave "Agent details" and the
template sections after it as they are.

    Apps can now declare Cloud Storage buckets in app.yaml, the same way they declare datasets. sell-n-tell uses it for one bucket holding the reference data its extraction reads at startup (campaign list, field catalog, event types, disposition codes).

    Jira: AIML-3195 (tracked in AIML-3446)
    Environment: dev (np). The prod root gets the same wiring, but no prod resources are created.
    Agents affected: none. Platform (apps) and the sell-n-tell app only.

    Commit 1, platform (no app uses it yet):
    - apps/app.schema.json: buckets.<key>.access[], each {principal, role}. Principal is service, build or job:<name>; role is roles/storage.objectViewer or roles/storage.objectUser only. No other per-bucket settings.
    - app_manifest: one bucket per environment with something live, named hds-<app id>-<key>-<env>; service means that environment's runtime account. Plan-time checks: a job: principal must name a job the app defines, and names must fit in 63 characters.
    - app_workload: google_storage_bucket in var.region with uniform bucket-level access, public access prevention enforced, versioning on, force_destroy = false and the app labels; one google_storage_bucket_iam_member per account and role, on the bucket only.
    - environments/np and environments/prod: pass each app's buckets to its workload and add them to the apps output.
    - Tests: three app_manifest runs with two fixtures, one app_workload run, seven schema tests in tests/test_apps.py.
    - docs/runbooks/app-jobs.md: the buckets row and "Adding a bucket".

    Commit 2, sell-n-tell uses it:
    - apps/sell-n-tell/app.yaml: buckets.reference, read-only (objectViewer) for service; SELLNTELL_REFERENCE_BUCKET: hds-sellntell-reference-dev under dev's env.
    - The app_manifest test checks the dev bucket name, the variable and the grant to sa-sellntell-dev-run.

    Commit 3, checkov:
    - An inline checkov:skip=CKV_GCP_62 (access logging) on the bucket resource, with its reason, agreed with Sainitheesh. Same pattern as the existing inline skips in app_workload (CKV_GCP_84, CKV_GCP_81); the agent buckets carry this check in the baseline. The baseline is not edited.

    Notes:
    - IAM: no new service accounts or project roles. The only grant is objectViewer on the new bucket for sa-sellntell-dev-run. No lead action after merge.
    - No destroys expected, so nothing in allowed-destroys.txt.
    - No uploader grant: the ML admins group already has storage admin in np. The files are uploaded after merge.
    - Existing agent buckets and the eval bucket are not touched.
    - No prevent_destroy: force_destroy = false already stops Terraform deleting a bucket that holds objects.
    - Merge also runs the prod applies, since this changes environments/prod; the prod plan should show no change.

    Plan and checks: expected np plan is identity no change, access no change, workload adds the bucket and its grant and updates the sellntell-dev service with the new variable; prod no change. The actual plan summaries and CI results go here once the builds on the latest commit have run.

## Step 15 -- Bitbucket: the PR's build results (after commit 3)

The hds-agent-infra PR is open with Sainitheesh as reviewer. When the two
Cloud Build runs (`cb-agentops-infra-ci` and `cb-agentops-infra-np-pr-plan`)
have finished, send:

- the result of each run (and the log lines of a failed one),
- the plan comment(s) posted on the PR,
- the three Wiz IaC findings (click "Wiz IaC Scanner").

I'll then give you the plan and check summary to add to the PR description.
