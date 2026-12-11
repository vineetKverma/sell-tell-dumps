# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 21 -- Bitbucket: open the sell-n-tell PR

Open the link git printed (or Bitbucket > sell-n-tell > Create pull request):
source `feature/AIML-3195-reference-data` (f0d3350), destination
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

Tests: 891 passed, 1 xfailed on dev, with the latest development (AIML-3014) merged in; golden-wording check 0 lines; ruff clean
on the new files. New tests cover the manifest and versions, every refused
input, two uploads at once (also against a mocked bucket), startup stopping
before background work, and the version ids on every record. No test reaches
the network.

After it's open, post on AIML-3195 (Jira):

> PR raised for the reference data in Cloud Storage (versioned files, checked uploads, version ids on every record); reviewed internally, tests pass on dev. Next: merge after the infra PR (AIML-3446) creates the bucket and v1 is uploaded.

And to Suresh on Teams:

> Hi Suresh, the AIML-3195 PR is up for review: extract()'s reference data now comes from a versioned bucket, with checked uploads. It merges only after the infra PR creates the bucket and v1 is in.

Send a screenshot of the open PR.

## Step 22 -- dev: upload v1 to the bucket, then start the app on it

The bucket is up (Step 18 passed: US-CENTRAL1, uniform access, public access
prevention enforced, versioning on, the four labels, objectViewer for
sa-sellntell-dev-run). This puts the same v1 files you checked in Step 19
into it, with your own login. In PowerShell on dev:

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git switch feature/AIML-3195-reference-data
git status --short
git log --oneline -1
gcloud storage ls gs://hds-sellntell-reference-dev
uv run python -m app.extraction.reference upload --store gs://hds-sellntell-reference-dev --campaigns evals/reference/campaign_topics.csv --catalog evals/v1 --event-types reference_seed/event_types.yaml --dispositions app/voice_notes_agent/resources/dispositions.yaml
gcloud storage ls -r gs://hds-sellntell-reference-dev
uv run python -m app.extraction.reference check --store gs://hds-sellntell-reference-dev
(Get-Content app/.env) -contains "SELLNTELL_REFERENCE_BUCKET=hds-sellntell-reference-dev"
```

Expected:

- `git status` shows no changed tracked files; the last commit is f0d3350.
- The first `ls` prints nothing (the bucket is empty). If it lists
  anything, stop and send it.
- The upload prints `gs://hds-sellntell-reference-dev: campaigns v1, catalog
  v1, event_types v1, dispositions v1`, then `campaigns 658, fields 65,
  event types 3, codes 11`, then the two `NOTE: campaigns:` lines, as in
  Step 19. If it prints `ERROR:` (for example 403, no write access), stop
  and send it.
- `ls -r` shows `manifest.json` and the five files under `campaigns/v1/`,
  `catalog/v1/`, `event_types/v1/`, `dispositions/v1/`.
- `check` prints the same lines as the upload.
- The last line prints `True`. If `False`, add the line
  `SELLNTELL_REFERENCE_BUCKET=hds-sellntell-reference-dev` at the end of
  app/.env, save, and run that line again.

Then start the app:

```powershell
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Expected: a log line `Reference data loaded: campaigns v1, catalog v1,
event_types v1, dispositions v1`, then `Application startup complete`. Stop
it with Ctrl+C. If it prints `Startup stopped: reference data:`, send that.

Send a screenshot of each part.

## Next, once Step 22 is back

The PR's two "before merge" conditions (bucket created, v1 uploaded and the
app starts on it) are then met: a short PR comment, Jira and Teams lines for
Suresh come here.
