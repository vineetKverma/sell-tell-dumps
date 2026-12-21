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

## Now (2) -- AIML-3559: the hold on every uploaded version file (rebuilt)

This rebuilds AIML-3559's hold on top of
AIML-3581's branch (both change reference.py). Do not touch the stashes.

### Part 1 -- new branch from AIML-3581, check dev's copies

```powershell
git switch feature/AIML-3581-manifest-kinds
git pull
git log --oneline -1
git switch -c feature/AIML-3559-holds
git status --short
$three = "app/extraction/reference.py", "tests/test_reference_data.py", "evals/README.md"
foreach ($f in $three) { cmd /c "git show HEAD:$f > C:\tmp\base_copy.txt"; uv run python -c "import hashlib,sys; print(hashlib.sha256(open('C:/tmp/base_copy.txt','rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], sys.argv[1])" $f }
uv run pytest tests -q -p no:warnings | Select-Object -Last 1
```

Expect: the log line starts `3336a13`; status shows only the usual `??`
dataset files; `20a014ccaa19` reference.py, `2f5f57403ba7`
test_reference_data.py, `d92860ebce71` README.md; the test line (note its
passed and failed counts: Part 2 expects 3 more passed, the same failed).
Send a screenshot. If the log line or a fingerprint differs, stop there.

### Part 2 -- take the files, test, check the hold on the dev bucket

Only after Part 1 matches, in the same terminal (`$three` still set):

```powershell
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/121d8216efd365009e286d51226a40e107b96aa2"
foreach ($f in $three) { Invoke-WebRequest "$base/sell-n-tell/$f" -OutFile $f }
Invoke-WebRequest "$base/tools/aiml3559_hold_check.py" -OutFile C:/tmp/aiml3559_hold_check.py
uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" @three C:/tmp/aiml3559_hold_check.py
uv run pytest tests -q -p no:warnings | Select-Object -Last 1
uvx ruff@0.14.0 check app/extraction/reference.py tests/test_reference_data.py
uv run python C:/tmp/aiml3559_hold_check.py hds-sellntell-reference-dev
git status --short
```

Expect: `aeff34a3b27a` reference.py, `ba7202cdd392` test_reference_data.py,
`64a20892de0f` README.md, `38b0440dcf21` aiml3559_hold_check.py; tests: 3 more
passed than Part 1, the same failed; `All checks passed!`; the hold check
prints `temporary hold: True`, `overwrite: refused (403)`, `cleaned up` and
`HOLD CHECK OK` (it writes one scratch object outside every version folder
and deletes it); status: three `M` and the usual dataset files. Send a
screenshot. Do not commit yet.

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
- AIML-3581: PR to master raised; waiting for Suresh and Sainitheesh.
