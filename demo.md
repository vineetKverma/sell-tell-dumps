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

## Now -- AIML-3338 review fixes (Suresh's comments): what changed in the run

Parts 1-6 done: the prompt is settled (the PR's contact wording stays; the
code lines change). Three files change once more, then the final run.

### Part 7 -- check dev's copies, take three files

```powershell
$three = "app/extraction/extract.py", "tests/test_extraction.py", "evals/README.md"
uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" @three
```

Expect: `21d08d1e6e78` extract.py, `ab09ecae93df` test_extraction.py,
`7184e058348f` README.md. If any differs, stop and send a screenshot. Only if
all match:

```powershell
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/5fed51e2734aa5c6cb3fbeb3fd0d652cd43141e1"
foreach ($f in $three) { Invoke-WebRequest "$base/sell-n-tell/$f" -OutFile $f }
uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" @three
uv run pytest tests -q -p no:warnings | Select-Object -Last 1
uv run python -m evals.golden_wording
```

Expect: `2332f6f6f3a8` extract.py, `a1bb0c816df3` test_extraction.py,
`4fb00d9d875b` README.md; 949 passed, 1 xfailed; `0 lines hold golden
wording`. Send a screenshot.

### Part 8 -- the final golden run (about 15 min)

Only after Part 7 is as expected:

```powershell
$out = "\\tsclient\C\tmp\dev_out"
cmd /c "uv run python -m evals.extract_eval.run --model gemini-3.8-flash --thinking low --allow-labelling-model --dispositions --reference gs://hds-sellntell-reference-dev > $out\final_review_run.txt 2>&1"
```

Expect: `final_review_run.txt` ends with the run folder (extract-...); no
`INVALID`. Tell me when written. Do not commit.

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
  steps come back after AIML-3338's round (not started on dev).
