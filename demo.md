# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`. Do the steps in order; each
ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed); its steps come
back after AIML-3195.

AIML-3195 is merged into master (Jira moved to Done). The dev stash
`aiml3559-hold` holds the AIML-3559 hold work and the untracked
`evals/dataset/`, `tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it.

## Now -- after both merges: is dev running the new data setup?

AIML-3195 (sell-n-tell) and the infra PR (SELLNTELL_REFERENCE_ROLLOUT) are
both merged to master. Check what dev runs now:

1. Done: sellntell-dev-00004-t4d serves 100%, deployed 10 hours ago by
   agentops-tf-apply (the infra apply).
2. Same revision, Containers tab:
   - Image row: click the copy icon and paste the full image name here (the
     screen cuts it off after `agent-images/se...`).
   - Scroll down to "Variables & secrets": does it list
     `SELLNTELL_REFERENCE_ROLLOUT` = `initial` and
     `SELLNTELL_REFERENCE_BUCKET` = `hds-sellntell-reference-dev`?
     Screenshot the names only if other values there look sensitive.
3. Its Logs tab: search `Reference data loaded`.
   - Found: the line shows `campaigns v1, catalog v1, event_types v1,
     dispositions v1; sha256 ...`. Send it.
   - Not found: search `Startup stopped` too, and say which you saw.
   - Neither: the image is likely older than the AIML-3195 merge; then
     Bitbucket -> sell-n-tell -> Pipelines: is there a run for the master
     merge commit, and did it deploy?

Send screenshots of steps 2 and 3.

## Later (not now)

### Waiting and next

- Next task (Sainitheesh's ask): the app must ignore manifest kinds it does
  not know (today a fifth kind stops it at the next restart). Small change in
  reference.py + tests, its own PR to master, before the AIML-3559 rebuild.
- Then: rebuild AIML-3559's sell-n-tell branch on top of it (new files will
  come from poc; the stash `aiml3559-hold` also holds the untracked dataset
  files, so restore those from it, do not drop it). The rebuilt create must
  also set the hold when a retried write turns out to be ours (D-147).
- Waiting on Jeremy: a quote plus a competitor contract (he is checking with
  his stakeholders).
- AIML-3403: ask Suresh whether U-04 goes into a Salesforce picklist as is;
  Jeremy named the Salesforce team for field limits. Today U-04 is
  "category: detail"; a picklist keeps only the category.
