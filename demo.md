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

## Now -- AIML-3559: the hold on every uploaded version file (rebuilt)

AIML-3581's PR is raised. This rebuilds AIML-3559's hold on top of it (both
change reference.py). Do not touch the stashes.

### Part 1 -- new branch, check dev's copies, take the files

```powershell
git switch feature/AIML-3581-manifest-kinds
git switch -c feature/AIML-3559-holds
foreach ($f in "app/extraction/reference.py", "tests/test_reference_data.py", "evals/README.md") { cmd /c "git show HEAD:$f > C:\tmp\base_copy.txt"; uv run python -c "import hashlib,sys; print(hashlib.sha256(open('C:/tmp/base_copy.txt','rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], sys.argv[1])" $f }
```

Expect: `20a014ccaa19` reference.py, `2f5f57403ba7` test_reference_data.py,
`d92860ebce71` README.md. If any differs, stop and send a screenshot. Only if
all three match:

```powershell
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/d6a7a2c04a5d6dcbcb1060c5a8e83ed5ccfa6282"
foreach ($f in "app/extraction/reference.py", "tests/test_reference_data.py", "evals/README.md") { Invoke-WebRequest "$base/sell-n-tell/$f" -OutFile $f }
Invoke-WebRequest "$base/tools/aiml3559_hold_check.py" -OutFile C:/tmp/aiml3559_hold_check.py
uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" app/extraction/reference.py tests/test_reference_data.py evals/README.md C:/tmp/aiml3559_hold_check.py
uv run pytest tests -q -p no:warnings | Select-Object -Last 1
uvx ruff@0.14.0 check app/extraction/reference.py tests/test_reference_data.py
uv run python C:/tmp/aiml3559_hold_check.py hds-sellntell-reference-dev
git status --short
```

Expect: `aeff34a3b27a` reference.py, `ba7202cdd392` test_reference_data.py,
`64a20892de0f` README.md, `63e1399d234c` aiml3559_hold_check.py; tests
950 passed, 1 failed (the same golden-wording test as on master), 1 xfailed;
`All checks passed!`; the hold check prints `temporary hold: True`,
`overwrite: refused (403)`, `cleaned up` and `HOLD CHECK OK` (it writes one
scratch object outside every version folder and deletes it); git status: three
`M` and the usual dataset files. Send a screenshot. Do not commit yet.

## Later (not now)

### Waiting and next

- AIML-3338: PR open, waiting for Suresh's review.
- AIML-3403, on hold until Andy replies (its dev work is in the stash
  `aiml3403-move`; keep it). Still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1) and one golden run.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow).
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- AIML-3581: PR to master raised; waiting for Suresh and Sainitheesh.
