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

Plan: **Step 1** the files and the tests (done); **Step 2** the
measurements (done); **Step 3** why one new run dropped; **Step 4** the
README figures, one commit and push; **Step 5** the replies and the new
description.

## Step 3 -- why one new run got 21 of 28 (read-only, minutes; no commit yet)

Step 2 is done: `extract-20261122-210606` and the baseline export from five
runs (quick disposition left out). Full disposition is now 83.6 (range
75.0-85.7): one of the two new runs got 21 of 28 topics, three fewer than
every earlier branch run. Before the README and the commit, the cause of
those three topics, and what each new run's verdict was against the
committed baseline.

```powershell
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3152-extract-followup"
Invoke-WebRequest "$raw/tools/agent_flips.py" -OutFile C:/tmp/agent_flips.py -UseBasicParsing
(Get-FileHash C:/tmp/agent_flips.py).Hash.Substring(0, 12)
$new2 = Get-ChildItem evals/runs -Directory -Filter "full-2026112*" | Sort-Object CreationTime | Select-Object -Last 2
$new2.Name
foreach ($d in $new2) { $f = Get-Content "$($d.FullName)/final_scores.json" -Raw | ConvertFrom-Json; "$($d.Name): $($f.verdict) $($f.regressed -join ', ')" }
uv run python C:/tmp/agent_flips.py full-20261119-234138 full-20261120-113919 full-20261120-141514 $new2[0].Name $new2[1].Name
```

- The hash must be `E44B12BD82C6`.
- `$new2.Name` must be the two runs from Step 2 (`full-20261122-...` and
  the one after it).
- The verdict line per run: PASS or REGRESSION and which score.
- `agent_flips` prints case ids, codes and topic titles; run1-run3 are the
  three earlier runs, run4-run5 the new ones.

Send the output **only down to the line starting `items:`**. Do not send the
section after it ("topics that differ between runs"): it holds summaries.
Never use `--notes`. Then wait.

## Only if not sent yet: the message to Jeremy (Teams, the chat with his earlier answers)

```text
Hi Jeremy, thanks again for the answers. Following your answer 2 (a quote given = Create Opportunity), two follow-ups on quotes not given yet. This only decides the campaign's outcome; the quote itself is recorded in the commercial outcome field either way.

5. The customer asks for a quote on the campaign's products ("She asked me for a quote on the microwaves" or "He'll send me what he orders so I can quote it"). Create Opportunity, or needs review (99)?

6. The rep offers to send a quote, but the customer didn't ask for one ("Went over the microwaves, I'll email her a quote"). Create Opportunity, or needs review (99)?

Something like "5: 1, 6: 99" works perfectly. Thanks!
```
