# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 4 -- GCP facts for the bucket (read-only, creates nothing)

```powershell
gcloud config get-value project
gcloud run services list --format="table(metadata.name,region,spec.template.spec.serviceAccountName)"
gcloud storage buckets list --format="value(name)"
```

Send: the screenshot. The bucket gets created in a later step, with its
settings in one command.
