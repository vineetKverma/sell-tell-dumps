# Your steps

Dev clone: `C:\Developer\sellNtell\sell-n-tell`. Do the steps in order; each ends with
what to send back.

AIML-3195 is merged into master (Jira Done). The dev stash `aiml3559-hold`
holds the AIML-3559 hold work and the untracked `evals/dataset/`,
`tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it (do not drop or pop it).

## Waiting on -- AIML-3403 only (nothing blocks AIML-3338)

Suresh has the Salesforce field questions. If there is no reply yet, add:

> Should we go ahead on this, or check these with the Salesforce team first?

## Now -- AIML-3559: a hold on every uploaded version file

`upload` puts a temporary hold on each version file it writes, so Cloud Storage
refuses to overwrite or delete it. Built on the AIML-3581 branch (same file).
No PR yet: it is raised after AIML-3581 merges. Do not touch the stashes.

Tested on `feature/AIML-3559-holds`, and the hold check on the dev bucket is OK.

### Part 1 -- commit and push (same terminal)

```powershell
$three = "app/extraction/reference.py", "tests/test_reference_data.py", "evals/README.md"
git add @three
git commit -m "AIML-3559: a hold on every uploaded version file"
git push -u origin feature/AIML-3559-holds
git log --oneline -2
```

Expect: 3 files changed, 75 insertions, 9 deletions; the new commit over
`d332c6b`. Bitbucket prints a link to create a pull request: do not use it yet.

### Part 2 -- see which files are held (read-only, names only)

```powershell
gcloud storage objects list "gs://hds-sellntell-reference-dev/**" --format="table(name,temporary_hold)"
```

Expect: `True` on v1's five files (held by hand earlier) and nothing on
`manifest.json`; no `holdcheck/` file. Send a screenshot of both parts.

### Part 3 -- Jira, one comment on each

AIML-3559:

> Done: upload puts a hold on every version file it writes; checked on the dev bucket (overwrite refused).
> Next: raise the PR once AIML-3581 is merged, as both change the same file.

AIML-3581:

> Done: second review round pushed (upload options come from the kinds list, a refusal names the missing kind).
> Next: Suresh to verify, then merge.

## Later (not now)

### Waiting and next

- AIML-3338: description and all replies posted; waiting for Suresh. Resolve
  each thread after he says verified; send any new comment.
- AIML-3403, on hold until Andy replies (its dev work is in the stash
  `aiml3403-move`; keep it). Still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1) and one golden run.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow).
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- AIML-3581: all replies posted; waiting for Suresh. Resolve each thread after
  he says verified. When it merges, the AIML-3559 branch moves onto master and
  its PR is raised.
