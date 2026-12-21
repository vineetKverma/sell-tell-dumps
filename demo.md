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

## Now -- Sainitheesh's ask: the app ignores manifest kinds it does not know

AIML-3403 is on hold (Suresh: wait for Andy). Its work stays on dev, set
aside below. This fix is its own small PR to master: an image no longer stops
when the manifest names a kind it does not read; upload and set-version keep
that kind; the startup log names it.

### Part 1 -- set AIML-3403 aside, new branch from master, check, take the files

```powershell
git stash push -u -m "aiml3403-move" -- app/extraction/extract.py app/extraction/__init__.py evals/agent_eval/score.py tests/test_agent_eval_score.py evals/agent_eval/field_values.py
git stash list
git switch master
git pull
git switch -c feature/reference-manifest-kinds
foreach ($f in "app/extraction/reference.py", "tests/test_reference_data.py") { cmd /c "git show HEAD:$f > C:\tmp\base_copy.txt"; uv run python -c "import hashlib,sys; print(hashlib.sha256(open('C:/tmp/base_copy.txt','rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], sys.argv[1])" $f }
```

Expect: the stash list has `aiml3403-move` on top and still `aiml3559-hold`;
branch created; `2a4a0d67df1f` reference.py, `dbe7a5dd10ec` test_reference_data.py. If
either differs, stop and send a screenshot. Only if both match:

```powershell
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/257088a9226a0d63ce02ab68380dedcf3dadd938"
foreach ($f in "app/extraction/reference.py", "tests/test_reference_data.py") { Invoke-WebRequest "$base/sell-n-tell/$f" -OutFile $f }
Invoke-WebRequest "$base/tools/readme_manifest_kinds.py" -OutFile C:/tmp/readme_manifest_kinds.py
uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" app/extraction/reference.py tests/test_reference_data.py C:/tmp/readme_manifest_kinds.py
uv run python C:/tmp/readme_manifest_kinds.py
uv run pytest tests -q | Select-Object -Last 1
uvx ruff@0.14.0 check app/extraction/reference.py tests/test_reference_data.py
git status --short
```

Expect: `20a014ccaa19` reference.py, `2f5f57403ba7` test_reference_data.py,
`51c19cddf53c` readme_manifest_kinds.py; `README: one paragraph added`;
tests 6 more than master's count, none failed; `All checks passed!`; git
status: three `M` (reference.py, its test, evals/README.md) and the usual
dataset files. Send a screenshot. Do not commit yet.

### Part 2 -- name the one failing test

Part 1 gave 1 failed, 947 passed. Name it, and run the same test without
this change (stash, run, restore):

```powershell
uv run pytest tests -q -rf -p no:warnings | Select-String "FAILED"
git stash push -m "manifest-kinds" -- app/extraction/reference.py tests/test_reference_data.py evals/README.md
uv run pytest tests -q -rf -p no:warnings | Select-String "FAILED|passed"
git stash pop
git status --short
```

Expect: the same FAILED line both times means it is not from this change;
git status shows the three `M` again. Send a screenshot.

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
