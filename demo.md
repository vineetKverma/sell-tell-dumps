# AIML-3338 -- your steps

Dev clone: `C:\Developer\sellNtell\sell-n-tell`. Do the steps in order; each ends with
what to send back.

AIML-3195 is merged into master (Jira Done). The dev stash `aiml3559-hold`
holds the AIML-3559 hold work and the untracked `evals/dataset/`,
`tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it (do not drop or pop it).

## Waiting on -- AIML-3403 only (nothing blocks AIML-3338)

Suresh has the Salesforce field questions. If there is no reply yet, add:

> Should we go ahead on this, or check these with the Salesforce team first?

## Now -- AIML-3403: send dev's committed code over, so the change is rebuilt on it

Found: dev's score.py, test_agent_eval_score.py and drive.py are newer than
the copies the change was built on (AIML-3014's dialogue-state work);
extract.py and __init__.py match. So the downloaded score.py and test file
must not stay. This packs only the files git tracks at dev's last commit (no
golden data, no runs, no local changes) into the shared folder, then puts the
working copy back as it was before the download, keeping the new branch.

```powershell
git archive --format=zip -o \\tsclient\C\tmp\dev_out\dev_head.zip HEAD
git log --oneline -1
git restore app/extraction/extract.py app/extraction/__init__.py evals/agent_eval/score.py tests/test_agent_eval_score.py
Remove-Item evals/agent_eval/field_values.py
Remove-Item -Recurse evals/runs/extract-20261218-222832-fv
git status --short
```

Expect: one commit line (the AIML-3338 commit with the code list test); git
status shows only the usual untracked dataset files. Send a screenshot.

## Later (not now)

### Waiting and next

- AIML-3338 after the PR is open: Jira update, then the review.
- AIML-3403, still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1) and one golden run.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow).
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- Sainitheesh's ask (after AIML-3338): the app must ignore manifest kinds it does
  not know (today a fifth kind stops it at the next restart). Small change in
  reference.py + tests, its own PR to master, before the AIML-3559 rebuild.
- After that: rebuild AIML-3559's sell-n-tell branch on top of it (new files will
  come from poc; the stash `aiml3559-hold` also holds the untracked dataset
  files, so restore those from it, do not drop it). The rebuilt create must
  also set the hold when a retried write turns out to be ours (D-147).
