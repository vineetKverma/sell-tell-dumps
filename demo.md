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

## Now -- AIML-3403: which dev files differ from the copies the change was built on

Found: the failing test is in tests/test_agent_eval_score.py, downloaded whole,
so it replaced dev's own version of that test. Before anything else: do dev's
committed copies of the five files match the ones the change was built on?
Prints fingerprints and commit lines only. Short: send a screenshot. Change
nothing.

```powershell
foreach ($f in "app/extraction/extract.py", "app/extraction/__init__.py", "evals/agent_eval/score.py", "tests/test_agent_eval_score.py", "evals/agent_eval/drive.py") { cmd /c "git show HEAD:$f > C:\tmp\base_copy.txt"; uv run python -c "import hashlib,sys; print(hashlib.sha256(open('C:/tmp/base_copy.txt','rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], sys.argv[1])" $f }
git log --oneline -3 -- tests/test_agent_eval_score.py evals/agent_eval/drive.py
```

Expect, if dev matches: `2badbaf072a2` extract.py, `bb40ea58645b`
__init__.py, `b075bb830343` score.py, `40cf39b58b49`
test_agent_eval_score.py, `c6977d2ce34a` drive.py. Any line that differs is
a file the change must be rebuilt on.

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
