# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`. Do the steps in order; each
ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed); its steps come
back after AIML-3195.

The AIML-3195 PR is at eabee30, approved by Suresh. The dev stash
`aiml3559-hold` holds the AIML-3559 hold work and the untracked
`evals/dataset/`, `tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it.

## Now -- AIML-3195: merge the PR

Build passed, Suresh approved again, 5 of 5 checks green. Jira for AIML-3338
and AIML-3403 is done.

### 1. Resolve the threads

Resolve every open comment thread on the PR (Resolve under each), if any are
still open.

### 2. Merge

1. On the PR page click **Merge**. The "Merge pull request" dialog opens.
2. Check the settings:
   - Merge strategy: **Merge commit**
   - Transition work item: **AIML-3195 -> Done**, ticked
   - **Close source branch: unticked** (AIML-3559 is rebuilt from this branch)
3. In "Commit message", the box already has three parts:

   ```
   Merged in feature/AIML-3195-reference-data (pull request #26)

   [AIML-3195] Reference data versioned in Cloud Storage, checked on upload

   Approved-by: Suresh Thiagarajan
   ```

   Select everything between the `[AIML-3195] ...` title line and
   `Approved-by:` and replace it with the text below (one paragraph per line,
   so nothing breaks mid-sentence). Keep one blank line after the title and
   one before `Approved-by:`.

   ```
   extract()'s reference data (campaigns, catalog, event types, dispositions) is read from the bucket in SELLNTELL_REFERENCE_BUCKET, in numbered version folders (v1, v2, ...) that are never overwritten; manifest.json names the version in use. Upload, check and set-version: python -m app.extraction.reference.

   Reference data on dev (v1, sha256 first 8): campaigns a629814d, catalog 58ba4a72, event_types 85220d06, dispositions 2873f341.

   Rolling out: instances read the manifest once, at startup. After an upload or set-version, an hds-agent-infra PR bumps SELLNTELL_REFERENCE_ROLLOUT in apps/sell-n-tell/app.yaml to start a new revision (not gcloud: Terraform would undo it). See evals/README.md.

   Fails closed: an instance that cannot load the data does not start; running instances are not affected.
   ```

4. Click **Merge**.
5. Watch the build on the merge commit (Pipelines, or the commit's build
   status). If it deploys to dev, the new revision's log should show
   `Reference data loaded: campaigns v1, catalog v1, event_types v1,
   dispositions v1`.

Send a screenshot of the merged PR and the build.

## Later (not now)

### Waiting and next

- After AIML-3195 merges: rebuild AIML-3559's sell-n-tell branch on top of it (new files will
  come from poc; the stash `aiml3559-hold` also holds the untracked dataset
  files, so restore those from it, do not drop it). The rebuilt create must
  also set the hold when a retried write turns out to be ours (D-147).
- Waiting on Jeremy: a quote plus a competitor contract (he is checking with
  his stakeholders).
- AIML-3403: ask Suresh whether U-04 goes into a Salesforce picklist as is;
  Jeremy named the Salesforce team for field limits. Today U-04 is
  "category: detail"; a picklist keeps only the category.
- Waiting on Sainitheesh: approval of the AIML-3559 infra PR.
