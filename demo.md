# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

Key v1.6 is in the bucket and in evals/v1; the agent baseline is re-scored
on it (numbers unchanged, `golden_v1.json` modified, not committed); both
extract() runs are re-scored as `-v16` copies. Jeremy's quote answer only
affects AIML-3338.

Each step ends with a screenshot; wait for the check before the next one.
Every step runs on the branch, from this folder:

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git branch --show-current          # feature/AIML-3346-field-values
$dev = "extract-20261116-230453"; $last = "extract-20261124-010326"
```

## Step 26d -- two scorer fixes, then the two runs re-scored again

The values read in 26c showed two scorer gaps: "backorder" and "back order"
did not match each other (HL-010), and an objection with words added inside
the key's phrase failed (HS-005). Both fixed in `evals/agent_eval/score.py`,
with 10 new test cases. The other rows were the rule working as meant.

```powershell
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
fp evals/agent_eval/score.py tests/test_agent_eval_score.py
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3346-field-values/sell-n-tell"
foreach ($f in "evals/agent_eval/score.py", "tests/test_agent_eval_score.py") { Invoke-WebRequest "$raw/$f" -OutFile $f -UseBasicParsing }
fp evals/agent_eval/score.py tests/test_agent_eval_score.py
uv run pytest tests/ -q
foreach ($r in $dev, $last) { uv run python -m evals.extract_eval.run --rescore "evals/runs/$r-v16" | Select-String -Pattern "re-scoring|INVALID|written" }
```

Expected:

- The first `fp` (before the download): `3c9639d01ecf
  evals/agent_eval/score.py`, `bceb4f272156 tests/test_agent_eval_score.py`.
  Anything else: stop, someone changed them on `development`; don't
  download.
- The second `fp`: `7cb5277cfc9e evals/agent_eval/score.py`,
  `e5c47fe2efdb tests/test_agent_eval_score.py`.
- Tests: 482 passed, 1 xfailed.
- Each re-score prints `re-scoring run 1/3` to `3/3` and no INVALID.

Then the same rows as 26c again (screen only):

```powershell
$py = "import json,sys; ids=set(sys.argv[2].split(',')); [print(s['id'],f['field'],'r'+str(k+1),f['outcome']+('/ok' if f.get('value_ok') else ''),'| key:',f.get('expected'),'| model:',f.get('actual')) for k,rep in enumerate(json.load(open(sys.argv[1],encoding='utf-8'))['cases']) for s in rep if s for f in s.get('fields') or [] if s['id']+':'+f['field'] in ids]"
"-- development"; uv run python -c $py "evals/runs/$dev-v16/scores_golden.json" "HS-005:U-06,HL-010:U-07,HL-003:U-04,IS-008:U-04,HL-004:U-09"
"-- 3152 run";   uv run python -c $py "evals/runs/$last-v16/scores_golden.json" "HS-005:U-06,HL-002:U-09"
```

Expected: HL-010 U-07 `TP/ok` in all 3 repeats on development's run;
HS-005 U-06 `TP/ok` in r1 and r3 on the 3152 run (r2 says another verb and
stays `TP`, as does development's r3 with the note's misspelling); every
other row as in 26c. Send the screenshot and wait; don't commit yet.

## Step 27 -- one golden extract() run with the new prompt (model calls)

The same settings as AIML-3152's runs, on v1.6 with the new scorer:

```powershell
uv run python -m evals.extract_eval.run --model gemini-3.8-flash --thinking low --allow-labelling-model --dispositions
$new = (Get-ChildItem evals/runs -Directory -Filter "extract-*" | Where-Object { $_.Name -notlike "*-v16" } | Sort-Object Name | Select-Object -Last 1).Name
$new
Select-String -Path "evals/runs/$new/scorecard_golden.md" -Pattern "Disposition by|Cost:|^\| all|^\| event_type|^\| topic_status|^\| over_claimed|^\| disposition|^\| faithfulness|golden set differs|INVALID"
(Get-Content "evals/runs/$new/summary.json" -Raw | ConvertFrom-Json).sets.golden.value_accuracy
uv run python C:/tmp/field_check.py $new "$dev-v16"
```

Expected:

- No INVALID, and no "golden set differs" (the baseline is on v1.6).
- Event type, topic status and disposition about where AIML-3152 left them
  (disposition 28 of 28 by majority on its last run). A drop there means
  the field rules disturbed something else; send the screenshot and stop.
- `field_check.py` prints each field's counts on the new run, next to
  development's.

Send screenshots of all of it and wait. Then, for every field below 80%
right (the story's bar), the misses left get their cause in writing with
`field_causes.py` (ids and rule names only); `field_values.py` on screen
only if a row can't be decided without its values.

## Step 28 -- the pull request

Written once Step 27 is read. It will hold:

- First a fingerprint check of dev's `evals/README.md` against the version
  the edit is made on, since others' work came with `development`.
- `evals/README.md`: the places that name v1.5 move to v1.6 (the committed
  baseline, the 28 scored topics, the fetch command and the INVALID note);
  a short paragraph on how field values are scored (part by part, several
  items, "rep").
- The commit: `evals/baselines/golden_v1.json` and the README.
- The pull request title and description, with the re-score and golden run
  numbers, and the known limits: the three notes with several next steps
  keep one; the story's AC2 says "inside v1.5", the key is v1.6 so the
  committed baseline keeps its key.
