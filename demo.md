# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 19b -- dev: the last two checks (Step 19's files and tests are done)

Files, fingerprints, tests (891 passed, 1 xfailed) and the wording check are
done. Paste each block on its own and press Enter after it:

```powershell
uvx ruff@0.14.0 check app/extraction/reference.py tests/test_reference_data.py app/extraction/campaigns.py app/extraction/catalog.py app/extraction/dispositions.py
```

```powershell
Remove-Item -Recurse -Force C:/tmp/ref-v1-check -ErrorAction SilentlyContinue
```

```powershell
uv run python -m app.extraction.reference upload --store C:/tmp/ref-v1-check --campaigns evals/reference/campaign_topics.csv --catalog evals/v1 --event-types reference_seed/event_types.yaml --dispositions app/voice_notes_agent/resources/dispositions.yaml
```

Expected: ruff `All checks passed!`; the upload prints `campaigns v1,
catalog v1, event_types v1, dispositions v1`, then `campaigns 658, fields 65,
event types 3, codes 11`, then two `NOTE: campaigns:` lines (32 rows with no
known vertical; 6 titles listed twice for one vertical). This writes only to
the local folder C:/tmp/ref-v1-check, not the bucket.

Send a screenshot. Do not commit yet.

## Step 16 -- optional, before the merge: the plan from the build log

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

## Next, once Steps 18 and 19 are back

Commit on dev (when told), upload v1 to the bucket, start the app against
it, then the sell-n-tell PR. Those steps come here then.

