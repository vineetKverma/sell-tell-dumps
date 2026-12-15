# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`. Do the steps in order; each
ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed); its steps come
back after AIML-3195.

AIML-3195 is merged into master (Jira moved to Done). The dev stash
`aiml3559-hold` holds the AIML-3559 hold work and the untracked
`evals/dataset/`, `tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it.

## Now -- after the AIML-3195 merge: check the build and dev

1. On Bitbucket: Commits (or Pipelines) -> the newest commit on master, "Merged in
   feature/AIML-3195-reference-data". Look at its build status: does a build
   run on it, and did it pass? Does it say anything about a deploy?
2. If it deployed to dev: Cloud Run -> sellntell-dev -> Revisions. A new
   revision should be serving; in its logs, search for `Reference data loaded`.

Send screenshots of the build status (and of the log line, if it deployed).
If nothing deploys on a master merge, say so; that is fine too.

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
