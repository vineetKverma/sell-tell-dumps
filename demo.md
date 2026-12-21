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

Paste each under its thread; do not resolve until Suresh says verified. All
fixes are in `c1eb8a3` and `ad5cce2`.

1. Code regex only matches a plain space:

   > Fixed: the test now collapses whitespace before matching, like the other prompt tests.

2. Eval should stop when the bucket's codes differ from the repo's:

   > Fixed: with --dispositions the eval now stops INVALID (exit 2) before any model call when the reference codes differ from the repo's file; test and README added.

3. save/skip/cancel/discard exempt everywhere:

   > Narrowed: only "skip", only as the first word of a Python comment, and never in app/extraction/ (the prompt module); a test covers each case.

4. Contact fallback collides with "unnamed counts as met":

   > Tried your clause: event type got worse on one-line notes that name nobody (right 6 of 12 instead of 11), so the current line stays and the README states the overlap as a known limit.

5. A later order is still pushed toward code 2:

   > Added your wording: "one the customer will place later is not code 2"; the codes test checks it.

6. Refusal catch-all moved topics off 99; sign-up sentence:

   > The sign-up sentence now comes before the refusal sentence. Measured the catch-all: without it 42 of 48 key-99 topics were right against 43 of 48 with it, so it stays; the final run has 41 of 48 key-99 and 39 of 39 real codes right.

7. Overall (stale ticket, answer numbering, latency):

   > The ticket now says AIML-3403, and answers are named by subject, so there is no numbering to map. Latency: a client time limit for extract() goes in AIML-3116, before it is on the live path.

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
