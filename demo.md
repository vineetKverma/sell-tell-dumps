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

Pushed as `c53973f`; every version file on the dev bucket is held. One step left.

### Jira, one comment on each

AIML-3559 (it is marked Done, but the hold is not merged): move it back to In
Progress, then:

> Reopened: the infra part is merged, but the upload hold is not in sell-n-tell master yet; it is built and checked on dev.
> Next: raise its PR once AIML-3581 is merged, as both change the same file.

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
