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

## Now -- AIML-3338 review fixes (Suresh's comments), then two runs

Part 1 done: dev on `feature/AIML-3338-key-v17` with the eight files (all
fingerprints right); 949 passed, 1 xfailed; ruff clean; golden wording 0.

### Part 2 -- which topics left 99, and the probe (model calls, about an hour)

Only after Part 1 is as expected. Both write ids, topic numbers, codes and
counts only.

```powershell
$out = "\\tsclient\C\tmp\dev_out"
cmd /c "uv run python C:/tmp/codes_moved.py evals/runs/extract-20261218-222832 evals/runs/extract-20261127-163227-v17 evals/runs/extract-20261127-174245-v17 > $out\codes_moved.txt 2>&1"
cmd /c "uv run python C:/tmp/codes_rule_probe.py --reference gs://hds-sellntell-reference-dev > $out\codes_probe.txt 2>&1"
```

Expect: `codes_moved.txt` lists topics and ends with three "key 99 right"
lines (no model calls, seconds); `codes_probe.txt` is a table of five arms,
then topic lines. Tell me when both are written; I read them there. Do not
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
