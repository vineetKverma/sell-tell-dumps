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
- Step 2, extract() part: extract-20261123-225849, disposition 27 of 28 by
  majority (development 27), HL-005 now right, IN-008 the one miss.
- Step 4: the same rule in the old "only when" frame: IN-008 code 2 in 7 of
  10 (5 of 10 with the wording now), every quote case right in both; 122 of
  125 against 120 of 125. extract() takes the "only when" frame.
- Step 5: the two files (fingerprints matched), 425 passed, 1 xfailed;
  extract-20261124-010326, disposition 28 of 28 by majority (development 27),
  IN-008 right 2 of 3.
- Step 2, agent part: both runs done; paired with development 24 of 28 each
  (p = 1.0); the per-run verdicts and the quote rows scrolled away.

## Step 6 -- the two agent runs' verdicts and quote rows, in one screen

One read-only script (no model calls) prints, for the two newest agent runs:
each verdict, its problems and connection errors, and its table against the
baseline; then, from the quote notes, only the rows where the key is 1 or a
run saved code 1.

```powershell
cd C:/Developer/sellNtell/sell-n-tell
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3152-extract-followup"
Invoke-WebRequest "$raw/tools/agent_results.py" -OutFile C:/tmp/agent_results.py -UseBasicParsing
(Get-FileHash C:/tmp/agent_results.py).Hash.Substring(0, 12)
$two = Get-ChildItem evals/runs -Directory -Filter "full-*" | Sort-Object CreationTime | Select-Object -Last 2
$a1 = $two[0].Name; $a2 = $two[1].Name
uv run python C:/tmp/agent_results.py $a1 $a2 -- dev=full-20261119-182215 branch=full-20261119-234138 branch=full-20261120-113919 branch=full-20261120-141514 branch=full-20261122-211005 branch=full-20261122-233919 new=$a1 new=$a2
```

- The hash must be `99C0D6F07587`.
- `$a1` and `$a2` must be the two runs from Step 2 (the first one is
  full-20261123-230355); the printout names them at the top of each block.
- Ids, codes, scores and counts only, so all of it can be sent.

Send a screenshot of the whole output and wait.
