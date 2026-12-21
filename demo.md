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

Parts 1-4 done: the eight files on `feature/AIML-3338-key-v17` (949 passed),
the probe and the golden run read; event type changed in 12 cases.

### Part 5 -- is the new contact clause behind it (model calls, a few minutes)

```powershell
$out = "\\tsclient\C\tmp\dev_out"
Invoke-WebRequest "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/4a6992526104e9fb0548906152b7b157b2349ecf/tools/event_cases_probe.py" -OutFile C:/tmp/event_cases_probe.py
uv run python -c "import hashlib; print(hashlib.sha256(open('C:/tmp/event_cases_probe.py','rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12])"
cmd /c "uv run python C:/tmp/event_cases_probe.py --reference gs://hds-sellntell-reference-dev > $out\event_probe.txt 2>&1"
```

Expect: `d5d3503d2ae2`; `event_probe.txt` with three "errors" lines, then a line
per case and three totals (ids, labels, counts only). Tell me when written.
Do not commit.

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
