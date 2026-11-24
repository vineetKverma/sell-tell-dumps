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
- Step 2 and Step 6: both agent runs PASS (full-20261123-230355,
  full-20261124-014538); HL-005 and MH-006 right in both; code 1 on 2 and 3
  quotes for other products.

## Step 7 -- the commit on the dev machine

The README now says what the two agent runs showed on quotes for other
products. Fetch it, check all six files, run the tests, commit, push.

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git branch --show-current
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3152-extract-followup"
Invoke-WebRequest "$raw/sell-n-tell/evals/README.md" -OutFile evals/README.md -UseBasicParsing
fp app/extraction/extract.py app/voice_notes_agent/resources/behavioral_rules.yaml app/voice_notes_agent/resources/dispositions.yaml evals/README.md tests/test_extraction.py tests/test_prompt_rules.py
uv run pytest tests/ -q
git status --short
```

- The branch must be `feature/AIML-3152-extract-followup`.
- `fp` must print, in order: `345e49600042`, `5d1931cc4086`, `c3bd6612ef37`,
  `dfeb754e672e`, `05a5856b09c7`, `af5f00a77ff8`.
- Tests: 425 passed, 1 xfailed, 0 failed.
- `git status --short`: ` M` for exactly those six files, plus the two
  untracked items that were there before.

Only if all four match:

```powershell
git add app/extraction/extract.py app/voice_notes_agent/resources/behavioral_rules.yaml app/voice_notes_agent/resources/dispositions.yaml evals/README.md tests/test_extraction.py tests/test_prompt_rules.py
git commit -m "AIML-3152: quote rule per the business's answers: a quote for the topic's products is code 1"
git push
git log --oneline -2
```

Send the output and wait.

## Step 8 -- after the push: the reply and the description

### The reply

Under Suresh's comment on one development run against five, the missing
false-positive side, and the description's quote rule:

```text
All three in the description: "no detectable difference", a per-case table of every run on the quote notes (false and true code 1s), and the rule as it ships. The product manager's answers 5 and 6 changed the rule (a quote asked for or to be sent is code 1), so both prompts and the runs are new; on the agent that costs 2-3 false code 1s a run, extract() has none.
```

Do not resolve it: wait for Suresh's "verified".

### The PR description

On the pull request, click Edit and select everything in the description box.
Paste the text inside the box below over it, then save. The title stays.

````markdown
## What changes

**extract() (`app/extraction/`)**
- The note is shown as numbered sentences, run together as one text. The model returns sentence numbers for each topic's evidence and outcome, and code copies those sentences into the record. The model never types evidence, so it cannot misquote it. A number that is not a sentence of the note is ignored and kept as `ignored_lines`. `quote_in` and `evidence_ok` are removed.
- No sentence split after Mr, Mrs, Ms, Dr, e.g., i.e., vs., approx. or sq.; after "ft." unless a lowercase word follows ("sq. ft. and needs heaters" is one sentence, "Pool is 40 ft. Wants heaters." two); after "no." only when no number follows ("PO no. 4567"; a bare "No." still ends a sentence). None of the 90 golden notes splits differently because of these exceptions.
- A topic's evidence, and a code's sentences, need two different non-filler words within neighbouring sentences. "Pools. Interested." passes; "Frank. ... Pools." (one word from each of two sentences far apart) does not.
- Sentence numbers never reach the record. In a summary or `executive_summary` (the model's own text) every bracketed number is removed, glued or not, in range or not ("shared[1]", "asked [7]"). In a field (the rep's values) only a bracket whose numbers are all sentences of that note and that is not glued to a word is removed, so "PO [1234567]", "Qty [10-12] units" and "Model X[2]" stay; a value that was only a number becomes null.
- The prompt states the business's answers:
  - a visit where the rep met a contact in person is a Meeting, even if the decision maker was phoned;
  - a topic is discussed only if the rep talked with someone at the customer about it, the customer's reaction included; material, a flyer or a voicemail left with no one spoken to is not discussed;
  - a quote is code 1 (Create Opportunity) only when it is for that topic's products: one the rep has given, one the customer asked for, or one the rep will send. A quote for other products, or the rep asking the customer to order, is not code 1.
- U-04 and U-07 values start with the business category ("order placed: ...", "mispick: ...").

**This PR changes the live agent in production.** It reads the same outcome list and its own prompt:
- `dispositions.yaml`: code 1 is also cued by "gave a quote". "Send a quote", "interested" and the bare "quoted" stay out: "quoted" also fits a vendor's quote or a quote for other products (2 of the 3 golden notes with it).
- `behavioral_rules.yaml`: the same quote rule as `extract()` (a quote for that topic's products, given, asked for or to be sent, is code 1; a quote for other products, or asking for an order, is not). Its worked example now gives 99 to interest alone, with no quote and no order.
- Measured below: no detectable difference in the agent's disposition between `development` (one run) and this branch; the two topics the key codes 1 are right in both runs on the final rule, and the agent still gives code 1 to some quotes for other products (see the quote table).

**Answer key v1.5** (`gs://sellntell-eval-np/golden_v1.5/`): two topics where material was left with no one spoken to are now not discussed. 28 topics scored, was 30.

