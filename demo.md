# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 5 -- Teams: FYI to Suresh (if not sent yet; this replaces the earlier text)

> Hi Suresh, FYI on AIML-3195: the reference data gets its own bucket in prj-hds-np-data, not a folder in the eval bucket, so the app's service account never gets read access to the golden notes. Each file version goes in its own folder with a manifest naming the current ones. Sainitheesh asked that the bucket and its access go in through agent-infra, so I'll raise that PR there. Shout if you'd rather do it differently.

## Step 7 -- Teams: the app bucket question (same group)

> Sainitheesh, I went through hds-agent-infra. sell-n-tell is an app (apps/sell-n-tell/app.yaml), and apps can declare BigQuery `datasets` with per-dataset `access`, but not buckets yet; only agents get one (storage_bucket in agent_core). The variable is one line under environments.dev.env, no problem there. For the bucket I'd rather not add roles/storage.objectViewer to runtime_roles, since that reads every bucket in the project, the eval data included.
>
> What I'd need is a `buckets` block in app.yaml that works like `datasets`: Terraform creates the bucket (us-central1, versioning on, uniform access) and grants `service` roles/storage.objectViewer on that bucket only, plus a way to give whoever uploads the files object create on it (the np ML admins group, if that fits).
>
> Is that something your team would add, or should I add it to app_manifest / app_workload / the schema and tests under your review? Either works for me; I just don't want to change the platform modules without you agreeing to the shape.

Send: their reply.

Step 4 (reply to Sainitheesh) is sent; waiting on his answer.
