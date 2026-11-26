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

## Step 27c -- the values of U-09's misses and U-06's new ones (screen only)

Run extract-20261126-181651 is read: value accuracy P1 87.2 (the 3152 run
80.0); disposition's one topic missed 3 of 3 is IS-002 "not discussed"
(the borderline mention the 3152 run missed 1 of 3). U-09 is 78.8%, under
the story's 80%, and field_causes leaves most of its 28 misses "needs
reading"; U-06's 7 invented values are new with this prompt. This prints
those rows' values, sorted by case. The screenshot is for reading, then
deleted; nothing is saved.

```powershell
$new = "extract-20261126-181651"
$bad = "import json,sys; fs=set(sys.argv[2].split(',')); rows=[(s['id'],f['field'],'r'+str(k+1),f['outcome'],'| key:',str(f.get('expected')),'| model:',str(f.get('actual'))) for k,rep in enumerate(json.load(open(sys.argv[1],encoding='utf-8'))['cases']) for s in rep if s for f in s.get('fields') or [] if f['field'] in fs and f['outcome'] in ('TP','FN','FP') and not (f['outcome']=='TP' and f.get('value_ok'))]; [print(*r) for r in sorted(rows)]"
uv run python -c $bad "evals/runs/$new/scores_golden.json" "U-09"
uv run python -c $bad "evals/runs/$new/scores_golden.json" "U-06"
```

Expected: 28 U-09 lines and 9 U-06 lines, `id field rN outcome | key: ...
| model: ...` (`TP` = both have a value, scored wrong; `FN` missed; `FP`
invented). Send the screenshots and wait.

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
