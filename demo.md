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

The wording probe is read and the fix is picked. Now: put it on dev, test it, and
run the golden set twice. No commit and no reply on the PR yet.

### Part 1 -- check dev's copies (nothing changes)

```powershell
git status --short
uv run python -c "import hashlib; [print(f, hashlib.sha256(open(f,'rb').read().replace(b'\r\n', b'\n')).hexdigest()[:12]) for f in ('app/extraction/extract.py', 'tests/test_extraction.py', 'evals/README.md')]"
```

Expect: no ` M` files, and `2332f6f6f3a8`, `a1bb0c816df3`, `ea32e61d5b42`. If one
differs, stop and send me a screenshot.

### Part 2 -- the three files, then the tests

```powershell
$out = "\\tsclient\C\tmp\dev_out"
$sha = "34c27d27c8b55efd5d976ccfdd3bb20adfa1755a"
foreach ($f in "app/extraction/extract.py", "tests/test_extraction.py", "evals/README.md") { Invoke-WebRequest "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/$sha/sell-n-tell/$f" -OutFile $f -UseBasicParsing }
uv run python -c "import hashlib; [print(f, hashlib.sha256(open(f,'rb').read().replace(b'\r\n', b'\n')).hexdigest()[:12]) for f in ('app/extraction/extract.py', 'tests/test_extraction.py', 'evals/README.md')]"
git diff --stat
uv run pytest -q tests 2>&1 | Select-Object -Last 3
uv run ruff check app/extraction/extract.py tests/test_extraction.py
uv run python -m evals.golden_wording
```

Expect: `591c42d79b45`, `1e7f33d1dab9`, `c50b5ec9ebcd`; 3 files changed; 0 failed
and 1 xfailed (949 passed, or more: the untracked test files count too); ruff clean; 0 lines of golden wording. Send me a screenshot if
anything differs; otherwise go on.

### Part 3 -- the golden set twice (about 15 min, about $2.40 plus the judge)

```powershell
$g = "uv run python -m evals.extract_eval.run --model gemini-3.8-flash --thinking low --allow-labelling-model --dispositions --reference gs://hds-sellntell-reference-dev"
cmd /c "$g > $out\golden_a.txt 2>&1"
cmd /c "$g > $out\golden_b.txt 2>&1"
$new = Get-ChildItem evals\runs -Directory -Filter "extract-*" | Sort-Object LastWriteTime | Select-Object -Last 2 | ForEach-Object { "evals/runs/" + $_.Name }
$new
cmd /c "uv run python C:/tmp/key99_why.py $new > $out\golden_ab_why.txt 2>&1"
```

Expect: `$new` lists two folders with today's date. Then send the Part 2
screenshot and tell me "written". Do not commit.

## Later (not now)

### Waiting and next

- AIML-3338: after the golden runs: the commit, the reply and the new description.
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
