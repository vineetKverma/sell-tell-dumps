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

## Now -- AIML-3338: second and last round on the contact rule

Done: round 1. The contact rule and the summary lines each cost event type
about 3 points. A reworded contact rule got the contact outcome back (102 ->
115 right of 120) but wrote unnamed people down and lost a contact reached by
email. This round fixes both and tries it with the summary lines kept, removed,
and limited to the summaries, this time with the faithfulness judge. Nothing in
the repo changes. 1,160 extraction calls (about $5) plus 1,080 judge calls.

```powershell
$out = "\\tsclient\C\tmp\dev_out"
Invoke-WebRequest "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/be629de9a0da544f47d1eef5b33dbc8296acc887/tools/contact_rule_probe.py" -OutFile C:/tmp/contact_rule_probe.py
uv run python -c "import hashlib; print(hashlib.sha256(open('C:/tmp/contact_rule_probe.py','rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12])" | Out-File "$out\probe2_fp.txt" -Encoding utf8
cmd /c "uv run python C:/tmp/contact_rule_probe.py --reference gs://hds-sellntell-reference-dev > $out\probe2.txt 2>&1"
```

It prints nothing while it runs; round 1 took 11 minutes, this one also waits
for the judge, so longer. When the prompt comes back, say "done". Do not
upload v1.7 or commit yet.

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
