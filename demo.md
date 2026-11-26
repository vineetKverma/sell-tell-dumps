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

## Step 29c -- the judge's reasons for the new run's flags (screen only)

Step 29b: 45 flags on the new run against 31 and 29. The same three notes
are flagged 3 of 3 in every run (IS-007, MH-014, TR-007); the rest spread
over 22 notes, most 1 or 2 of 3, eight of them never flagged before
(HL-011, HS-007, IN-005, IN-011, IS-003, IS-013, MH-013, TR-014). The only
prompt change was three names in two U-01 examples, which summaries do
not use. To tell a judge's swing from a real fault, this prints the
claims the judge called unsupported, for every flag but those three
notes. It prints summary text: the screenshot is for reading, then
deleted; nothing is saved.

```powershell
$new2 = "extract-20261126-185411"
$fr = "import json,sys; skip=set(sys.argv[2].split(',')); rows=sorted((s['id'],k+1,str(s.get('unsupported'))) for k,rep in enumerate(json.load(open(sys.argv[1],encoding='utf-8'))['cases']) for s in rep if s and s.get('faithful') is False and s['id'] not in skip); [print(f'{i} r{k}: {u}') for i,k,u in rows]"
uv run python -c $fr "evals/runs/$new2/scores_golden.json" "IS-007,MH-014,TR-007"
```

Expected: 36 lines `<id> r<n>: [<the claims>]`. Send the screenshot and
wait.
