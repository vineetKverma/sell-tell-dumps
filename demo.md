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

## Now -- AIML-3581 PR: Suresh's last comment, and AIML-3586

The fix is pushed as `ba8ba6a`. No dev steps left; paste these three (skip any already posted).

### 1 -- the reply on the PR

**Comment:** "nit: Following up on the earlier annotation thread: load_reference(store, manifest: dict[str, str] | None) here and _names(...) ..."
**File:** `app/extraction/reference.py`
**Reply:**

> Fixed: load_reference and _names now take dict[str, Any], like the other manifest functions.

Do not resolve it; wait for Suresh. The PR description does not change.

### 2 -- Jira comment on AIML-3581

> Done: Suresh's last review comment fixed and pushed.
> Next: Suresh to approve, then merge.

### 3 -- AIML-3586 (the new ticket): links and a comment

The ticket is right. Two links are missing ("Add linked work item"):

- relates to AIML-3559
- is blocked by AIML-3581

Comment:

> Done: the hold is built and checked on dev (an overwrite is refused).
> Next: raise the PR once AIML-3581 is merged.

It is in Backlog with no sprint; add it to the current sprint if you want to close
it in this one. Leave AIML-3559 closed.

## Later (not now)

### Waiting and next

- AIML-3338: fix, description, reply and Jira posted; waiting for Suresh.
  Resolve each thread after Suresh says verified.
- AIML-3403, on hold until Andy replies (its dev work is in the stash
  `aiml3403-move`; keep it). Still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1) and one golden run.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow).
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- AIML-3581: pushed (`ba8ba6a`); Suresh approves, then merge. After the
  merge, the hold branch becomes `feature/AIML-3586-holds`, moves onto master and
  its PR is raised.
