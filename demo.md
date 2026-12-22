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

## Now -- AIML-3581 PR: Suresh's two new comments

Two files change; the README stays as it is. Do the parts in order.

### Part 1 -- check dev's copies

```powershell
git switch feature/AIML-3581-manifest-kinds
git pull
git log --oneline -1
git status --short
$two = "app/extraction/reference.py", "tests/test_reference_data.py"
foreach ($f in $two) { cmd /c "git show HEAD:$f > C:\tmp\base_copy.txt"; uv run python -c "import hashlib,sys; print(hashlib.sha256(open('C:/tmp/base_copy.txt','rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], sys.argv[1])" $f }
```

Expect: the log line starts `73550e3`; status shows only the usual `??`
dataset files; `2f7af5fd5125` reference.py, `13bfb58de52c`
test_reference_data.py. If anything differs, stop and send a screenshot.

### Part 2 -- take the files, test (same terminal)

```powershell
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/6d85ba42287ae65e132bd111d3d8900179d4bddb"
foreach ($f in $two) { Invoke-WebRequest "$base/sell-n-tell/$f" -OutFile $f }
uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" @two
uv run pytest tests -q -p no:warnings | Select-String "FAILED|passed"
uvx ruff@0.14.0 check app/extraction/reference.py tests/test_reference_data.py
```

Expect: `ae123444e04d` reference.py, `d5baa10005bc` test_reference_data.py; one
FAILED line, `test_no_golden_wording_in_the_prompts_scorer_or_tests` (as on
master); 951 passed, 1 failed, 1 xfailed; `All checks passed!`. If anything
differs, stop and send a screenshot.

### Part 3 -- commit and push (only after Part 2 matches)

```powershell
git add @two
git commit -m "AIML-3581: upload options come from the kinds list; a refusal names the missing kind"
git push
git log --oneline -2
```

Expect: the new commit over `73550e3`. Send a screenshot.

### Part 4 -- PR description: select all, paste this, Save

```markdown
**What**

- A manifest kind this version does not read no longer stops the app. The four kinds it reads are still required and checked; any other kind is ignored.
- `upload` and `set-version` keep that kind when they rewrite the manifest.
- The startup log and `check` name it: `; not read by this version: <kind>`.
- `upload` takes a stored manifest without one of the kinds this version reads only when that kind's file is given in the same call, so a new kind goes out data first. Its options come from the list of kinds, so a kind added there has its `--<kind>` option. README: dev `upload --<newkind> <path>`; qa/stg/prod: pin it in the agent-infra release file (AIML-3569).
- A refused manifest names the missing kind; `upload` also says which option adds it.

**Why**

- Raised by Sainitheesh on the reference rollout: the manifest had to hold exactly the four kinds, so adding a fifth would stop running images at their next restart.

**Tests**

- 10 new tests in `tests/test_reference_data.py`: an extra kind (a version, a bare number, a list) loads the four; the log line names it, and says nothing when there is none; `check` prints it; `upload` and `set-version` keep it; `upload` adds a missing kind only when that kind's file is given; a kind added to the list uploads by its own option; a refusal names the missing kind, with the hint only for `upload`; a manifest missing one of the four is still refused.
- Full suite: 951 passed, 1 xfailed, 1 failed. The failure is `test_no_golden_wording_in_the_prompts_scorer_or_tests`, which fails on master too (941 passed without this change). It reads the local golden set (it skips without it) and clears when the AIML-3338 PR merges.
- ruff: all checks passed on both files.

**Not in this PR**

- Refusing an uploaded code list whose labels differ from the codes the prompt names: a separate change.
```

### Part 5 -- replies (after the push; resolve only after Suresh says verified)

**1. Comment:** "The README now tells operators to run upload --<newkind> <path> on dev. That flag won't exist unless ..."
**File:** `evals/README.md` (lines 414-417)
**Reply:**

> Fixed with your first option: the upload flags, the sources and the error text are now built from KINDS. A test adds a fifth kind, runs upload --new-kind from the command line, and checks it lands in the manifest.

**2. Comment:** "When upload refuses because the manifest lacks a kind that wasn't supplied, the operator sees only this ..."
**File:** `app/extraction/reference.py` (line 385)
**Reply:**

> Fixed: the message now ends "missing: dispositions; give --dispositions in the same upload to add it". Startup and check name the missing kind without the upload hint; a test covers both.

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
- AIML-3559 rebuild: after AIML-3581's round; its commit is rebuilt on top of
  the AIML-3581 fix first (both change reference.py), then new dev steps.
