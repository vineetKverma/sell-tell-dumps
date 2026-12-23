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

## Now -- nothing to run; waiting for Suresh

- PR 28 (AIML-3338, `51ea411`): Suresh verifies the code 99 thread.
- PR 29 (AIML-3581, `ba8ba6a`): Suresh approves, then merge.

Send a screenshot of any new comment. When Suresh says verified, resolve that
thread. When a PR merges, tell me; the next steps come here.

## Later (not now)

### Waiting and next

- AIML-3338: description, reply and scripts posted; waiting for Suresh.
  Resolve each thread after Suresh says verified.
- AIML-3403, on hold until Andy replies (its dev work is in the stash
  `aiml3403-move`; keep it). Still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1, pricing shared with no
  reaction is 99: HS-004) and one golden run.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow). It adds the app's check that the reference codes
  match the ones the prompt names, and a client time limit.
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- AIML-3581: pushed (`ba8ba6a`); Suresh approves, then merge. After the
  merge, the hold branch becomes `feature/AIML-3586-holds`, moves onto master and
  its PR is raised.
