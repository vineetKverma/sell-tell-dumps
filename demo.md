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

No code change and no commit: three runs that answer Suresh. Do not reply on
the PR yet; the reply comes here after the results.

### Part 1 -- the right branch, the two tools, the saved runs (no model calls)

```powershell
cd C:\Developer\sellNtell\sell-n-tell
git status --short
git switch feature/AIML-3338-key-v17
git log --oneline -1
$sha = "8b6a586e521555286f4bade597997c135e956b1d"
foreach ($t in "key99_why.py", "key99_probe.py") { Invoke-WebRequest "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/$sha/tools/$t" -OutFile "C:\tmp\$t" -UseBasicParsing }
uv run python -c "import hashlib; [print(f, hashlib.sha256(open(f,'rb').read().replace(b'\r\n', b'\n')).hexdigest()[:12]) for f in ('app/extraction/extract.py', 'C:/tmp/key99_why.py', 'C:/tmp/key99_probe.py')]"
$out = "\\tsclient\C\tmp\dev_out"
$r = "evals/runs"
cmd /c "uv run python C:/tmp/key99_why.py $r/extract-20261127-163227-v17 $r/extract-20261127-174245-v17 $r/extract-20261218-222832 $r/extract-20261221-220328 $r/extract-20261221-223542 > $out\key99_why.txt 2>&1"
```

Expect: `git status` lists no changed (` M`) files; the last commit is `ad5cce2`;
fingerprints `2332f6f6f3a8`, `b036ab4f8049`, `895fb5e54dae`. If any
differs, stop and send me a screenshot.

### Part 2 -- the probe (1,000 calls, about $4.40)

```powershell
cmd /c "uv run python C:/tmp/key99_probe.py --reference gs://hds-sellntell-reference-dev > $out\key99_probe.txt 2>&1"
```

Expect: a table of six arms with 0 errors; no `INVALID`.

### Part 3 -- one more golden run of the final prompt (about $1.20 plus the judge)

```powershell
cmd /c "uv run python -m evals.extract_eval.run --model gemini-3.8-flash --thinking low --allow-labelling-model --dispositions --reference gs://hds-sellntell-reference-dev > $out\golden_again.txt 2>&1"
$new = (Get-ChildItem evals\runs -Directory -Filter "extract-*" | Sort-Object LastWriteTime | Select-Object -Last 1).Name
$new
cmd /c "uv run python C:/tmp/key99_why.py $r/$new > $out\golden_again_why.txt 2>&1"
```

Expect: `$new` is a folder with today's date. Then tell me "all written"; I read
the four files here. Do not commit.

## Later (not now)

### Waiting and next

- AIML-3338: after the runs above, the reply and any description change. Resolve
  each thread after Suresh says verified.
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
