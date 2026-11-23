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

## Step 2 -- the agent twice (running in the first terminal; no commit yet)

The extract() part of this step is done; let the two agent runs and the
lines after them finish as they are.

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

## Step 5 -- in the second terminal: extract() with the "only when" wording

Two files change: `extract()`'s rule sentence takes the "only when" frame
(the exact text Step 4 ran) and its test asserts it. The agent's files are
not touched, so the runs in the first terminal go on (they loaded their code
when they started). Then one extract() golden run (under an hour).

```powershell
cd C:/Developer/sellNtell/sell-n-tell
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3152-extract-followup"
foreach ($f in "app/extraction/extract.py", "tests/test_extraction.py") { Invoke-WebRequest "$raw/sell-n-tell/$f" -OutFile $f -UseBasicParsing }
fp app/extraction/extract.py tests/test_extraction.py
uv run pytest tests/ -q
git status --short
uv run python -m evals.extract_eval.run --model gemini-3.8-flash --thinking low --allow-labelling-model --dispositions
$new = (Get-ChildItem evals/runs -Directory -Filter "extract-*" | Sort-Object Name | Select-Object -Last 1).Name
$new
uv run python -m evals.extract_eval.compare evals/runs/extract-20261116-230453 evals/runs/extract-20261123-225849 evals/runs/$new
uv run python C:/tmp/disposition_paired.py --old evals/runs/extract-20261116-230453 --new evals/runs/$new
uv run python C:/tmp/gap_check.py $new extract-20261116-230453
```

- `fp` must print `345e49600042`, then `05a5856b09c7`.
- Tests: 425 passed, 1 xfailed, 0 failed.
- `git status --short`: the same six ` M` files and untracked items as
  before.
- Every printout is ids, codes, scores and counts, so all of it can be sent.

Send the whole output and wait.
