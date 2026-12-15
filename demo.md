# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`. Do the steps in order; each
ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed); its steps come
back after AIML-3195.

The AIML-3195 PR is at eabee30, approved by Suresh. The dev stash
`aiml3559-hold` holds the AIML-3559 hold work and the untracked
`evals/dataset/`, `tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it.

## Now -- AIML-3195: ready to merge

Build passed (sell-n-tell-pipeline), Suresh approved again, 5 of 5 checks
green. No empty commit needed.

### 1. Resolve the threads

Done: description edited, reply to his approval posted. Now resolve every open
comment thread on the PR (Resolve under each).

### 2. Merge

Merge -> merge strategy "Merge commit" -> leave "Close source branch"
unticked (AIML-3559 is rebuilt from this branch). Leave "Transition work item
AIML-3195 -> Done" ticked.

The dialog's commit message has only the title, not the description. Suresh
wants the key facts in the merge commit, so add this between the title line
and "Approved-by:" (blank line before and after):

```
extract()'s reference data (campaigns, catalog, event types, dispositions) is
read from the bucket in SELLNTELL_REFERENCE_BUCKET, as immutable vN folders
named by manifest.json. Upload, check and set-version: python -m
app.extraction.reference.

Reference data on dev (v1, sha256 first 8): campaigns a629814d, catalog
58ba4a72, event_types 85220d06, dispositions 2873f341.

Rolling out: instances read the manifest once, at startup. After an upload or
set-version, an hds-agent-infra PR bumps SELLNTELL_REFERENCE_ROLLOUT in
apps/sell-n-tell/app.yaml to start a new revision (not gcloud: Terraform would
undo it). See evals/README.md.

Fails closed: an instance that cannot load the data does not start; running
instances are not affected.
```

Then Merge.

Then watch the build on the merge commit (Pipelines, or the commit's build
status). If it deploys to dev, check the new revision starts: its log has
`Reference data loaded: campaigns v1, catalog v1, event_types v1,
dispositions v1`. Send a screenshot of the merged PR and the build.

### 3. Jira: unblock AIML-3338 and AIML-3403

Move each out of Blocked and add the comment.

AIML-3338:

> Unblocked: Jeremy answered Contact (everyone the note names), blank when nothing applies, an order before the visit (Recently Purchased), the order of positive outcomes, a negative response winning over a quote, and a program sign-up as "No current need - revisit in the future".
> Next: starts after AIML-3195; his answer on a quote plus a competitor contract is still open.

AIML-3403:

> Unblocked: Jeremy answered U-01 (every contact the note names), a blank field when nothing applies, and U-04 (Commercial outcome) as the picklist category only, without the detail.
> Next: runs after AIML-3338's key v1.7; whether the U-04 field limits values is to be checked with the Salesforce team.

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
