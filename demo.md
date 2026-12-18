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

## Now -- AIML-3338: the final prompt, the agent baseline on v1.7, the golden run

Done: round 2. One version passes the rule set before the run: the reworded
contact rule without the summary lines (event type 94.2, P1 recall 94.3, all
made-up notes right). It is now in the prompt.

All output goes to the shared folder. Paste the whole block:

```powershell
$out = "\\tsclient\C\tmp\dev_out"
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/5e9c26d7317e47ebe44b4d86007b87e31e0dd9e3"
$files = "app/extraction/extract.py", "evals/README.md", "tests/test_extraction.py"
foreach ($f in $files) { Invoke-WebRequest "$base/sell-n-tell/$f" -OutFile $f }
uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" @files | Out-File "$out\final_fp.txt" -Encoding utf8
cmd /c "uv run pytest tests -q > $out\final_tests.txt 2>&1"
cmd /c "uv run python -m evals.golden_wording --require-data > $out\final_wording.txt 2>&1"
$runs = (Get-Content evals/baselines/golden_v1.json -Raw | ConvertFrom-Json).source_run -split ", " | ForEach-Object { ($_ -split "/")[0] }
foreach ($r in $runs) { cmd /c "uv run python -m evals.agent_eval.run full --rescore evals/runs/$r >> $out\final_agent.txt 2>&1" }
$dirs = ($runs | ForEach-Object { "evals/runs/$_/rescore-full" }) -join " "
cmd /c "uv run python -m evals.agent_eval.baseline export $dirs --allow-noisy quick:disposition > $out\final_baseline.txt 2>&1"
cmd /c "uv run python -m evals.extract_eval.run --model gemini-3.8-flash --thinking low --allow-labelling-model --dispositions --reference gs://hds-sellntell-reference-dev > $out\final_run.txt 2>&1"
$new = (Get-ChildItem evals/runs -Directory -Filter "extract-2*" | Where-Object Name -notlike "*-v1*" | Sort-Object Name | Select-Object -Last 1).Name
$a = "extract-20261127-163227-v17"; $b = "extract-20261127-174245-v17"
cmd /c "uv run python -m evals.extract_eval.compare evals/runs/$a evals/runs/$b evals/runs/$new > $out\final_compare.txt 2>&1"
cmd /c "uv run python C:/tmp/miss_table.py --new $new --old $a $b > $out\final_misses.txt 2>&1"
cmd /c "git status --short > $out\final_status.txt 2>&1"
```

It prints nothing while it runs; expect 10 to 20 minutes. When the prompt
comes back, say "done". Do not upload v1.7 or commit yet.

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
