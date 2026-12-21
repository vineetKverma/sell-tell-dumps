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

## Now -- AIML-3581 review (Suresh's 3 comments, Sainitheesh's README reply)

Fix in one commit: `upload` adds a kind the stored manifest lacks when that
kind's file is given (Sainitheesh's option 1, dev only); the manifest type is
`dict[str, Any]`; a test runs `check` itself. Then the PR text and 4 replies.

### Part 1 -- on the AIML-3581 branch, check, take the 3 files, commit, push

```powershell
git switch feature/AIML-3581-manifest-kinds
git pull
git log --oneline -1
git status --short
$three = "app/extraction/reference.py", "tests/test_reference_data.py", "evals/README.md"
foreach ($f in $three) { cmd /c "git show HEAD:$f > C:\tmp\base_copy.txt"; uv run python -c "import hashlib,sys; print(hashlib.sha256(open('C:/tmp/base_copy.txt','rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], sys.argv[1])" $f }
```

Done: log `3336a13`, status clean, reference.py and test match; README is
`36d4edb53bcf` (master's README differs from mine), so the README change comes
as a patch onto dev's own file. In the same terminal (`$three` still set):

```powershell
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/350f3d1ccd9a2559c1246084cb6e3ba4f464bca0"
foreach ($f in "app/extraction/reference.py", "tests/test_reference_data.py") { Invoke-WebRequest "$base/sell-n-tell/$f" -OutFile $f }
Invoke-WebRequest "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/3ef39cb0e10e2164018058ac48b4a38dfb774097/tools/aiml3581_readme.patch" -OutFile C:/tmp/aiml3581_readme.patch
git apply --cached --check C:/tmp/aiml3581_readme.patch
git apply --cached C:/tmp/aiml3581_readme.patch
git checkout -- evals/README.md
git diff --cached --stat
uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" @three
uv run pytest tests -q -p no:warnings | Select-Object -Last 1
uvx ruff@0.14.0 check app/extraction/reference.py tests/test_reference_data.py
```

Expect: `git apply --check` prints nothing; the stat shows `evals/README.md |
6 +++++-` (1 file); `2f7af5fd5125` reference.py, `13bfb58de52c`
test_reference_data.py (README: any value, send it); 949 passed, 1 failed
(the same golden-wording test as on master), 1 xfailed; `All checks passed!`.
If `git apply` prints an error or anything else differs, stop and send a
screenshot. Only then:

```powershell
git add @three
git commit -m "AIML-3581: upload adds a kind the stored manifest lacks when its file is given"
git push
git log --oneline -2
```

Expect: the new commit over `3336a13`. Send a screenshot.

### Part 2 -- PR description: two lines to change

In the description, replace the README bullet with:

> - `upload` takes a stored manifest without one of the kinds this version reads only when that kind's file is given in the same call, so a new kind goes out data first. README: dev `upload --<newkind> <path>`; qa/stg/prod: pin it in the agent-infra release file (AIML-3569).

and the first Tests bullet's start "6 new tests" with "8 new tests", adding at its end: "; `upload` adds a missing kind only when given; `check` prints the ignored kind." Then the Full suite bullet: "949 passed, 1 xfailed, 1 failed".

### Part 3 -- replies (paste under each; resolve after verified)

**1. Comment:** "nit: _check_manifest still returns dict[str, str], but extra-kind values are no longer validated ..."
**File:** `app/extraction/reference.py` (lines 383-384)
**Reply:**

> Fixed: the manifest functions now return dict[str, Any], and the docstring says only the values of the kinds this version reads are checked to be versions.

**2. Comment:** "nit: The description says the startup log and check both name the ignored kind ... nothing exercises main(["check", ...])"
**File:** `tests/test_reference_data.py` (lines 162-165)
**Reply:**

> Added: a test runs main(["check", "--store", ...]) on a manifest with an extra kind and checks the "not read by this version" line and exit 0.

**3. Comment:** "Reviewed the diff and checked it out ... upload cannot add it to an existing four-kind manifest ..."
**File:** none (PR overall comment)
**Reply:**

> Thanks. Fixed as discussed on the README thread: upload now gives the data-first path on dev.

**4. Comment (README thread, reply under Sainitheesh):** "Agree with option 1, scoped to dev ..."
**File:** `evals/README.md` (lines 411-414)
**Reply:**

> Done as agreed: upload takes a stored manifest without a kind only when that kind's file is given in the same call, and still refuses one missing any other kind (test added). The README keeps the sentence and adds the dev / qa-stg-prod line with AIML-3569.

## Later (not now)

### Waiting and next

- AIML-3338: all 7 replies posted; waiting for Suresh. Resolve each thread
  after he says verified; send any new comment.
- AIML-3403, on hold until Andy replies (its dev work is in the stash
  `aiml3403-move`; keep it). Still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1) and one golden run.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow).
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- AIML-3559 rebuild: after AIML-3581's round; its commit is rebuilt on top of
  the AIML-3581 fix first (both change reference.py), then new dev steps.
