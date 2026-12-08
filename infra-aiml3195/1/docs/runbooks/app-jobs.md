# Runbook: app jobs (Cloud Run job + Cloud Scheduler), the MLOps dashboard sync

**Ticket:** AIML-2969 · **Code:** `jobs` in `apps/<app>/app.yaml`, `terraform/modules/{cloud_run_job,app_job_identity}`,
`apps/mlopsdashboard`

A job is batch work that runs to completion and exits: no port, no load balancer, no hostname, no
Entra. It is declared next to the app's service but is independent of it, so an app can run a job
in an environment where its service does not exist (the MLOps dashboard's sync runs without the UI).

## What exists and who applies it

| Piece | Created by | Needs |
|---|---|---|
| Runtime account `sa-<name>-run` and its project roles | identity pipeline (`np-identity`) on merge | roles in `grantable_project_roles` |
| "apply SA may act as the runtime account" | **Lead**: `scripts/foundation/run.sh np apply access` | the Lead step; the workload apply waits for it |
| `roles/cloudscheduler.admin` for `agentops-tf-apply` | **Lead**, once: `scripts/foundation/run.sh np apply foundation` | before the first job goes live |
| Cloud Run job, Cloud Scheduler entry, the scheduler's role on the job | workload pipeline (`np`) on merge | the grants above |
| Each dataset in `datasets` (created, or in np adopted by import) and the roles listed under its `access`, on that dataset only | workload pipeline | an import block for a dataset that already exists (step 3) |
| Each bucket in `buckets`, one per environment with something live (`hds-<app>-<bucket>-<env>`), and the roles listed under its `access`, on that bucket only | workload pipeline | nothing |

The job runs as its own account, which holds only what the sync code reads and writes: the project
roles `aiplatform.viewer` (list Vertex AI resources) and `bigquery.jobUser` (run queries), and
`bigquery.dataEditor` on the `mlops_monitoring` dataset alone (the `datasets.mlops_monitoring.access`
entry for `job:sync`).

The schedule calls the Cloud Run API as the same account, with a role on this one job. A schedule
that sends env values (`TRIGGERED_BY: scheduler`) needs `roles/run.jobsExecutorWithOverrides`,
because `roles/run.invoker` does not include `run.jobs.runWithOverrides`. Because the job itself
sets no `TRIGGERED_BY`, a run started by hand reports `manual`.

## Taking a job live in np

1. **An image exists.** The app repository's `cd-np.yaml` builds and pushes `sync:<commit>` to
   `us-central1-docker.pkg.dev/prj-hds-np-data/mlops-dashboard/`. Read its digest:
   `gcloud artifacts docker images describe us-central1-docker.pkg.dev/prj-hds-np-data/mlops-dashboard/sync:<commit> --format='value(image_summary.digest)'`
2. **Foundation (once).** `scripts/foundation/run.sh np plan foundation` must show the one added
   binding `agentops-tf-apply` / `roles/cloudscheduler.admin`; then `apply foundation`.
3. **PR.** In `apps/mlopsdashboard/`: create or extend `release.np.yaml` with
   `jobs: {sync: {dev: <registry>/sync@sha256:<digest>}}`, and in `app.yaml` set
   `environments.dev.jobs.sync.stage: live`. While another job or scheduler writes the same
   dataset (the hand-made `mlops-metadata-sync`), also set `schedule: {paused: true}` under that job
   so the new schedule exists but does not fire. The np dataset `mlops_monitoring` already exists
   (the hand-made job created it), so in the same PR adopt it by adding to
   `terraform/environments/np/migration.tf`:

   ```hcl
   import {
     to = module.app_workloads["mlopsdashboard"].google_bigquery_dataset.datasets["mlopsdashboard/mlops_monitoring"]
     id = "projects/${var.gcp_project_id}/datasets/mlops_monitoring"
   }
   ```

   (It cannot be added earlier: an import needs its target in the configuration, which exists only
   once the app has something live.) The PR's np plan comment must show: identity adds the account
   and two project roles; workload imports one dataset (an in-place change of its description and
   labels, never a replace: the location must stay `us-central1`), and adds the job, the scheduler
   entry, the job-level role and the dataset grants; nothing is destroyed.
4. **Merge.** `np-identity-apply` creates the account. `np-workload-apply` then waits (it emails
   the Leads) until a Lead applies the access stack: `scripts/foundation/run.sh np apply access`.
5. **Prove it, by hand first.**
   - `gcloud run jobs execute <job> --region us-central1 --project prj-hds-np-data --wait`
     (the job name is `<app id>-<job>-<env>` unless `job_name` is set).
   - `bq query --use_legacy_sql=false --project_id=prj-hds-np-data 'SELECT sync_run_id, triggered_by, status, start_ts, end_ts, error_message FROM mlops_monitoring.sync_runs ORDER BY start_ts DESC LIMIT 3'`
     The newest row has `triggered_by = manual`, a successful `status` and no `error_message`.
   - `sync_collector_runs` has a row per collector for that `sync_run_id`; check each one's
     `status`, `records_read` and `error_message`.
6. **Hand over the schedule.** Pause the hand-made scheduler
   (`gcloud scheduler jobs pause mlops-metadata-sync-scheduler-trigger --location us-central1 --project prj-hds-np-data`),
   then remove `paused: true` in a PR. After the first scheduled run, check the log of that
   execution reports `triggered_by=scheduler`. Retire the hand-made job and scheduler last, only
   after a scheduled run succeeded.

## Prod (later)

Prod is not bootstrapped, so the prod entries in `app.yaml` stay at `stage: none`. Before the job
can go live there: the prod foundation (including the `cloudscheduler.admin` binding), a `sync`
image in the prod registry through the promotion pipeline, and `jobs.sync.prod` in
`release.prod.yaml`. The job needs no Entra and no certificate. The prod `mlops_monitoring` dataset
needs no hand step: the first prod workload apply creates it from `datasets` (the sync code would
create a missing dataset itself, but that needs a project-level BigQuery permission the job account
does not have, which is why Terraform creates it first).

## Adding a dataset, or giving another account access, later

Edit `datasets` in `apps/<app>/app.yaml` and merge; the workload pipeline applies it.

- A new dataset: add an entry with its `location` and the `access` lines you need. It is created
  in each tier where the app has something live. For a dataset another team owns, set
  `create: false` so only the grant is managed (it must already exist).
- A new reader or writer: add `{principal: ..., role: ...}` under `access`. `service` is the runtime
  account of the app's live services, `build` the app's build account (`sa-<app>-cb`), `job:<name>`
  that job's runtime account. Only `roles/bigquery.dataViewer` (read) and `roles/bigquery.dataEditor`
  (read and write) are offered; a role that can change the dataset's own access list is not.
- An account that is not one of those three (another app's account, a person) is not covered yet;
  that is a change to the schema, not an app file edit.

## Adding a bucket, or giving another account access, later

Edit `buckets` in `apps/<app>/app.yaml` and merge; the workload pipeline applies it.

- A new bucket: add an entry under a short key (lowercase letters and digits) with the `access`
  lines you need. Each environment of the tier with something live gets its own bucket,
  `hds-<app>-<key>-<env>` in `us-central1`, so dev and qa never share data. Uniform access,
  public access prevention, versioning and `force_destroy = false` are fixed by the module, not
  per app: Terraform never deletes a bucket that holds objects.
- A new reader or writer: add `{principal: ..., role: ...}` under `access`. `service` is the runtime
  account of the app's service in that environment (none where only a job runs), `build` the app's
  build account, `job:<name>` that job's runtime account. Only `roles/storage.objectViewer` (read)
  and `roles/storage.objectUser` (read and write) are offered; a role that can change the bucket's
  own access is not.
- Files are put in the bucket by the app team (in np the ML admins group can write to any bucket in
  the project); no uploader principal is granted here.

## When something fails

- **Workload apply waits, then times out.** The access grant is missing: `docs/runbooks/service-account-access.md`.
- **Identity apply: role not grantable.** A role in `runtime_roles` is not in `grantable_project_roles`
  (`terraform/foundation/{np,prod}/variables.tf`); add it there, Lead-applied.
- **Dataset grant fails with 404.** A dataset with `create: false` does not exist yet. Datasets
  Terraform owns are created in the same apply, before their grants.
- **Workload plan wants to create `mlops_monitoring` in np and the apply says it already exists.**
  The np dataset was created by the hand-made job; adopt it with the import block (step 3).
- **Scheduler run fails with PERMISSION_DENIED.** Look at the job's IAM: with `schedule.env` set
  the account needs `roles/run.jobsExecutorWithOverrides`, not `roles/run.invoker`.
- **The job fails in BigQuery with 403.** The account lacks `bigquery.jobUser` (project) or
  `bigquery.dataEditor` (dataset); check both, since the dashboard reports errors as empty tables.
