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

## Now -- AIML-3338 review fixes (Suresh's comments): what changed in the run

Parts 1-3 done: the eight files on `feature/AIML-3338-key-v17` (949 passed),
the probe read, golden run extract-20261221-220328 written (0 errors).

### Part 4 -- which cases' event type changed (no model calls, seconds)

```powershell
$out = "\\tsclient\C\tmp\dev_out"
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/89a48b96d65594a63974298cb042c44578d90e87"
Invoke-WebRequest "$base/tools/run_diff.py" -OutFile C:/tmp/run_diff.py
uv run python -c "import hashlib; print(hashlib.sha256(open('C:/tmp/run_diff.py','rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12])"
cmd /c "uv run python C:/tmp/run_diff.py evals/runs/extract-20261218-222832 evals/runs/extract-20261221-220328 > $out\review_diff.txt 2>&1"
```

Expect: `91e4ff310a5f`; `review_diff.txt` written (case ids, field ids and
event-type labels only; do not add --show). Tell me when written. Do not
commit.

## Later (not now)

### Waiting and next

- AIML-3338: after the probe, the prompt is settled, one fresh golden run for
  the PR's numbers, then the replies.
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
- AIML-3559 rebuild (feature/AIML-3559-holds from the AIML-3581 branch): its
  steps come back after AIML-3338's round (not started on dev).
