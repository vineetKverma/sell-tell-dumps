# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 5 -- Teams: FYI to Suresh (if not sent yet; this replaces the earlier text)

> Hi Suresh, FYI on AIML-3195: the reference data gets its own bucket in prj-hds-np-data, not a folder in the eval bucket, so the app's service account never gets read access to the golden notes. Each file version goes in its own folder with a manifest naming the current ones. Sainitheesh asked that the bucket and its access go in through agent-infra, so I'll raise that PR there. Shout if you'd rather do it differently.

## Step 12 -- Bitbucket: open the hds-agent-infra PR

The builds start only when a PR is opened (Cloud Build, not Bitbucket
Pipelines), so don't use "Run Pipeline". On the branch page click
**Create pull request**, target `master`, reviewer Sainitheesh, and paste:

Title:

    [AIML-3195] Buckets for apps, and sell-n-tell's reference data bucket

Description:

    Apps can now declare Cloud Storage buckets in `app.yaml`, the same way they declare `datasets`. sell-n-tell uses it for one bucket holding extract()'s reference data (campaign list, field catalog, event types, disposition codes), which the app reads at startup.

    **Commit 1: platform (no app uses it yet)**

    - `apps/app.schema.json`: `buckets.<key>.access[]`, each `{principal, role}`. Principal is `service`, `build` or `job:<name>`; role is `roles/storage.objectViewer` or `roles/storage.objectUser` only. No other per-bucket settings.
    - `app_manifest`: one bucket per environment with something live, named `hds-<app id>-<key>-<env>`; `service` means that environment's runtime account. Plan-time checks: a `job:` principal must name a job the app defines, and names must fit in 63 characters.
    - `app_workload`: `google_storage_bucket` in `var.region` with uniform bucket-level access, public access prevention enforced, versioning on, `force_destroy = false` and the app labels; one `google_storage_bucket_iam_member` per account and role, on the bucket only.
    - `environments/np` and `environments/prod`: pass each app's buckets to its workload and add them to the `apps` output.
    - Tests: three app_manifest runs with two fixtures, one app_workload run, seven schema tests in `tests/test_apps.py`.
    - `docs/runbooks/app-jobs.md`: the buckets row and "Adding a bucket".

    **Commit 2: sell-n-tell uses it**

    - `apps/sell-n-tell/app.yaml`: `buckets.reference`, read-only (`objectViewer`) for `service`; `SELLNTELL_REFERENCE_BUCKET: hds-sellntell-reference-dev` under dev's `env`.
    - The app_manifest test checks the dev bucket name, the variable and the grant to `sa-sellntell-dev-run`.

    **Notes**

    - No uploader grant: the ML admins group already has storage admin in np. The files are uploaded after merge.
    - Existing agent buckets and the eval bucket are not touched.
    - No `prevent_destroy`: `force_destroy = false` already stops Terraform deleting a bucket that holds objects.
    - checkov: CKV_GCP_62 (access logging) is expected on the new bucket, the same check the agent buckets carry in the baseline. Not skipped, baseline not edited.

    **Plan and checks**

    Expected np plan: identity and access no change; workload adds the bucket and its grant and updates the sellntell-dev service with the new variable. Prod: no change. I'll add the actual plan summaries and the CI results here once the builds post them.

After it's open, send: the PR page (screenshot is fine) once the builds
have run, the plan comments the pipelines post, and the build status for
each check (and the log lines of any failed one).
