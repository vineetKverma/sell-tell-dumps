# AIML-3152 -- what is left

Run everything in `C:/Developer/sellNtell/sell-n-tell`. Do the steps in order;
do not start a step until the one before it is confirmed.

## Done

- `development` merged in; review rounds one and two fixed (`3bc5683`,
  `15a1bb2`); agent baseline committed (`1d97230`).
- The two misses traced (HL-005, IS-010); the questions to Jeremy; follow-up
  story AIML-3338 created; the reply under the first reminder posted.

## The third review round asks for

- **"ft." before a capital** (`extract.py`): split after "ft." unless a
  lowercase word follows, plus a test for "Pool is 40 ft. Wants heaters.".
- **The baseline gate** (`golden_v1.json`): leave quick-mode disposition out
  of the verdict (one topic is 11 points) and add two full runs, so the
  full-mode limit does not rest on three equal runs.
- **The description** is out of date: it is replaced after the measurements,
  with the agent before/after and the re-run `extract()`.

Plan: **Step 1** the files and the tests (no commit yet); **Step 2** the
measurements (`extract()` once, two full agent runs, the baseline
re-export; about 3.5 hours, unattended); **Step 3** the README figures, one
commit and push; **Step 4** the replies and the new description.

## Before anything: the `fp` function and the download address

Paste once in the terminal (again in every new terminal):

```powershell
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3152-extract-followup"
```

## Step 1 -- six files, the tests, the split check (no commit yet)

First, the two eval files as they are now on dev (they must match the copies
these changes start from):

```powershell
git log --oneline -1
git status --short
fp evals/agent_eval/baseline.py evals/agent_eval/run.py
```

- `git log` must show `1d97230`; `git status --short` shows no ` M` line.
- `fp` must print `734a4a846fdd` and `2ce803a13dba`. **If either differs,
  stop and send the output**: dev has a newer version and the change has to
  be rebuilt on it.

If both match:

```powershell
foreach ($f in "app/extraction/extract.py", "tests/test_extraction.py", "evals/agent_eval/baseline.py", "evals/agent_eval/run.py", "tests/test_agent_eval_regression.py", "evals/README.md") { Invoke-WebRequest "$raw/sell-n-tell/$f" -OutFile $f -UseBasicParsing }
Invoke-WebRequest "$raw/tools/split_check.py" -OutFile C:/tmp/split_check.py -UseBasicParsing
fp app/extraction/extract.py tests/test_extraction.py evals/agent_eval/baseline.py evals/agent_eval/run.py tests/test_agent_eval_regression.py evals/README.md C:/tmp/split_check.py
uv run pytest tests/ -q
uv run python C:/tmp/split_check.py
git status --short
```

- `fp` must print, in order: `fece7d1bdac3`, `60ba96c7b2c0`, `ec2167961964`,
  `124bd63ffad9`, `18ebb5bb3d3c`, `da60f0df3b1b`, `682eb21fa653`.
- Tests: 425 passed, 1 xfailed, 0 failed (1 new test; 2 extended).
- `split_check` must print `splitter: 0 of 90 golden notes split differently`
  (the golden notes now split exactly as on `development`; HL-001 is back to
  4 units).
- `git status --short` lists ` M` for exactly these six files.

Do not commit yet. Send the output and wait.

## Only if not sent yet: the message to Jeremy (Teams, the chat with his earlier answers)

```text
Hi Jeremy, thanks again for the answers. Following your answer 2 (a quote given = Create Opportunity), two follow-ups on quotes not given yet. This only decides the campaign's outcome; the quote itself is recorded in the commercial outcome field either way.

5. The customer asks for a quote on the campaign's products ("She asked me for a quote on the microwaves" or "He'll send me what he orders so I can quote it"). Create Opportunity, or needs review (99)?

6. The rep offers to send a quote, but the customer didn't ask for one ("Went over the microwaves, I'll email her a quote"). Create Opportunity, or needs review (99)?

Something like "5: 1, 6: 99" works perfectly. Thanks!
```
