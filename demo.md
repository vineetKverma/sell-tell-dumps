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
measurements (`extract()` once, two full agent runs, the baseline
re-export; about 3.5 hours, unattended); **Step 3** the README figures, one
commit and push; **Step 4** the replies and the new description.

## Step 2 -- the measurements (about 3.5 hours, unattended; no commit yet)

Step 1 is confirmed: the six files match, 425 passed, the golden notes split
as on `development`. Now `extract()` once on the final code (minutes), two
more full agent runs of the branch (about 1.5 hours each), then the baseline
re-exported from all five branch runs with quick-mode disposition left out of
the verdict. The agent does not use `extract()`, so the three earlier runs
still count.

```powershell
git status --short
uv run python -m evals.extract_eval.run --model gemini-3.8-flash --thinking low --allow-labelling-model --dispositions
$new = (Get-ChildItem evals/runs -Directory -Filter "extract-*" | Sort-Object Name | Select-Object -Last 1).Name
$new
uv run python -m evals.extract_eval.compare evals/runs/extract-20261116-230453 evals/runs/extract-20261120-113412 evals/runs/$new
uv run python C:/tmp/disposition_paired.py --old evals/runs/extract-20261116-230453 --new evals/runs/$new
uv run python C:/tmp/overclaim_units.py extract-20261120-113412 $new
uv run python -m evals.agent_eval.run full
$b4 = (Get-ChildItem evals/runs -Directory -Filter "full-*" | Sort-Object CreationTime | Select-Object -Last 1).Name
uv run python -m evals.agent_eval.run full
$b5 = (Get-ChildItem evals/runs -Directory -Filter "full-*" | Sort-Object CreationTime | Select-Object -Last 1).Name
$b4; $b5
uv run python -m evals.agent_eval.baseline export evals/runs/full-20261119-234138 evals/runs/full-20261120-113919 evals/runs/full-20261120-141514 evals/runs/$b4 evals/runs/$b5 --allow-noisy quick:disposition
uv run python -m evals.agent_eval.baseline show
git status --short
```

- The first `git status` shows the six ` M` files from Step 1 and the two
  untracked items.
- The compare's three `extract()` runs are `development`, the branch before
  this round, and the branch now.
- `$b4` and `$b5` must be two different folders from today.
- The export must end with `not in the quick verdict (too noisy or coarse):
  disposition` (plus any other quick score it lists). If it refuses with "too
  noisy to gate" for a score, stop and send the output.
- The last `git status` also shows `evals/baselines/golden_v1.json`
  modified. Do not commit: the README's baseline figures change with it.

Send the output (from the agent runs, the scorecard tables and verdicts are
enough; nothing with `--notes`) and wait.

## Only if not sent yet: the message to Jeremy (Teams, the chat with his earlier answers)

```text
Hi Jeremy, thanks again for the answers. Following your answer 2 (a quote given = Create Opportunity), two follow-ups on quotes not given yet. This only decides the campaign's outcome; the quote itself is recorded in the commercial outcome field either way.

5. The customer asks for a quote on the campaign's products ("She asked me for a quote on the microwaves" or "He'll send me what he orders so I can quote it"). Create Opportunity, or needs review (99)?

6. The rep offers to send a quote, but the customer didn't ask for one ("Went over the microwaves, I'll email her a quote"). Create Opportunity, or needs review (99)?

Something like "5: 1, 6: 99" works perfectly. Thanks!
```
