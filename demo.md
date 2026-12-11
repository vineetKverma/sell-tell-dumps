# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 21 -- Bitbucket: open the sell-n-tell PR

The bucket, v1 and the app start are all done on dev, so the description
below no longer holds a "do not merge" note. If the PR is already open, edit
its description to this one; otherwise open it from Bitbucket > sell-n-tell >
Create pull request: source `feature/AIML-3195-reference-data` (f0d3350),
destination `development`. Reviewer: Suresh.

**Title**

[AIML-3195] Reference data versioned in Cloud Storage, checked on upload

**Description**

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
service's environment. Merged.

Checked on dev

1. The bucket exists as above, with objectViewer for the dev run account.
2. v1 is uploaded with the command above; `check` against the bucket loads
   campaigns, catalog, event types and dispositions v1 (658 campaigns, 65
   fields, 3 event types, 11 codes).
3. The app starts on the bucket and logs `Reference data loaded: campaigns
   v1, catalog v1, event_types v1, dispositions v1`; without
   `SELLNTELL_REFERENCE_BUCKET` it stops at startup, naming the setting.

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

Then post on AIML-3195 (Jira):

> Infra merged, the reference bucket is up with v1, and the app starts on it on dev; PR raised for the reference data in Cloud Storage.
> Next: Suresh's review of the PR.

And to Suresh on Teams:

> Hi Suresh, the AIML-3195 PR is up for review: extract()'s reference data now comes from a versioned bucket, with checked uploads. The infra PR is merged, v1 is in the dev bucket and the app starts on it.

Send a screenshot of the open PR.
