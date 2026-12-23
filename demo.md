# Your steps

Dev clone: `C:\Developer\sellNtell\sell-n-tell`. Do the steps in order; each ends with
what to send back.

AIML-3195 is merged into master (Jira Done). The dev stash `aiml3559-hold`
holds the AIML-3559 hold work and the untracked `evals/dataset/`,
`tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it (do not drop or pop it).

## Waiting on -- AIML-3403 only (nothing blocks AIML-3338)

Suresh has the Salesforce field questions. If there is no reply yet, add:

> Should we go ahead on this, or check these with the Salesforce team first?

## Now -- AIML-3338: Suresh's open thread on the 99 topics

Both golden runs with the fix pass every limit. Now: commit and push it, and one
comparison for the PR text. No reply on the PR yet; the reply and the full new
description come here next.

### Part 1 -- commit and push (same branch, adds to the open PR)

```powershell
git status --short
git add app/extraction/extract.py tests/test_extraction.py evals/README.md
git diff --cached --stat
git commit -m "AIML-3338: interest alone is code 99, not code 1"
git push
git log --oneline -2
```

Expect: status shows three files `M` and the usual `??` files; only the three are
staged, 21 insertions and 14 deletions; the log's top line is the new commit over
`ad5cce2`.

### Part 2 -- extract() against the agent on both runs (no model calls)

```powershell
$out = "\\tsclient\C\tmp\dev_out"
Invoke-WebRequest "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/1fdcb3dae355733859a3e72649b88b6d4e14bcb4/tools/paired_agent.py" -OutFile C:/tmp/paired_agent.py -UseBasicParsing
uv run python -c "import hashlib; print(hashlib.sha256(open('C:/tmp/paired_agent.py','rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12])"
$runs = "full-20261119-234138", "full-20261120-113919", "full-20261120-141514", "full-20261122-211005", "full-20261122-233919"
$dirs = ($runs | ForEach-Object { "evals/runs/$_/rescore-full" }) -join " "
cmd /c "uv run python C:/tmp/paired_agent.py --agent $dirs --extract extract-20261223-194832 extract-20261223-195342 > $out\paired_ab.txt 2>&1"
```

Expect: `131e64fcdded`; `paired_ab.txt` written. Then send a screenshot of both
parts.

## Later (not now)

### Waiting and next

- AIML-3338: after the commit: the reply and the new description.
  Resolve each thread after Suresh says verified.
- AIML-3403, on hold until Andy replies (its dev work is in the stash
  `aiml3403-move`; keep it). Still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1) and one golden run.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow).
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- AIML-3581: all replies posted; waiting for Suresh. Resolve each thread after
  he says verified. When it merges, the AIML-3559 branch moves onto master and
  its PR is raised.

### AIML-3559 and AIML-3581 messages (skip any you already sent)

#### Part 1 -- Teams, to Sainitheesh

> Hi Sainitheesh, a question on AIML-3559. The infra part is merged and the ticket is closed, but the other half, the hold on each version file in the sell-n-tell upload command, is not in master yet. It is built and checked on dev (an overwrite is refused). I'll open the sell-n-tell PR for it once AIML-3581 merges, as both change the same file.
>
> Are we allowed to reopen AIML-3559 for this, or should I create a new ticket?

#### Part 2 -- Jira comment (can go now)

AIML-3581:

> Done: second review round pushed (upload options come from the kinds list, a refusal names the missing kind).
> Next: Suresh to verify, then merge.

#### Part 3 -- after Sainitheesh answers

If he says reopen: move AIML-3559 to In Progress and add this comment. If he says
new ticket: leave AIML-3559 as it is and tell me; the story text comes here.

> Reopened: the infra part is merged, but the upload hold is not in sell-n-tell master yet; it is built and checked on dev.
> Next: raise its PR once AIML-3581 is merged, as both change the same file.
