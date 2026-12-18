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

### 1 -- get the files and make the key

In `C:\Developer\sellNtell\sell-n-tell`, on `feature/AIML-3338-key-v17`:

```powershell
git branch --show-current
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/1e7342c40aa6ea783206bfd7992469081296fc71"
foreach ($f in "evals/README.md", "evals/dataset/fix_answers_v17.py", "tests/test_dataset_fix_answers_v17.py") { Invoke-WebRequest "$base/sell-n-tell/$f" -OutFile $f }
function fp { uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" @args }
fp evals/README.md evals/dataset/fix_answers_v17.py tests/test_dataset_fix_answers_v17.py
uv run python -m evals.dataset.fix_answers_v17 evals/v1/golden_v1.evalset.json C:/tmp/golden_v1.7
```

Expect:
- fingerprints `5f8b1fdbc355` README.md, `b720809225b7` fix_answers_v17.py,
  `4db22f356c91` test_dataset_fix_answers_v17.py;
- `written: ... (3 topics, 4 event types, 7 field values, 10 contacts)` and
  sha256 starting `595529946be5`.

If it says `not applied`, or the sha256 differs, stop and send the screenshot.

### 2 -- use it here and check

```powershell
Copy-Item C:/tmp/golden_v1.7/* evals/v1/ -Force
fp evals/v1/golden_v1.evalset.json
Remove-Item -Recurse C:/tmp/golden_v1.7
uv run pytest tests -q
uv run python -m evals.golden_wording --require-data
```

Expect: `595529946be5`; 946 passed, 1 xfailed (one test removed); 0 lines
hold golden wording. The v1.7 upload to the bucket comes after the run is
read, so do not upload it now.

### 3 -- the golden run (270 calls plus the judge; the last ones took about an hour)

```powershell
uv run python -m evals.extract_eval.run --model gemini-3.8-flash --thinking low --allow-labelling-model --dispositions --reference gs://hds-sellntell-reference-dev
$new = (Get-ChildItem evals/runs -Directory -Filter "extract-*" | Sort-Object LastWriteTime | Select-Object -Last 1).Name; $new
uv run python -m evals.extract_eval.compare "evals/runs/$new"
Get-ChildItem evals/runs -Directory | Sort-Object Name | Select-Object -Last 25 Name
```

The scorecard will say the golden set differs from the baseline's: expected,
the agent baseline is re-scored on v1.7 next. Send screenshots of steps 1 and
2, and of the end of step 3 (the `compare` table and the folder list). Do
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
