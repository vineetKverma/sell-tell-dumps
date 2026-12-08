# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 4a -- The three SellNTell services (read-only, names only)

The list shows three: `sellntell-dev` and `sellntell-private-dev`
(us-central1, both run as sa-sellntell-dev-run) and `sell-n-tell`
(us-east4, the default compute account). For each: the image, when it last
changed, its ingress, and its variable names (never values).

```powershell
foreach ($s in @(@("sellntell-dev","us-central1"), @("sellntell-private-dev","us-central1"), @("sell-n-tell","us-east4"))) {
  "=== $($s[0])"
  gcloud run services describe $s[0] --project prj-hds-np-data --region $s[1] --format="value(spec.template.spec.containers[0].image,metadata.annotations.'run.googleapis.com/ingress',status.conditions[0].lastTransitionTime)"
  gcloud run services describe $s[0] --project prj-hds-np-data --region $s[1] --format="value(spec.template.spec.containers[0].env[].name)"
}
```

Send: the screenshot.

## Step 4b -- Teams: how dev is deployed (group with Dharun and Sainitheesh)

> Hi Dharun, Sainitheesh, a quick question on the dev SellNTell service. I'm on AIML-3195, which moves extract()'s reference data (campaign list, field catalog, event types and disposition codes) into a Cloud Storage bucket the app reads at startup.
>
> Why I'm asking: once it lands, the app needs one new environment variable (the bucket name), and the service account it runs as needs read access to that bucket. Without them the app stops at startup, on purpose, so I want to set both up with you before it merges and not break dev.
>
> 1. How is the dev service deployed today: a gcloud run deploy command, a script or a pipeline? (cloudbuild.yaml in the repo only runs the tests.) Who usually runs it?
> 2. Which Cloud Run service and region is it, and which service account does it run as?
> 3. Where are its environment variables set, so the new one can go there too?
>
> Thanks!

Send: their reply.

## Step 5 -- Teams: FYI to Suresh

> Hi Suresh, FYI on AIML-3195: I'll put the reference data in its own bucket, sellntell-reference-np in prj-hds-np-data (us-central1), not a folder in the eval bucket, so the app's service account never gets read access to the golden notes. Each file version goes in its own folder with a manifest naming the current ones, and Terraform can take the bucket over in AIML-2655. Shout if you'd rather do it differently.
