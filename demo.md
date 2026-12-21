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

## Now -- AIML-3338 review fixes (Suresh's comments), then two runs

AIML-3559's rebuild waits (Later). If you already ran its Part 1, step 1 sets
those three files aside first.

### Part 1 -- to the AIML-3338 branch, check dev's copies, take the files

```powershell
git status --short
```

Only if `app/extraction/reference.py`, `tests/test_reference_data.py` and
`evals/README.md` show `M` (AIML-3559's Part 1 was run):

```powershell
git stash push -m "aiml3559-rebuild" -- app/extraction/reference.py tests/test_reference_data.py evals/README.md
```

Then:

```powershell
git switch feature/AIML-3338-key-v17
git pull
git log --oneline -1
$files = "app/extraction/extract.py", "evals/golden_wording.py", "evals/extract_eval/run.py", "evals/README.md", "tests/test_extraction.py", "tests/test_golden_wording.py", "tests/test_prompt_rules.py", "tests/test_reference_data.py"
foreach ($f in $files) { cmd /c "git show HEAD:$f > C:\tmp\base_copy.txt"; uv run python -c "import hashlib,sys; print(hashlib.sha256(open('C:/tmp/base_copy.txt','rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], sys.argv[1])" $f }
```

Expect: the log line is `0d0645f AIML-3338: a test holds the code rule to the
code list`; then `2badbaf072a2` extract.py, `e228bf00fce8` golden_wording.py,
`f6fd711235f2` run.py, `457e53fc742b` README.md, `74d82db6345a`
test_extraction.py, `e1ee05911b3a` test_golden_wording.py, `e7b3ce7741d4`
test_prompt_rules.py, `dbe7a5dd10ec` test_reference_data.py. If any differs,
stop and send a screenshot. Only if all match:

```powershell
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/ad87f7362d0a0867f03f12a34ff7606d9ab003d8"
foreach ($f in $files) { Invoke-WebRequest "$base/sell-n-tell/$f" -OutFile $f }
foreach ($t in "codes_moved.py", "codes_rule_probe.py") { Invoke-WebRequest "$base/tools/$t" -OutFile C:/tmp/$t }
uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" @files C:/tmp/codes_moved.py C:/tmp/codes_rule_probe.py
uv run pytest tests -q -p no:warnings | Select-Object -Last 1
uvx ruff@0.14.0 check evals/golden_wording.py tests/test_golden_wording.py tests/test_reference_data.py
uv run python -m evals.golden_wording
git status --short
```

Expect: `21d08d1e6e78` extract.py, `b9b0adb653ad` golden_wording.py,
`e5fdcb1af320` run.py, `7184e058348f` README.md, `ab09ecae93df`
test_extraction.py, `ad917fe7b023` test_golden_wording.py, `a12950c539f3`
test_prompt_rules.py, `31fc9352f63c` test_reference_data.py, `b179ee9fa6fc`
codes_moved.py, `fd4a7c23350a` codes_rule_probe.py; tests 948 passed, 1
xfailed (one more than before); `All checks passed!`; `0 lines hold golden
wording`; git status: the eight files `M` and the usual dataset files. Send a
screenshot. Do not commit.

### Part 2 -- which topics left 99, and the probe (model calls, about an hour)

Only after Part 1 is as expected. Both write ids, topic numbers, codes and
counts only.

```powershell
$out = "\\tsclient\C\tmp\dev_out"
cmd /c "uv run python C:/tmp/codes_moved.py evals/runs/extract-20261218-222832 evals/runs/extract-20261127-163227-v17 evals/runs/extract-20261127-174245-v17 > $out\codes_moved.txt 2>&1"
cmd /c "uv run python C:/tmp/codes_rule_probe.py --reference gs://hds-sellntell-reference-dev > $out\codes_probe.txt 2>&1"
```

Expect: `codes_moved.txt` lists topics and ends with three "key 99 right"
lines (no model calls, seconds); `codes_probe.txt` is a table of five arms,
then topic lines. Tell me when both are written; I read them there. Do not
commit.

## Later (not now)

### Waiting and next

- AIML-3338: after the probe, the prompt is settled, one fresh golden run for
  the PR's numbers, then the replies.
- AIML-3403, on hold until Andy replies (its dev work is in the stash
  `aiml3403-move`; keep it). Still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1) and one golden run.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow).
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- AIML-3581: PR to master raised; waiting for Suresh and Sainitheesh.
- AIML-3559 rebuild (feature/AIML-3559-holds from the AIML-3581 branch): its
  steps come back after AIML-3338's round; if its Part 1 was run, its files
  are in the stash `aiml3559-rebuild`.
