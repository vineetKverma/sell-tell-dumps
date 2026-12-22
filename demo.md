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

## Now -- AIML-3559: a hold on every uploaded version file

`upload` puts a temporary hold on each version file it writes, so Cloud Storage
refuses to overwrite or delete it. Built on the AIML-3581 branch (same file).
No PR yet: it is raised after AIML-3581 merges. Do not touch the stashes.

### Part 1 -- new branch, take the files, test

```powershell
git switch feature/AIML-3581-manifest-kinds
git pull
git log --oneline -1
git switch -c feature/AIML-3559-holds
$three = "app/extraction/reference.py", "tests/test_reference_data.py", "evals/README.md"
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/9d029ded2a18e5359f71634fbbb4819e4e5b6f3a"
foreach ($f in "app/extraction/reference.py", "tests/test_reference_data.py") { Invoke-WebRequest "$base/sell-n-tell/$f" -OutFile $f }
foreach ($t in "aiml3559_readme.patch", "aiml3559_hold_check.py") { Invoke-WebRequest "$base/tools/$t" -OutFile C:/tmp/$t }
git apply --cached C:/tmp/aiml3559_readme.patch
git checkout -- evals/README.md
git diff HEAD --stat
uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" app/extraction/reference.py tests/test_reference_data.py C:/tmp/aiml3559_hold_check.py
uv run pytest tests -q -p no:warnings | Select-String "FAILED|passed"
uvx ruff@0.14.0 check app/extraction/reference.py tests/test_reference_data.py
```

Expect: the log line starts `d332c6b`; no error from `git apply`; the stat shows
3 files, 75 insertions, 9 deletions; `24533164cbe1` reference.py, `4fbe2bf0ab9a`
test_reference_data.py, `38b0440dcf21` aiml3559_hold_check.py; one FAILED line,
`test_no_golden_wording_in_the_prompts_scorer_or_tests` (as on master); 954
passed, 1 failed, 1 xfailed; `All checks passed!`. If anything differs, stop
and send a screenshot.

### Part 2 -- check the hold on the dev bucket (only after Part 1 matches)

It writes one small scratch file under `holdcheck/`, outside every version
folder, and deletes it at the end.

```powershell
uv run python C:/tmp/aiml3559_hold_check.py hds-sellntell-reference-dev
```

Expect: `temporary hold: True`, `overwrite: refused (403)`, `cleaned up`,
`HOLD CHECK OK`. Send a screenshot of both parts. Do not commit yet.

## Later (not now)

### Waiting and next

- AIML-3338: description and all replies posted; waiting for Suresh. Resolve
  each thread after he says verified; send any new comment.
- AIML-3403, on hold until Andy replies (its dev work is in the stash
  `aiml3403-move`; keep it). Still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1) and one golden run.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow).
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- AIML-3581: all replies posted; waiting for Suresh. Resolve each thread after
  he says verified. When it merges, the AIML-3559 branch moves onto master and
  its PR is raised.
