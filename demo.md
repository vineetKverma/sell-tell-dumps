# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 20 -- dev: commit and push the story (run it when you decide to commit)

Step 19 passed in full on dev (fingerprints, 891 passed, wording, ruff, the
real v1 files). The branch has no PR yet, so pushing changes nothing for
anyone else. Only the story's 17 files go in; the untracked dataset scripts
stay out:

```powershell
git add app/.env.example app/extraction/__init__.py app/extraction/campaigns.py app/extraction/catalog.py app/extraction/dispositions.py app/extraction/extract.py app/main.py app/voice_notes_agent/resilience.py evals/README.md evals/agent_eval/cases.py evals/extract_eval/run.py tests/test_aiml_3013_resilience.py tests/test_extract_eval_runner.py tests/test_extraction.py app/extraction/reference.py reference_seed/event_types.yaml tests/test_reference_data.py
git status --short
```

Expected: 14 `M` and 3 `A` lines staged, the three `??` dataset entries
unchanged. Then:

```powershell
git commit -m "[AIML-3195] Reference data versioned in Cloud Storage, checked on upload"
git push -u origin feature/AIML-3195-reference-data
git log --oneline -1
```

Send a screenshot. The PR waits for Step 18 (the bucket) and the v1 upload.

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

