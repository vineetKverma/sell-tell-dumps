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

Parts 1-8 done: the settled prompt on dev (not committed); final golden run
extract-20261221-223542 (0 errors).

### Part 9 -- extract() against the agent on the final run (no model calls)

```powershell
$out = "\\tsclient\C\tmp\dev_out"
Invoke-WebRequest "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/1fdcb3dae355733859a3e72649b88b6d4e14bcb4/tools/paired_agent.py" -OutFile C:/tmp/paired_agent.py
uv run python -c "import hashlib; print(hashlib.sha256(open('C:/tmp/paired_agent.py','rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12])"
$runs = "full-20261119-234138", "full-20261120-113919", "full-20261120-141514", "full-20261122-211005", "full-20261122-233919"
$dirs = ($runs | ForEach-Object { "evals/runs/$_/rescore-full" }) -join " "
cmd /c "uv run python C:/tmp/paired_agent.py --agent $dirs --extract extract-20261221-223542 > $out\final_paired.txt 2>&1"
```

Expect: `131e64fcdded`; `final_paired.txt` written (ids and counts only).

### Part 10 -- commit and push (same branch, adds to the open PR)

```powershell
git status --short
git add app/extraction/extract.py evals/golden_wording.py evals/extract_eval/run.py evals/README.md tests/test_extraction.py tests/test_golden_wording.py tests/test_prompt_rules.py tests/test_reference_data.py
git commit -m "AIML-3338: a later order is not code 2, eval codes held to the repo's file, narrower name exemption"
git push
git log --oneline -3
```

Expect: status shows the eight files `M` and the usual `??` dataset files;
only the eight are added; push to `feature/AIML-3338-key-v17`; the log's top
line is the new commit over `0d0645f`. Send a screenshot.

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
