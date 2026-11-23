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

## Step 1 -- the six files, the tests, the quote probe (no commit yet)

On the dev machine, PowerShell:

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git branch --show-current
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3152-extract-followup"
foreach ($f in "app/extraction/extract.py", "app/voice_notes_agent/resources/behavioral_rules.yaml", "app/voice_notes_agent/resources/dispositions.yaml", "evals/README.md", "tests/test_extraction.py", "tests/test_prompt_rules.py") { Invoke-WebRequest "$raw/sell-n-tell/$f" -OutFile $f -UseBasicParsing }
Invoke-WebRequest "$raw/tools/quote_probe.py" -OutFile C:/tmp/quote_probe.py -UseBasicParsing
fp app/extraction/extract.py app/voice_notes_agent/resources/behavioral_rules.yaml app/voice_notes_agent/resources/dispositions.yaml evals/README.md tests/test_extraction.py tests/test_prompt_rules.py C:/tmp/quote_probe.py
uv run pytest tests/ -q
git status --short
uv run python C:/tmp/quote_probe.py
```

- The branch must be `feature/AIML-3152-extract-followup`.
- `fp` must print, in order: `453c7511b93b`, `5d1931cc4086`, `c3bd6612ef37`,
  `772b978556bc`, `5286227a1c0f`, `af5f00a77ff8`, `46a095480201`.
- Tests: 425 passed, 1 xfailed, 0 failed (two tests renamed, none added).
- `git status --short`: ` M` for exactly the six files, plus the untracked
  items that were there before.
- The probe makes 80 extract() calls (a few minutes). It prints case ids,
  topic numbers, codes and counts, and the written notes (no customer data),
  so all of it can be sent.

Send the whole output and wait. The long runs start only if the probe is
right.