**Agent baseline** (`evals/baselines/golden_v1.json`, `baseline.py`): five full runs of this branch on key v1.5. A score named with `--allow-noisy` is now left out of the verdict even when the runs agree, and an unknown name is refused; quick-mode disposition (9 topics, one topic = 11 points) is left out.

**README**: the rules, the evidence layout and its limits, the baseline and its limits, `golden_v1.5`.

`development` (AIML-3012, the confirmation classifier) is merged in. It changes none of this PR's files.

## Results on key v1.5, on the final code

`extract()`, three repeats each. "Before" is `development` (`extract-20261116-230453`), "after" is this branch (`extract-20261124-010326`).

| Score | Before | After |
|---|---|---|
| Disposition | 80/84 = 95.2% | 81/84 = 96.4% |
| Topics right by majority | 27 of 28 | 28 of 28 |
| Topic status | 99.5% | 98.7% |
| Over-claimed | 0% | 1.0% |
| Event type | 91.1% | 95.3% |
| Faithfulness | 90.7% | 89.3% |
| Invented fields | 1.6% | 1.4% |

By topic the two differ on 1, not significant (p = 1.0): the branch gets MH-006 (a quote given, code 1). 3 of 28 topics change between repeats, on both. Topic status: IN-013 over-claimed in 3 of 3 (the product manager's answer 8 makes it discussed; AIML-3338), IS-002 and IS-010 missed in 1 of 3 (a borderline mention; a no-contact note AIML-3338 corrects).

The agent on key v1.5: `development` one full run; this branch five runs on the earlier quote rule (the baseline) and two on the final one.

| | `development` | Baseline runs | Final rule |
|---|---|---|---|
| Disposition, topics right of 28 | 24 | 24, 24, 24, 21, 24 | 24, 25 |
| Verdict against the baseline | | | PASS, PASS |

Paired with `development`'s run by majority, the two final-rule runs differ on 3 topics each way (p = 1.0): this branch gets HL-005, HL-008 and MH-006; `development` gets HL-002 (the harness's coverage reply, see the limits), IS-001 (code 1 for a quote on other products, below) and MH-002 (AIML-3338 changes its key from 7 to 5, the product manager's answer 7). The 21 of 28 run lost one case's three topics to the coverage reply.

**The quote notes, every agent run** (the golden notes that mention a quote; rows where the key is 1 or some run gave code 1; ND = not discussed):

| Case | What the note has | Key | `development` | Earlier rule, 5 runs | Final rule, 2 runs | `extract()`, final |
|---|---|---|---|---|---|---|
| MH-006 | a quote given | 1 | 99 | 1, 1, 1, 1, 1 | 1, 1 | 3 of 3 right |
| HL-005 | the customer will send items to quote | 1 | 99 | 99 in all 5 | 1, 1 | 3 of 3 right |
| HL-001 | a quote on a product outside the topic | ND | ND | ND, 1, 1, ND, ND | ND, ND | 3 of 3 right |
| IS-001 | a quote for other products (doors) | 99 | 99 | 99, 99, 99, 99, 1 | 1, 1 | 3 of 3 right |
| IS-009 | an updated quote, no campaign named | ND | ND | ND in all 5 | ND, 1 | 3 of 3 right |
| IS-013 | a quote asked on products outside both topics | ND | ND | ND in all 5 | 1, ND | 3 of 3 right |
| MH-003 | a vendor rep will quote other products | ND | 99 | 99 in all 5 | ND, 1 | 3 of 3 right |

Code 1 where the key is not 1, per run: `development` 0; earlier rule 0, 1, 1, 0, 1; final rule 2, 3. Code 1 where the key is 1 (of 2): `development` 0; earlier rule 1 in every run; final rule 2, 2. With only the outcome list's cue and no rule, the agent gave 11 false code 1s in 3 runs, "will email quote" for lampshades among them. `extract()` with the final rule (a focused probe, 5 repeats per case): every quote case right, "I will email her a quote" and "she asked me for a quote" on the topic's products code 1, the same on other products not code 1.

The agent baseline (five full runs of this branch, earlier quote rule):

| Score | Mean | Range |
|---|---|---|
| Disposition | 83.6% | 75.0-85.7 (21 to 24 of 28) |
| Topic status | 92.0% | 90.8-93.1 |
| Event type | 85.1% | 82.6-87.2 |
| Over-claimed | 7.8% | 6.9-8.8 |
| Faithfulness | 77.3% | 71.9-79.8 |

Full disposition's limit is 14.4 points: a run at 19 of 28 or below is a REGRESSION. Against the earlier three-run baseline (no spread, 5-point limit) the 21 of 28 run read as a REGRESSION; it is within this one.

## Known limits

- **What this branch gains, and what it does not**:
  - **Disposition:** no detectable difference from `development` (81 vs 80 of 84, p = 1.0); the gain is against the agent (83.6%).
  - **What it brings:** evidence that cannot be misquoted, the business rules in the prompt, event type +4 points.
  - **Trade-off:** over-claimed 0 → 1.0%: IN-013's topic in 3 of 3 repeats, which the product manager's answer 8 makes right once AIML-3338 corrects the key.
- **The quote rule on the live agent**: the business counts a quote asked for or to be sent as code 1 (answers 5 and 6). On the agent that brings HL-005 right, and brings back code 1 on 2 to 3 quotes for other products a run (table above). No agent fix here: the agent is to be replaced by `extract()`, which keeps those off code 1, and a prompt change would need a new five-run baseline.
- **IN-008** (an order placed, no quote; key code 2): `extract()` gives code 2 in 2 of 3 repeats (code 10 once). A focused probe put it at code 2 in 9 of 9 under the earlier rule ("only when the rep has already given a quote") and 7 of 10 under the final one: counting quotes still to be sent makes the model less sure of an order already placed next to work still to come. Keeping answer 6 means keeping this.
- **IS-010** ("Revisit <campaign>" with no conversation about it stated; key: discussed, code 3): on the edge (2 of 3 repeats); by the business's rule on material left, the key's "discussed" is the one to correct (AIML-3338).
- **AIML-3338:** the product manager's answers 3, 7 and 8 in the prompts, the label corrections in key v1.5, the causes of the summaries the judge flags in every repeat (IS-005, IS-007, MH-014, TR-007), the re-runs, and a paired `extract()`-against-agent comparison report.
- **The agent and `extract()` follow different rules, by design**:
  - **Topic and event-type rules:** the agent's prompt has the quote rule only, not the topic rule (material left) or the event-type rule, so key v1.5 counts those cases against it.
  - **Code 5:** "another brand preferred" (the business's answer 3) is stated in neither prompt (code 5's cues are about vendors). `extract()` gets HL-010 right in every repeat, the agent in 2 of 5 runs; AIML-3338 states it in `extract()`'s prompt.
  - **MH-002** ("ownership wants a different brand"): the key says 7; the product manager's answer 7 makes it 5 (AIML-3338).
- **The harness's coverage reply**: when the agent's first save leaves a planned topic out, the scripted rep always answers "I didn't get to that", so the topic is saved not discussed even when the note discussed it (HL-002 in 4 of the 5 baseline runs; HS-002's three topics in one). Changing the harness is its own ticket.
- **HL-006** (a two-word note): the agent asks the rep a question and stages nothing, and the harness's scripted rep answers only after something is staged. NOT STAGED in all 9 runs checked before the last two, so it moves no comparison; also a harness ticket.
- **Sentence splitting**: evidence is no finer than a sentence. A note with no sentence end is one unit (30 of the 90 golden notes; 24 of them discuss no planned topic), so citing it counts for any topic. Splitting those on ";" or " - " would change 1 of the 30. "etc.", "a.m.", "p.m.", "Inc." and "St." still end a sentence; a mid-sentence "ft." before a capital splits.
- **Bracketed numbers**: in a summary every bracketed number is removed, so "Model X[2]" copied into a summary loses its "[2]". In a field, "Suite [2]" in a note of two or more sentences is removed with the sentence numbers. Spoken input has no brackets, so neither is expected live.
- **Cost**: about 7% more ($3.60 → $3.86 per 1,000 notes; 2,836 → 3,178 input tokens per note, from the numbered sentences and the rules). Per-call time varies by day, so no speed difference is claimed.
- **Connection drops**: cases that lose their connection are retried once and then left out; a run over 10% is INVALID, and none of these runs was.
- **Text, not speech**: the golden notes are typed text; spoken input is not measured.
- **For the live-flow story**: an unconfirmed topic keeps its summary for the rep's question; nothing yet stops it being saved as confirmed.

## How to check

    uv run pytest tests/ -q                                         # 425 passed, 1 xfailed with the golden data
    uv run python -m evals.extract_eval.run --model gemini-3.8-flash --thinking low --allow-labelling-model --dispositions
    uv run python -m evals.agent_eval.run full

Data: `gs://sellntell-eval-np/golden_v1.5/` into `evals/v1/`.
````

Send a screenshot once the reply and the description are posted, then wait.
