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

## Now -- AIML-3338: key v1.7 made again, everything re-scored (no extraction calls)

Done: final prompt in, 946 passed, golden run `extract-20261218-222832`:
event type 96.1, P1 recall 93.2, 0 errors.

Two things to repair:
- Key v1.7 turned three notes into Meetings but left their contact outcome
  empty; the rule since v1.3 fills it. Fixed in the script; the key is made
  again from v1.6 (from the bucket).
- Two of the five agent re-scores did not run (two commands wrote to one
  file), so the agent baseline was not exported. Now one file each.

### Part 1 -- the key (short; stays in the terminal)

```powershell
$out = "\\tsclient\C\tmp\dev_out"
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/3686fb75d89982bfa08f174f5a5f8ba0c890a0dd"
foreach ($f in "evals/dataset/fix_answers_v17.py", "tests/test_dataset_fix_answers_v17.py") { Invoke-WebRequest "$base/sell-n-tell/$f" -OutFile $f }
Invoke-WebRequest "$base/tools/paired_agent.py" -OutFile C:/tmp/paired_agent.py
function fp { uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" @args }
fp evals/dataset/fix_answers_v17.py tests/test_dataset_fix_answers_v17.py C:/tmp/paired_agent.py
New-Item -ItemType Directory -Force C:/tmp/golden_v1.6 | Out-Null
gcloud storage cp "gs://sellntell-eval-np/golden_v1.6/golden_v1.evalset.json" C:/tmp/golden_v1.6/
uv run python -m evals.dataset.fix_answers_v17 C:/tmp/golden_v1.6/golden_v1.evalset.json C:/tmp/golden_v1.7
Copy-Item C:/tmp/golden_v1.7/* evals/v1/ -Force
fp evals/v1/golden_v1.evalset.json
Remove-Item -Recurse C:/tmp/golden_v1.6, C:/tmp/golden_v1.7
```

Expect: `6c11126441d8` fix_answers_v17.py, `72880c79b9a4`
test_dataset_fix_answers_v17.py, `131e64fcdded` paired_agent.py; `written: ...
(3 topics, 4 event types, 10 field values, 10 contacts)`; the last
fingerprint `ad71e6057592`. If not, stop and send a screenshot.

### Part 2 -- re-score and compare (long; goes to the shared folder)

```powershell
cmd /c "uv run pytest tests -q > $out\r2_tests.txt 2>&1"
cmd /c "uv run python -m evals.golden_wording --require-data > $out\r2_wording.txt 2>&1"
$runs = (Get-Content evals/baselines/golden_v1.json -Raw | ConvertFrom-Json).source_run -split ", " | ForEach-Object { ($_ -split "/")[0] }
foreach ($r in $runs) { cmd /c "uv run python -m evals.agent_eval.run full --rescore evals/runs/$r > $out\r2_agent_$r.txt 2>&1" }
$dirs = ($runs | ForEach-Object { "evals/runs/$_/rescore-full" }) -join " "
cmd /c "uv run python -m evals.agent_eval.baseline export $dirs --allow-noisy quick:disposition > $out\r2_baseline.txt 2>&1"
$new = "extract-20261218-222832"; $a = "extract-20261127-163227-v17"; $b = "extract-20261127-174245-v17"
foreach ($r in $new, $a, $b) { cmd /c "uv run python -m evals.extract_eval.run --rescore evals/runs/$r > $out\r2_$r.txt 2>&1" }
cmd /c "uv run python -m evals.extract_eval.compare evals/runs/$a evals/runs/$b evals/runs/$new > $out\r2_compare.txt 2>&1"
cmd /c "uv run python C:/tmp/miss_table.py --new $new --old $a $b > $out\r2_misses.txt 2>&1"
cmd /c "uv run python C:/tmp/paired_agent.py --agent $dirs --extract $new > $out\r2_paired.txt 2>&1"
cmd /c "git status --short > $out\r2_status.txt 2>&1"
```

It prints nothing while it runs. When the prompt comes back, say "done". Do
not upload v1.7 or commit yet.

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
