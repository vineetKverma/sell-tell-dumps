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

## Now -- AIML-3338: what the model wrote where it missed (no model calls)

Done: key v1.7 final (`ad71e6057592`), 947 passed, golden wording 0, all runs
re-scored, agent baseline exported from the five runs.

Every miss needs its cause written before the PR. The notes and labels are
read; for the wrong values the model's own words are needed. Short: stays in
the terminal, send a screenshot. Do not save it to a file (it prints values).

```powershell
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/02e25d72623b9699ec47fe27f76112b83f2b5bbc"
foreach ($f in "miss_values.py", "faith_read.py") { Invoke-WebRequest "$base/tools/$f" -OutFile "C:/tmp/$f" }
uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" C:/tmp/miss_values.py C:/tmp/faith_read.py
uv run python C:/tmp/miss_values.py extract-20261218-222832
uv run python C:/tmp/faith_read.py extract-20261218-222832
```

Expect: `e765b4c3afe2` miss_values.py, `50367f03e609` faith_read.py; then one
line per wrong value, and the cases whose summary was flagged in all three
repeats (counts only). Do not upload v1.7 or commit yet.

## Later (not now)

### Waiting and next

- AIML-3338 after the final run: a cause for every miss, upload v1.7, paired
  numbers against the agent, README numbers, commit, PR to master.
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
