# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

Key v1.6 is in the bucket and in evals/v1; the agent baseline is re-scored
on it (numbers unchanged, `golden_v1.json` modified, not committed); both
extract() runs are re-scored as `-v16` copies, every changed verdict read;
two scorer fixes (score.py and its test downloaded, 482 passed, not
committed); one golden run with the new prompt done. Jeremy's quote answer only affects AIML-3338.

Each step ends with a screenshot; wait for the check before the next one.
Every step runs on the branch, from this folder:

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git branch --show-current          # feature/AIML-3346-field-values
$dev = "extract-20261116-230453"; $last = "extract-20261124-010326"
```

## Step 27b -- the one topic code missed 3 of 3, and U-09's causes

The golden run (extract-20261126-181651) is read: no INVALID; value
accuracy P1 87.2 (the 3152 run 80.0). Two things left before the PR:
disposition is 27 of 28 in every repeat (81/84 overall, as on the 3152
run, but the same topic each time, so 27 of 28 by majority where the 3152
run had 28), and U-09 is 78.8% right, under the story's 80%.

```powershell
$new = "extract-20261126-181651"
$dp = "import json,sys; [print(s['id'],'r'+str(k+1),'key',t.get('expected_code'),'model',t.get('actual_code'),t.get('actual')) for k,rep in enumerate(json.load(open(sys.argv[1],encoding='utf-8'))['cases']) for s in rep if s for t in s.get('topics') or [] if 'code_ok' in t and not t['code_ok']]"
"-- new run"; uv run python -c $dp "evals/runs/$new/scores_golden.json"
"-- 3152 run"; uv run python -c $dp "evals/runs/$last/scores_golden.json"
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3346-field-values/tools"
Invoke-WebRequest "$raw/field_causes.py" -OutFile C:/tmp/field_causes.py -UseBasicParsing; "$((Get-FileHash C:/tmp/field_causes.py).Hash.Substring(0,12))"
uv run python C:/tmp/field_causes.py $new
```

Expected:

- The two disposition lists: ids, repeat, the key's code and the model's
  (no text). The new run: one id in r1, r2 and r3, plus whichever others.
- The hash `7F0D70A71F8C`.
- `field_causes.py`: per field, each miss's case id and a rule name from its
  fixed list (no values). U-09 is the one to read.

Send screenshots and wait.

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
