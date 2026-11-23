# AIML-3152 -- the quote rule follows Jeremy's answers 5 and 6

Jeremy answered: a quote the customer asks for, and a quote the rep will
send, are both Create Opportunity. The branch's rule said the opposite ("a
quote to be sent later is not code 1"), in the live agent's prompt too. This
is the last change on the branch: the rule in both prompts, then the runs
that show it, then the reply to Suresh.

## Done

- Jeremy answered 5-8; Suresh's quote cases read from the existing runs (the
  false code 1s came from the branch's own cue, all on quotes for other
  products; development had none).
- Step 1: the six files (fingerprints matched), 425 passed, 1 xfailed; the
  quote probe (probe-20261123-225611) right in 80 of 80.

## Step 2 -- extract() once, the agent twice (about 3.5 hours; no commit yet)

The probe was right in 80 of 80 calls: answers 5 and 6 are code 1, and every
quote for other products, and asking for an order, is not. Now the runs that
show it on the golden set. The agent runs are checked against the committed
five-run baseline by `agent_eval.run` itself.

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git status --short
uv run python -m evals.extract_eval.run --model gemini-3.8-flash --thinking low --allow-labelling-model --dispositions
$new = (Get-ChildItem evals/runs -Directory -Filter "extract-*" | Sort-Object Name | Select-Object -Last 1).Name
$new
uv run python -m evals.extract_eval.compare evals/runs/extract-20261116-230453 evals/runs/extract-20261122-210606 evals/runs/$new
uv run python C:/tmp/disposition_paired.py --old evals/runs/extract-20261116-230453 --new evals/runs/$new
uv run python C:/tmp/gap_check.py $new extract-20261116-230453
uv run python -m evals.agent_eval.run full
$a1 = (Get-ChildItem evals/runs -Directory -Filter "full-*" | Sort-Object CreationTime | Select-Object -Last 1).Name
uv run python -m evals.agent_eval.run full
$a2 = (Get-ChildItem evals/runs -Directory -Filter "full-*" | Sort-Object CreationTime | Select-Object -Last 1).Name
$a1; $a2
uv run python C:/tmp/quote_cases.py dev=full-20261119-182215 norule=full-20261117-001317 norule=full-20261117-025305 norule=full-20261117-110639 branch=full-20261119-234138 branch=full-20261120-113919 branch=full-20261120-141514 branch=full-20261122-211005 branch=full-20261122-233919 new=$a1 new=$a2
uv run python C:/tmp/disposition_paired.py --old evals/runs/full-20261119-182215 --new evals/runs/$a1 evals/runs/$a2
git status --short
```

- Both `git status` lines show the same six ` M` files and the two untracked
  items; the runs change no tracked file.
- Every printout is ids, codes, scores and counts (no note text), so all of
  it can be sent. If a run stops part-way, send what there is.

Send everything, including each agent run's verdict (PASS / REGRESSION /
INVALID), and wait.

## Step 3 -- in a second terminal, while the agent runs: IN-008

The extract() run is in (seen). One new miss: IN-008 (an order placed, key
2) is 99 in 3 of 3; development and the previous branch run had it right. Its
note has no quote. This probe shows whether the new wording moved it: 10
repeats with the rule before Jeremy's answers 5 and 6, 10 with the rule now
(20 extract() calls, a minute or two). It does not touch the agent run.

Open a second PowerShell terminal:

```powershell
cd C:/Developer/sellNtell/sell-n-tell
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3152-extract-followup"
Invoke-WebRequest "$raw/tools/in008_probe.py" -OutFile C:/tmp/in008_probe.py -UseBasicParsing
(Get-FileHash C:/tmp/in008_probe.py).Hash.Substring(0, 12)
uv run python C:/tmp/in008_probe.py
```

- The hash must be `371C12CDB3B2`.
- It prints codes and counts only.

Send the output and wait (the agent runs keep going in the first terminal).
