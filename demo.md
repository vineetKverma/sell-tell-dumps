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

## Now (1) -- replies on the AIML-3338 PR (Suresh's 7 threads)

Paste each reply under its comment; do not resolve until Suresh says verified.
All fixes are in `c1eb8a3` and `ad5cce2`.

**1. Comment:** "The refusal catch-all ... Which topics moved from 99 to a real code? ... sign-up ... confirmed answer?"
**File:** `app/extraction/extract.py` (lines 228-231)
**Reply:**

> The moves were HS-004, HS-009 and IS-001 (one repeat of 3 each) and MH-001 marked not discussed twice; IN-013 is wrong in every run, earlier ones too. A probe with and without each sentence gave 44 of 48 key-99 right in all three arms, so neither sentence caused them; without the catch-all the review prompt got 42 of 48 against 43, so it stays. The sign-up is now its own sentence before "Codes 1 and 2 need", is the business's confirmed answer (code 3 is how they want a sign-up recorded), and is now in the description's answers table; no golden note has one yet.

**2. Comment:** "U-04 now says an order the customer will place later is not order placed ... Could you run one more repeat on TR-001 and HS-003 with it?"
**File:** `app/extraction/extract.py` (lines 225-228, outdated)
**Reply:**

> Added "one the customer will place later is not code 2". In the probe (3 repeats) TR-001 is wrong 1 of 3 with or without it and HS-003 is right 3 of 3 either way; faithfulness is 87.8 against 87.0, so no cost. The positive "a later order is code 1" stays with AIML-3403.

**3. Comment:** "Two rules can collide here ... Should the fallback apply only when nobody was reached at all?"
**File:** `app/extraction/extract.py` (lines 175-178)
**Reply:**

> Tried that clause: it made event type worse on one-line notes that name nobody (right 6 of 12 instead of 11), and a second wording also lost. So the line stays and the README states your case as a known limit: right 7 times in 10 on a made-up note of that kind.

**4. Comment:** "CODES_RULE is a wrapped string, but the regex runs on the raw text ..."
**File:** `tests/test_extraction.py` (line 726, outdated)
**Reply:**

> Fixed: the regex now runs on `" ".join(CODES_RULE.split())`, like the other tests.

**5. Comment:** "This test pins the repo's dispositions.yaml ... Could the eval runners do the same when the bucket's codes differ from the repo's?"
**File:** `tests/test_extraction.py` (line 722)
**Reply:**

> Done: with --dispositions the eval now stops INVALID (exit 2) before any model call when the reference codes differ from dispositions.yaml; test and README added.

**6. Comment:** "This takes save, skip, cancel and discard out of the contact-name check for every file ..."
**File:** `evals/golden_wording.py` (lines 63-65, outdated)
**Reply:**

> Narrowed: only "skip" (save, cancel and discard dropped), only as the first word of a Python comment, and never under app/extraction/; the test now covers the prompt-module case too.

**7. Comment:** "Overall this is careful ... Latency / Stale ticket / Answer numbering"
**File:** none (PR overall comment)
**Reply:**

> Stale ticket fixed (AIML-3403). Answers are now named by subject in the README and test names, so no numbers to map. Latency: a client time limit for extract() goes in AIML-3116, before it is on the live path.

## Now (2) -- AIML-3581 review (Suresh's 3 comments, Sainitheesh's README reply)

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

Expect: the log line starts `3336a13`; status only the usual `??` dataset
files; `20a014ccaa19` reference.py, `2f5f57403ba7` test_reference_data.py,
`d92860ebce71` README.md. If any differs, stop and send a screenshot. Only if
all match:

```powershell
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/350f3d1ccd9a2559c1246084cb6e3ba4f464bca0"
foreach ($f in $three) { Invoke-WebRequest "$base/sell-n-tell/$f" -OutFile $f }
uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" @three
uv run pytest tests -q -p no:warnings | Select-Object -Last 1
uvx ruff@0.14.0 check app/extraction/reference.py tests/test_reference_data.py
```

Expect: `2f7af5fd5125` reference.py, `13bfb58de52c` test_reference_data.py,
`be88209a0a20` README.md; 949 passed, 1 failed (the same golden-wording test
as on master), 1 xfailed; `All checks passed!`. If anything else, stop and send
a screenshot. Only then:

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

- AIML-3338: PR updated; waiting for Suresh. Replies only when you send his
  comments; resolve each thread after he says verified.
- AIML-3403, on hold until Andy replies (its dev work is in the stash
  `aiml3403-move`; keep it). Still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1) and one golden run.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow).
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- AIML-3581: review fixes in Now (2).
- AIML-3559 rebuild: after AIML-3581's round; its commit is rebuilt on top of
  the AIML-3581 fix first (both change reference.py), then new dev steps.
