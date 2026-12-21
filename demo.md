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

## Now -- Jira updates, then AIML-3403's first dev step

### Part 1 -- Jira (two lines each)

AIML-3338 (stays In review):

```text
Done: PR to master is open with extract() measured against the agent on key v1.7; v1.7 is in the eval bucket.
Next: Suresh's review, then merge.
```

AIML-3403 (move from Blocked to In Progress; the U-04 part still waits):

```text
Done: the field-value rules moved to their own module and extract()'s blank rule is public (AC 4 and 5), no score changed. U-01 is every person the rep spoke with, not everyone the note names.
Next: the scorer's same-meaning misses and the value-accuracy gate; U-04's shape waits on the Salesforce team's answers.
```

AIML-3116 (stays in Backlog):

```text
Not started: it runs extract() in the live flow, so it waits for AIML-3338 to merge.
Next: starts after AIML-3403.
```

### Part 2 -- dev: the AIML-3403 branch, and proof the move changes no score

No model calls. Short: stays in the terminal, send a screenshot.

```powershell
git switch feature/AIML-3338-key-v17
git switch -c feature/AIML-3403-field-values
git branch --show-current
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/f29eddd79f86e45c4cb181ac5028f7e909fedd28"
foreach ($f in "app/extraction/extract.py", "app/extraction/__init__.py", "evals/agent_eval/score.py", "evals/agent_eval/field_values.py", "tests/test_agent_eval_score.py") { Invoke-WebRequest "$base/sell-n-tell/$f" -OutFile $f }
Invoke-WebRequest "$base/tools/same_scores.py" -OutFile C:/tmp/same_scores.py
uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" app/extraction/extract.py app/extraction/__init__.py evals/agent_eval/score.py evals/agent_eval/field_values.py tests/test_agent_eval_score.py C:/tmp/same_scores.py
uv run pytest tests -q | Select-Object -Last 1
uv run python -m evals.golden_wording --require-data
Copy-Item -Recurse evals/runs/extract-20261218-222832 evals/runs/extract-20261218-222832-fv
uv run python -m evals.extract_eval.run --rescore evals/runs/extract-20261218-222832-fv | Select-Object -Last 1
uv run python C:/tmp/same_scores.py evals/runs/extract-20261218-222832 evals/runs/extract-20261218-222832-fv
git status --short
```

Expect: branch `feature/AIML-3403-field-values`; fingerprints
`f7b40cb7af95` extract.py, `b0b146f4cad2` __init__.py, `90095096c0d4` score.py,
`4dc76588081d` field_values.py, `8f99297cf06d` test_agent_eval_score.py,
`01d6aa5c76c5` same_scores.py; tests `958 passed, 1 xfailed` (10 new);
`0 lines hold golden wording`; then `... items, 0 differ`. Git status: four
`M` and one new `??` (field_values.py), besides the usual untracked ones.
Do not commit.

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
