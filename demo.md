# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

Commit 51100de (scorer, baseline on v1.6, README) is pushed on
`feature/AIML-3346-field-values`; `development` has not moved. The pull
request is not raised yet: the check before it found first names from the
golden notes in lines this story added (two prompt examples, the scorer
tests). They are replaced with names in no note, so the prompt changes by
two names and the golden run is made again on it. Jeremy's open quote
question only affects AIML-3338.

Each step ends with a screenshot; wait for the check before the next one.
Every step runs on the branch, from this folder:

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git branch --show-current          # feature/AIML-3346-field-values
$dev = "extract-20261116-230453"; $last = "extract-20261124-010326"
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3346-field-values/sell-n-tell"
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
```

## Step 29b -- which summaries the judge flagged, three runs side by side

Step 29's run (extract-20261126-185411) has every field over 80% (U-01
88.0, U-04 95.6, U-06 86.7, U-07 82.1, U-09 90.9; P1 89.2) and disposition
98.8. Faithfulness is 83.3 (82.2-84.4) against 88.5 on the run before and
89.3 on the 3152 run: the ranges do not overlap, so its cause is read
before the pull request. This prints, per run, the ids the judge flagged
and in how many repeats (ids and counts only).

```powershell
$new = "extract-20261126-181651"; $new2 = "extract-20261126-185411"
$ff = "import json,sys,collections; c=collections.Counter(s['id'] for rep in json.load(open(sys.argv[1],encoding='utf-8'))['cases'] for s in rep if s and s.get('faithful') is False); print(sys.argv[1].split('/')[-2], sum(c.values()), ' '.join(f'{k}x{v}' for k,v in sorted(c.items())))"
foreach ($r in $new2, $new, $last) { uv run python -c $ff "evals/runs/$r/scores_golden.json" }
```

Expected: three lines, `<run> <flags> <id>x<repeats> ...`; the new run
about 45 flags (83.3% of 270), the others about 31 and 29. Send the
screenshot and wait.
