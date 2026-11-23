# AIML-3152 -- Suresh's fourth comment, then AIML-3346 and AIML-3338

Order: answer Suresh first (the merge waits on it), then AIML-3346 (fields),
then AIML-3338 (the business's answers and the key).

## Done

- Jeremy answered 7 (another brand preferred: code 5) and 8 (yes); recorded on
  AIML-3338.

## Step 1 -- AIML-3152: the quote cases from the existing runs, and the README

Suresh asks which golden cases carry "will email quote" or a quote for other
products, and what each run gave them. A new tool prints that from the runs
already on the machine (no new run). One README sentence is corrected (code 5:
the agent got HL-010 in 2 of 5 runs, not every run).

On the dev machine, PowerShell:

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git branch --show-current
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3152-extract-followup"
Invoke-WebRequest "$raw/tools/quote_cases.py" -OutFile C:/tmp/quote_cases.py -UseBasicParsing
Invoke-WebRequest "$raw/sell-n-tell/evals/README.md" -OutFile evals/README.md -UseBasicParsing
fp C:/tmp/quote_cases.py evals/README.md
uv run python C:/tmp/quote_cases.py dev=full-20261119-182215 norule=full-20261117-001317 norule=full-20261117-025305 norule=full-20261117-110639 branch=full-20261119-234138 branch=full-20261120-113919 branch=full-20261120-141514 branch=full-20261122-211005 branch=full-20261122-233919
git status --short
```

- The branch must be `feature/AIML-3152-extract-followup`.
- `fp` must print `85ea5fca3484` and `73e95a8b20c1`.
- No model calls. It prints case ids, topic numbers, codes and counts only (no
  note text, no summaries, no topic titles), so all of it can be sent.
- `git status --short` lists ` M evals/README.md` only, plus the untracked
  items that were there before. No commit yet.

Send the whole output and wait. The reply and the description changes are
written from it.

## Step 2 -- AIML-3346: sort every field miss of the last golden run

```powershell
cd C:/Developer/sellNtell/sell-n-tell
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3152-extract-followup"
Invoke-WebRequest "$raw/tools/field_check.py" -OutFile C:/tmp/field_check.py -UseBasicParsing
(Get-FileHash C:/tmp/field_check.py).Hash.Substring(0, 12)
uv run python C:/tmp/field_check.py extract-20261122-210606 extract-20261116-230453
```

- The hash must be `1EA7B95C53C3`.
- No model calls; it prints case ids, field ids and a class per miss (missed,
  invented, which slot differs, category differs, how many words are shared)
  and counts. No key value and no model value, so all of it can be sent.

Send the whole output and wait.

## Step 3 -- AIML-3338 in Jira: the title and the description, cleaned up

The title still promises a proof against the agent (no longer needed), and
items 1 and 5 repeat each other now that 7 and 8 are answered. Replace both.
The acceptance criteria stay.

**Title**

```text
extract(): the business's last answers and the answer-key corrections
```

**Description**

```text
The product manager's answers to the last questions decide how extract() codes quotes, brand preference and related products, and several labels in the answer key depend on them or on the event-type rule already given. This story applies the answers, corrects the key inside v1.5, and re-measures, so extract() goes into the live flow with the business's rules.

1. Prompt: answer 3 (another brand or vendor preferred = code 5); answer 7 (a different brand chosen by the customer or its ownership is code 5, not 7; a real brand or property guideline stays 7); answer 8 (other products of the campaign's range talked about instead, e.g. other dispensers when the current ones are unavailable, count as discussing it; this rewords the prompt's "a related but different product does not count"; a different product range stays not discussed); answers 5 (the customer asks for a quote on the campaign's products) and 6 (the rep says they'll send a quote nobody asked for) when they arrive.
2. Answer key, inside v1.5, with one fix script and its test, uploaded to gs://sellntell-eval-np/golden_v1.5/: HL-005 (answer 5); MH-002's first topic 7 -> 5 (answer 7); IN-013's topic -> discussed, code 99 (answer 8; interest in other options has no code of its own); the event type of IS-010, IS-011, IS-014 and MH-013 to Meeting, by the confirmed event-type rule (Meeting if the rep mentions interacting with anyone, named or not): each note records what the customer said or asked. IS-005 and TR-004 stay On-site visit (an order placed, a quote given, no interaction mentioned). U-03 follows every topic change.
3. The four summaries the faithfulness judge flags in every repeat (HL-008, IS-007, MH-014, and TR-007, which development does not get flagged) are read and their cause written down; a prompt fix only where the cause is extract()'s.
4. Re-measure: one extract() golden run (3 repeats) against development; the agent baseline re-exported on the corrected key (five full runs), since a key change makes every agent run against the old baseline INVALID. Done once, here, after AIML-3346's key corrections.
```

## Step 4 -- only if 5 and 6 are still unanswered: a reminder to Jeremy (Teams, the same chat)

```text
Hi Jeremy, the only ones left are 5 and 6 from earlier, both about quotes: 5. the customer asks for a quote on the campaign's products; 6. the rep says they'll send a quote nobody asked for. Is each 1 (Create Opportunity) or 99 (Outcome not covered)? Something like "5: 1, 6: 99" is perfect. Thanks!
```

## Step 5 -- after Suresh's "verified": resolve and merge AIML-3152

1. Read each whole thread, then resolve the ones Suresh has verified.
2. Merge with **Squash**, as the earlier PRs; message:
   `AIML-3152: evidence by sentence number, the business rules in extract(), key v1.5`
3. Move AIML-3152 to Done in Jira.

Send a screenshot after the merge.
