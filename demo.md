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
- Step 3: the new wording moved IN-008 (code 2 in 9 of 9 with the old rule,
  4 of 10 with the new one).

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

## Step 4 -- in the second terminal: the same rule in the old "only when" frame

Step 3 showed the new wording moved IN-008: code 2 in 9 of 9 with the old
rule, 4 of 10 with the new one. This tests the same meaning in the old
sentence frame ("A quote is code 1 only when it is for that topic's
products: ..."), on IN-008 and on every quote case of the earlier probe, side
by side with the wording now (180 extract() calls, a few minutes; the agent
run is not touched).

```powershell
cd C:/Developer/sellNtell/sell-n-tell
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3152-extract-followup"
Invoke-WebRequest "$raw/tools/rule_variant_probe.py" -OutFile C:/tmp/rule_variant_probe.py -UseBasicParsing
(Get-FileHash C:/tmp/rule_variant_probe.py).Hash.Substring(0, 12)
uv run python C:/tmp/rule_variant_probe.py
```

- The hash must be `99E170A7E2FC`.
- It prints ids, topic numbers, codes and counts, and the written notes (no
  customer data).

Send the whole output and wait.
