# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`. Do the steps in order; each
ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed); its steps come
back after AIML-3195.

The AIML-3195 PR is at eabee30, approved by Suresh. The dev stash
`aiml3559-hold` holds the AIML-3559 hold work and the untracked
`evals/dataset/`, `tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it.

## Now -- AIML-3195: build, threads, merge

The follow-ups are pushed (eabee30), the PR targets master, the description
is updated and Suresh is asked to approve again. Jeremy is thanked.

### 1. Get a build on the master PR

Done: the PR targets master (18 files, 9 commits). No build has started yet;
the build trigger may fire only on a push, not on a retarget.

Refresh the PR page after about 5 minutes. If the builds panel still shows
nothing, push an empty commit to start it (C:\Developer\sellNtell):

```powershell
git switch feature/AIML-3195-reference-data
git status --short
git commit --allow-empty -m "Run the pipeline for the master PR"
git push
```

Expect: the first status is empty; a build appears on the PR within a few
minutes. Send a screenshot of the builds panel.

### 2. Resolve the threads

Done: description edited, reply to his approval posted. Now resolve every open
comment thread on the PR (Resolve under each).

### 3. Jira: unblock AIML-3338 and AIML-3403

Move each out of Blocked and add the comment.

AIML-3338:

> Unblocked: Jeremy answered Contact (everyone the note names), blank when nothing applies, an order before the visit (Recently Purchased), the order of positive outcomes, a negative response winning over a quote, and a program sign-up as "No current need - revisit in the future".
> Next: starts after AIML-3195; his answer on a quote plus a competitor contract is still open.

AIML-3403:

> Unblocked: Jeremy answered U-01 (every contact the note names), a blank field when nothing applies, and U-04 (Commercial outcome) as the picklist category only, without the detail.
> Next: runs after AIML-3338's key v1.7; whether the U-04 field limits values is to be checked with the Salesforce team.

### 4. Merge (when the build has passed and Suresh has approved again)

Merge -> merge strategy "Merge commit" -> leave "Close source branch"
unticked (AIML-3559 is rebuilt from this branch) -> Merge. Send a screenshot
of the merged PR.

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
