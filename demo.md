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

## Now -- AIML-3338: make key v1.7 and do the golden run

Jeremy's last answer (nobody reached: name the person the visit was for) is
what the prompt and the key already say, so the prompt does not change. The
key script no longer waits on anything.

Done: files in, key v1.7 made and in `evals/v1` (`595529946be5`).

### 2b -- one line to look at before the golden run

945 passed, 1 failed: the golden-wording check flags line 264 of
`tests/test_aiml_3014_dialogue_tools.py` against HL-003. Key v1.7 writes
HL-003's contacts one by one, so each is now checked as a name by itself.
The golden run makes the same check first and would stop INVALID, so do not
start it yet. Show the line (read only):

```powershell
uv run python -m evals.golden_wording --require-data
Get-Content tests/test_aiml_3014_dialogue_tools.py | Select-Object -Skip 255 -First 16
git log --oneline -3 -- tests/test_aiml_3014_dialogue_tools.py
```

Send the screenshot; the fix comes here next.

### 3 -- after 2b is fixed: the golden run (270 calls plus the judge; the last ones took about an hour)

```powershell
uv run python -m evals.extract_eval.run --model gemini-3.8-flash --thinking low --allow-labelling-model --dispositions --reference gs://hds-sellntell-reference-dev
$new = (Get-ChildItem evals/runs -Directory -Filter "extract-*" | Sort-Object LastWriteTime | Select-Object -Last 1).Name; $new
uv run python -m evals.extract_eval.compare "evals/runs/$new"
Get-ChildItem evals/runs -Directory | Sort-Object Name | Select-Object -Last 25 Name
```

The scorecard will say the golden set differs from the baseline's: expected,
the agent baseline is re-scored on v1.7 next. Send a screenshot
of the end of step 3 (the `compare` table and the folder list). Do
not commit yet.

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
