# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 23 -- dev: finish the development merge (one conflict), test, push

The merge stopped on one file, `tests/test_aiml_3013_resilience.py`; the
other three shared files merged on their own. Don't abort. Our change to that
test is three lines: the `EventTypes` import and `event_types=` in its two
`resilient_extract(...)` calls. Take development's version and add those three
lines back. In PowerShell on dev:

```powershell
git checkout --theirs tests/test_aiml_3013_resilience.py
$p = "$PWD/tests/test_aiml_3013_resilience.py"; $t = [IO.File]::ReadAllText($p)
$n = if ($t.Contains("`r`n")) { "`r`n" } else { "`n" }; $imp = "from app.extraction.catalog import Field$n"
([regex]::Matches($t, [regex]::Escape($imp))).Count; ([regex]::Matches($t, '(?m)^\s*client=mock_client(_fast)?,\r?$')).Count
git grep -n "resilient_extract(" -- app tests
```

Expected: `1`, then `2`, and `git grep` lists only the definition in
`app/voice_notes_agent/resilience.py` and the two calls in that test. If any
of this differs, stop and send a screenshot. Otherwise:

```powershell
$t = $t.Replace($imp, $imp + "from app.extraction.extract import EventTypes$n")
$t = [regex]::Replace($t, '(?m)^(\s*)(client=mock_client(?:_fast)?,)(\r?)$', "`$1`$2`$3`n`$1event_types=EventTypes((`"Meeting`",), '- Event type: `"Meeting`".'),`$3")
[IO.File]::WriteAllText($p, $t)
git add tests/test_aiml_3013_resilience.py
git diff --cached origin/development -- tests/test_aiml_3013_resilience.py
```

Expected: exactly three `+` lines (the import and two `event_types=...`
lines) and no `-` line. If so:

```powershell
git commit --no-edit
```

Then the checks:

```powershell
uv run pytest tests -q | Select-Object -Last 1
uv run python -m evals.golden_wording | Select-Object -Last 1
```

```powershell
uvx ruff@0.14.0 check app/extraction/reference.py tests/test_reference_data.py app/extraction/campaigns.py app/extraction/catalog.py app/extraction/dispositions.py
```

```powershell
git diff --stat origin/development -- app/main.py tests/test_aiml_3013_resilience.py evals/agent_eval/cases.py evals/extract_eval/run.py
git log --oneline -4
```

Expected: no failed tests (the count moves with AIML-3014's tests);
`0 lines hold golden wording`; ruff `All checks passed!`; the last diff shows
only our lines in those four files: about +17 main.py, +3
test_aiml_3013_resilience.py, about 19 cases.py, about 77 run.py. Send a
screenshot of it all. Push only after I've checked it:

```powershell
git push
```

## Step 21 -- Bitbucket: open the sell-n-tell PR (after Step 23)

Open the link git printed (or Bitbucket > sell-n-tell > Create pull request):
source `feature/AIML-3195-reference-data`, destination
`development`. Reviewer: Suresh. Paste the title and description below.

**Title**

[AIML-3195] Reference data versioned in Cloud Storage, checked on upload

**Description**

Do not merge until the reference bucket exists and holds v1: the app does not
start without it (see "Before merge").

What changed

- `app/extraction/reference.py` (new): extract()'s four kinds of reference
  data -- the campaign list, the must-capture field catalog, the event types
  with the prompt's rule for choosing one, and the disposition codes -- live
  in a bucket as numbered versions that are never overwritten, with
  `manifest.json` naming the version in use:

      manifest.json                      {"campaigns": "v1", "catalog": "v1", ...}
      campaigns/v1/campaign_topics.csv
      catalog/v1/universal_fields.csv, vertical_fields.csv
      event_types/v1/event_types.yaml
      dispositions/v1/dispositions.yaml

  The app and the extract eval read it through the same `load_reference`.
- App startup (`main.py`): loads it once, first, from
  `SELLNTELL_REFERENCE_BUCKET`, before any background work. A missing
  setting, or a missing, unreadable or malformed file, stops startup with a
  message naming the file. Each bucket call has a 10 s timeout and its retries
  end after 20 s. The versions in use are logged at startup.
- extract(): the event types and their rule come from the reference data (no
  event type is written into `app/extraction`); every result carries the four
  version ids (`reference_versions`), also when the call fails.
  `resilient_extract` passes them through.
- Same prompt and schema: with v1 (`reference_seed/event_types.yaml`, the
  current rule moved out of the code) the prompt and the response schema are
  byte-identical to development's, so no golden re-run.
- One reader per file: the campaign, catalog and disposition parsers now take
  the file's bytes, so the app, the eval and the upload check share them.
- Upload command: `python -m app.extraction.reference upload --store
  gs://<bucket> --campaigns ... --catalog ... --event-types ...
  --dispositions ...` checks every given file, writes each as its next
  version and then points the manifest at it; `check` loads what the manifest
  names, as the app does. Nothing is written unless every file passes. It
  refuses: codes that are not whole numbers of 0 or more, empty labels,
  priorities outside 1-3, empty field names or definitions, a row with a
  priority but no valid field id, event types repeated (case ignored) or
  holding a double quote, a rule longer than 2,000 characters, and a rule
  that does not name every type. Two uploads at once cannot undo each other:
  the manifest is written only if it has not changed since it was read; the
  second is refused and says to run again.
- What it accepts but reports as `NOTE:` lines: campaign rows that name no
  known vertical (32 in the current export, e.g. MKTG) and titles listed
  twice for one vertical (6); codes that differ from the agent's own
  `dispositions.yaml`.
- Extract eval: `--reference` (default: the `SELLNTELL_REFERENCE_BUCKET`
  bucket, or a local folder laid out the same way); the version ids go into
  `summary.json`, the scorecard and every row. The run stops if the
  catalog's fields or priorities differ from the golden set's.
- `.env.example`: `SELLNTELL_REFERENCE_BUCKET`. README: the bucket layout,
  the upload and check commands, and that the agent eval and a local app need
  the setting and read access.

Infra (hds-agent-infra, AIML-3446): the bucket `hds-sellntell-reference-dev`
in prj-hds-np-data (versioning on, uniform access, public access prevention),
read-only (objectViewer) for the dev run account, and the setting in the dev
service's environment. Reviewed; merges after a fix to that repo's master.

Before merge

1. The infra PR is merged and the bucket exists.
2. v1 is uploaded with the command above; `check` loads it.
3. The app starts against the bucket on dev.

Notes for review

- Anyone who can write to the bucket changes the prompt (the event-type rule
  goes in as written). Upload access should stay narrow; reads are the run
  account's only access.
- The app needs the bucket to start although nothing reads the data yet:
  extract() replaces the agent in a later story. On purpose, so a missing
  bucket shows up at deploy rather than in a live session.
- A title's first row is used for a visit whose vertical has no row of that
  title, whatever its own vertical. Unchanged here; changing it changes what
  the model sees, so it is a follow-up with an eval run.
- Going back to an older version is pointing the manifest at its folder.
- The agent's own event-type and disposition lists are left as they are until
  the agent retires.

Tests: 891 passed, 1 xfailed on dev; golden-wording check 0 lines; ruff clean
on the new files. New tests cover the manifest and versions, every refused
input, two uploads at once (also against a mocked bucket), startup stopping
before background work, and the version ids on every record. No test reaches
the network.

After it's open, post on AIML-3195 (Jira):

> PR raised for the reference data in Cloud Storage (versioned files, checked uploads, version ids on every record); reviewed internally, tests pass on dev. Next: merge after the infra PR (AIML-3446) creates the bucket and v1 is uploaded.

And to Suresh on Teams:

> Hi Suresh, the AIML-3195 PR is up for review: extract()'s reference data now comes from a versioned bucket, with checked uploads. It merges only after the infra PR creates the bucket and v1 is in.

Send a screenshot of the open PR.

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

## Next, once Step 18 is back

The story is committed and pushed on dev (fab7b67, no PR yet). After the
bucket check: upload v1 to the bucket, start the app against it, then the
sell-n-tell PR. Those steps come here then.

