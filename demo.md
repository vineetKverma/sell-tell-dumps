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

## Now -- AIML-3338: find which prompt line lowered event type

Done: golden run read beside the two earlier runs, all on key v1.7. Better:
disposition 94.2 (was 87.4 and 89.7), faithfulness, invented values. Worse:
event type 89.9 (was 95.3 and 96.9) and P1 field recall 88.9 (was 93.5 and
92.7). The new misses are mostly notes where a talk is implied or nobody is
named, so the new contact rule is the suspect. This run takes each prompt
change out in turn and tries a reworded contact rule. Nothing in the repo
changes. 1,176 model calls, about 10 minutes and about $5.

```powershell
$out = "\\tsclient\C\tmp\dev_out"
Invoke-WebRequest "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/582c90e79633d143111ecde3d8be29c765fc7c2a/tools/contact_rule_probe.py" -OutFile C:/tmp/contact_rule_probe.py
uv run python -c "import hashlib; print(hashlib.sha256(open('C:/tmp/contact_rule_probe.py','rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12])" | Out-File "$out\probe_fp.txt" -Encoding utf8
cmd /c "uv run python C:/tmp/contact_rule_probe.py --reference gs://hds-sellntell-reference-dev > $out\probe.txt 2>&1"
Get-ChildItem $out
```

The fourth line prints nothing while it runs; all of it goes to `probe.txt`.
When the prompt comes back, say "done": the output is read from the folder,
no screenshot. Do not upload v1.7 or commit yet.

## Later (not now)

### Waiting and next

- AIML-3338 after the golden run: read the misses, upload v1.7, re-score the
  agent baseline on it (no model calls), paired numbers against the agent,
  commit, PR to master.
- AIML-3403 after AIML-3338 (it is measured on key v1.7): waits on
  Suresh's call above for U-04's shape.
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- Sainitheesh's ask (after AIML-3338): the app must ignore manifest kinds it does
  not know (today a fifth kind stops it at the next restart). Small change in
  reference.py + tests, its own PR to master, before the AIML-3559 rebuild.
- After that: rebuild AIML-3559's sell-n-tell branch on top of it (new files will
  come from poc; the stash `aiml3559-hold` also holds the untracked dataset
  files, so restore those from it, do not drop it). The rebuilt create must
  also set the hold when a retried write turns out to be ours (D-147).
