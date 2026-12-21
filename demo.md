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

## Now -- AIML-3403: the move, rebuilt on dev's own code

Done: dev's code came over; this copy is synced to it and the move is redone on
dev's score.py (the same result; AIML-3014 changed only two docstrings there).
Step 1 checks dev's committed copies first: if any line differs from the
expected, stop and send a screenshot before downloading anything.
No model calls. Short: send a screenshot.

```powershell
git branch --show-current
git status --short
foreach ($f in "app/extraction/extract.py", "app/extraction/__init__.py", "evals/agent_eval/score.py", "tests/test_agent_eval_score.py") { cmd /c "git show HEAD:$f > C:\tmp\base_copy.txt"; uv run python -c "import hashlib,sys; print(hashlib.sha256(open('C:/tmp/base_copy.txt','rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], sys.argv[1])" $f }
```

Expect: `feature/AIML-3403-field-values`; only the usual untracked dataset
files; `2badbaf072a2` extract.py, `bb40ea58645b` __init__.py,
`f7606d05fa4d` score.py, `3d58774d6ca8` test_agent_eval_score.py. Only if
all four match:

```powershell
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/66f1e9def7a001b38ed1452fcdd9bda854b95381"
foreach ($f in "app/extraction/extract.py", "app/extraction/__init__.py", "evals/agent_eval/score.py", "tests/test_agent_eval_score.py", "evals/agent_eval/field_values.py") { Invoke-WebRequest "$base/sell-n-tell/$f" -OutFile $f }
uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" app/extraction/extract.py app/extraction/__init__.py evals/agent_eval/score.py tests/test_agent_eval_score.py evals/agent_eval/field_values.py
uv run pytest tests -q | Select-Object -Last 1
uv run python -m evals.golden_wording --require-data
Copy-Item -Recurse evals/runs/extract-20261218-222832 evals/runs/extract-20261218-222832-fv
uv run python -m evals.extract_eval.run --rescore evals/runs/extract-20261218-222832-fv | Select-Object -Last 1
uv run python C:/tmp/same_scores.py evals/runs/extract-20261218-222832 evals/runs/extract-20261218-222832-fv
Remove-Item -Recurse evals/runs/extract-20261218-222832-fv
git status --short
```

Expect: `f7b40cb7af95` extract.py, `b0b146f4cad2` __init__.py,
`f0e050dda035` score.py, `05157d94368c` test_agent_eval_score.py,
`4dc76588081d` field_values.py; `958 passed, 1 xfailed`;
`0 lines hold golden wording`; `... items, 0 differ`; git status: four `M`,
field_values.py `??`, and the usual dataset files. Do not commit.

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
