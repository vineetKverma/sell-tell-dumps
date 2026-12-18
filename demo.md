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

### 2b -- fix the wording check

The flagged line is a false alarm: a comment that starts with an app command
(a verb), which is also how one contact's name is spelled. The check now
does not read an app command (save, skip, cancel, discard) as a name.

```powershell
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/515164ab53aa033c552f9c1318b7422999dd5b56"
foreach ($f in "evals/README.md", "evals/golden_wording.py", "tests/test_golden_wording.py") { Invoke-WebRequest "$base/sell-n-tell/$f" -OutFile $f }
function fp { uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" @args }
fp evals/README.md evals/golden_wording.py tests/test_golden_wording.py
uv run pytest tests -q
uv run python -m evals.golden_wording --require-data
```

Expect: `cd2064f59fe9` README.md, `e228bf00fce8` golden_wording.py,
`e1ee05911b3a` test_golden_wording.py; 947 passed, 1 xfailed; 0 lines hold
golden wording (49 files). All three right: go straight on to step 3.
Anything else: stop and send the screenshot.

### 3 -- the golden run (270 calls plus the judge; the last ones took about an hour)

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
