# AIML-3152 -- Jeremy's answers in both prompts, then close

Jeremy answered: a quote the customer asks for, and a quote the rep will
send, are both Create Opportunity. The branch's rule said the opposite ("a
quote to be sent later is not code 1"), in the live agent's prompt too. This
is the last change on the branch: the rule in both prompts, then the runs
that show it, then the reply to Suresh.

## Done

- Step 14a: README committed and pushed (b5d1f1e); 426 passed, 1 xfailed.
- Step 9: the reply to Suresh's fourth comment posted and the description
  replaced.
- Last commit pushed: bccbfe3 (the quote cues named correctly); 426 passed,
  1 xfailed. The code for AIML-3152 is complete.
- Final commits pushed to the PR: 56ef13e (Jeremy's quote answers in both
  prompts) and 3ad03e5 (review fixes); 426 passed, 1 xfailed.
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
- Step 7: committed and pushed on the branch (56ef13e); 425 passed, 1
  xfailed (a first run had the watchdog timing test fail once; it is not one
  of the six files and passed on the re-run).
- Step 7 (local review fixes): six fingerprints matched; HANDOFF.md is not
  in the repo; 426 passed, 1 xfailed; `baseline show` confirms full 85.1 /
  92.0 / 7.8 / 83.6 / 77.3 (5 runs), quick disposition 44.4-77.8 and out of
  the quick verdict.

## Step 14 -- FIRST: Suresh's fifth comment (behavioral_rules.yaml, low)

He resolved the three earlier points and left one: the agent's quote rule is
"enough for code 1", extract()'s is "code 1 only when", so "the same rule" is
not exact; and neither says which code wins when a quote comes with another
outcome, or what a quote with no products named gets. He offered Known
limits and AIML-3338 instead of a change; that is what this does (the golden
set has no quote-plus-other-outcome topic, so no run could measure it).
README only; no code, no new runs.

### 14a -- the commit

```powershell
cd C:/Developer/sellNtell/sell-n-tell
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3152-extract-followup"
Invoke-WebRequest "$raw/sell-n-tell/evals/README.md" -OutFile evals/README.md -UseBasicParsing
fp evals/README.md
uv run pytest tests/ -q
git status --short
```

- `fp` must print `830f9c76a34c`.
- Tests: 426 passed, 1 xfailed (if the watchdog timing test fails once, run
  again).
- `git status --short`: ` M evals/README.md` only, plus the two untracked
  items.

Only if all three match:

```powershell
git add evals/README.md
git commit -m "AIML-3152: the two forms of the quote rule and their gaps stated"
git push
git log --oneline -2
```

### 14b -- the reply (under his comment on behavioral_rules.yaml)

```text
Left for AIML-3338 as you offered; both are under Known limits and go to Jeremy first. Of the 18 golden notes that mention a quote, every discussed topic is keyed 1 or 99, so no run can measure precedence; the no-products case is IS-009 (agent code 1 in 1 of 2 shipped-rule runs, extract() right in 3 of 3).
"The same as extract()'s" is corrected in the description and README: extract() states it as a condition (only when), the agent as enough for code 1.
```

Do not resolve it: wait for his "verified".

### 14c -- the PR description (replace all of it)

On the pull request, click Edit, select everything in the description box,
paste the text inside the box below over it, then save. The title stays.

````markdown
## What changes

**extract() (`app/extraction/`)**
- The note is shown as numbered sentences, run together as one text. The model returns sentence numbers for each topic's evidence and outcome, and code copies those sentences into the record. The model never types evidence, so it cannot misquote it. A number that is not a sentence of the note is ignored and kept as `ignored_lines`. `quote_in` and `evidence_ok` are removed.
- No sentence split after Mr, Mrs, Ms, Dr, e.g., i.e., vs., approx. or sq.; after "ft." unless a lowercase word follows ("sq. ft. and needs heaters" is one sentence, "Pool is 40 ft. Wants heaters." two); after "no." only when no number follows ("PO no. 4567"; a bare "No." still ends a sentence). None of the 90 golden notes splits differently because of these exceptions.
- A topic's evidence, and a code's sentences, need two different non-filler words within neighbouring sentences. "Pools. Interested." passes; "Frank. ... Pools." (one word from each of two sentences far apart) does not.
- Sentence numbers never reach the record. In a summary or `executive_summary` (the model's own text) every bracketed number is removed, glued or not, in range or not ("shared[1]", "asked [7]"). In a field (the rep's values) only a bracket whose numbers are all sentences of that note and that is not glued to a word is removed, so "PO [1234567]" and "Model X[2]" stay; a value that was only a number becomes null (limit below).
- The prompt states the business's answers:
  - a visit where the rep met a contact in person is a Meeting, even if the decision maker was phoned;
  - a topic is discussed only if the rep talked with someone at the customer about it, the customer's reaction included; material, a flyer or a voicemail left with no one spoken to is not discussed;
  - a quote is code 1 (Create Opportunity) only when it is for that topic's products: one the rep has given, one the customer asked for, or one the rep will send. A quote for other products, or the rep asking the customer to order, is not code 1 (Jeremy's answers 2, 5 and 6).
- U-04 and U-07 values start with the business category ("order placed: ...", "mispick: ...").

**This PR changes the live agent in production.** It reads the same outcome list and its own prompt:
- `dispositions.yaml`: code 1 is also cued by "gave a quote" (`development` has no quote cue). "Send a quote", "interested" and the bare "quoted" stay out: "quoted" also fits a vendor's quote or a quote for other products (2 of the 3 golden notes with it).
- `behavioral_rules.yaml`: Jeremy's quote answers, stated as enough for code 1 (a quote for the topic's products is code 1); `extract()` states them as a condition (code 1 only when the quote is for the topic's products). Its worked example now gives 99 to interest alone, with no quote and no order (`development`'s example gave 99 to "interested and asked for a quote", which answer 5 makes code 1).
- Measured below: no detectable difference in the agent's disposition between `development` (one run) and this branch. On the quote notes the rule gets both quotes the key codes 1 right, and gives code 1 to 2-3 quotes for other products a run (the quote table).

**Answer key v1.5** (`gs://sellntell-eval-np/golden_v1.5/`): two topics where material was left with no one spoken to are now not discussed. 28 topics scored, was 30.

**Agent baseline** (`evals/baselines/golden_v1.json`, `baseline.py`): five full runs of this branch on key v1.5. A score named with `--allow-noisy` is now left out of the verdict even when the runs agree, and an unknown name is refused; quick-mode disposition (9 topics, one topic = 11 points; 44.4-77.8 over the five runs) is left out.

**README**: the rules, the evidence layout and its limits, the baseline and its limits, the quote results per agent run, `golden_v1.5`.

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

By topic the two differ on 1, not significant (p = 1.0): the branch gets MH-006 (a quote given, code 1). 3 of 28 topics change between repeats, on both. Topic status: IN-013 is over-claimed in 3 of 3 (Jeremy's answer 8 makes it discussed; AIML-3338 corrects the key); IS-002 and IS-010 are marked not discussed in 1 of 3 (both mention the campaign only in passing; the key's "discussed" stands).

**The agent** on key v1.5: `development` one full run; this branch five runs with a narrower quote rule (a quote already given only; these are the committed baseline) and two runs with the rule it ships.

| | `development` | Baseline runs | Shipped rule |
|---|---|---|---|
| Disposition, topics right of 28 | 24 | 24, 24, 24, 21, 24 | 24, 25 |
| Verdict against the baseline | | | PASS, PASS |

One `development` run cannot show a rate, so the claim is no detectable difference, not "the same". Paired with it by majority, the two shipped-rule runs differ on 3 topics each way (p = 1.0): this branch gets HL-005, HL-008 and MH-006; `development` gets HL-002 (the harness's coverage reply, see the limits), IS-001 (code 1 for a quote on other products, below) and MH-002 (Jeremy's answer 7 makes its key 5; AIML-3338). The 21 of 28 baseline run lost one case's three topics to the coverage reply.

**The quote notes, every agent run.** Every topic of the 18 golden notes that mention a quote where the key is 1 or any run gave code 1. "Cues, no rule": the branch's first three runs, with "gave a quote" and "quoted" as code-1 cues and no quote rule. "Narrower rule": the five baseline runs. "Shipped rule": Jeremy's answers. ND = not discussed.

| Case | The quote | Key | `development` (1 run) | Cues, no rule (3 runs) | Narrower rule (5 runs) | Shipped rule (2 runs) | `extract()` (3 repeats) |
|---|---|---|---|---|---|---|---|
| MH-006 | given, on the topic's products | 1 | 99 | 1 in 3 | 1 in 5 | 1 in 2 | right in 3 |
| HL-005 | asked for, on the topic's products | 1 | 99 | 1 in 3 | 99 in 5 | 1 in 2 | right in 3 |
| HS-002, topics 1-3 | to be sent, on other products ("will email quote") | 99 | 99 | 1 on all three topics in 2 of 3 | 99 in 4; not discussed in 1 (coverage reply) | no code 1 | right in 3 |
| MH-003 | another vendor's, on other products | ND | 99 | 1 in 3 | 99 in 5 | 1 in 1 of 2 | right in 3 |
| IS-001 | on other products | 99 | 99 | 1 in 1 of 3 | 1 in 1 of 5 | 1 in 2 | right in 3 |
| TR-008, topic 3 | given, on other products | ND | ND | 1 in 1 of 3 | no code 1 | no code 1 | right in 3 |
| HL-001 | on a product outside the topic | ND | ND | no code 1 | 1 in 2 of 5 | no code 1 | right in 3 |
| IS-009 | no campaign named | ND | ND | no code 1 | no code 1 | 1 in 1 of 2 | right in 3 |
| IS-013, topic 1 | on products outside both topics | ND | ND | no code 1 | no code 1 | 1 in 1 of 2 | right in 3 |

Code 1 where the key is not 1, per run: `development` 0; cues, no rule 1, 5, 5; narrower rule 0, 1, 1, 0, 1; shipped rule 2, 3. Code 1 where the key is 1 (of 2): `development` 0; cues, no rule 2, 2, 2; narrower rule 1 in each; shipped rule 2, 2.

So the "will email quote" code 1s (HS-002) never came from `development`: they came from this branch's own cues, and every rule since keeps HS-002 off code 1. The shipped rule's remaining false code 1s are quotes for other products (IS-001, IS-009, IS-013, MH-003); `extract()`, with the same answers stated as a condition, gets every one of these topics right. A focused `extract()` probe (5 repeats per case, golden and written notes) also gave a quote asked for or to be sent on the topic's products code 1, and a quote for other products not code 1, in every repeat.

The agent baseline (five full runs of this branch, the narrower quote rule):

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
  - **Trade-off:** over-claimed 0 → 1.0%: IN-013's topic in 3 of 3 repeats, which Jeremy's answer 8 makes right once AIML-3338 corrects the key.
- **The quote rule on the live agent**: the shipped rule gets HL-005 and MH-006 right, and gives code 1 to 2-3 quotes for other products a run (0-1 with the narrower rule, 0 on `development`'s one run). The committed baseline was taken with the narrower rule; both shipped-rule runs were PASS against it.
- **Quote cases neither prompt covers** (to Jeremy, then AIML-3338):
  - **A quote and another outcome in one call** (a quote and an order, a price objection, a contract elsewhere): neither prompt says which code wins. Of the 18 golden notes that mention a quote, every discussed topic is keyed 1 or 99, so no run can measure it.
  - **A quote with no products named**: IS-009 (no campaign named, key not discussed) got code 1 from the agent in 1 of 2 shipped-rule runs (0 of 5 with the narrower rule); `extract()` right in 3 of 3.
- **IN-008** (an order placed, no quote in the note; key code 2): `extract()` gives code 2 in 2 of 3 repeats (code 10 once). In a focused probe it was code 2 in 9 of 9 with `extract()`'s earlier quote rule (a quote already given only) and 7 of 10 with the shipped one, so the quote rule's wording moves it although the note has no quote.
- **AIML-3338:** Jeremy's answers 3, 7 and 8 in the prompts; the key corrections inside v1.5 (MH-002 to code 5, IN-013 to discussed, the event type of IS-010, IS-011, IS-014 and MH-013 to Meeting); the causes of the summaries the judge flags in every repeat (IS-005, IS-007, MH-014, TR-007); the two quote cases above, once Jeremy answers; the re-runs and the agent baseline on the corrected key.
- **The agent and `extract()` follow different rules, by design**:
  - **Topic and event-type rules:** the agent's prompt has the quote rule only, not the topic rule (material left) or the event-type rule, so key v1.5 counts those cases against it.
  - **Code 5:** "another brand preferred" (Jeremy's answer 3) is stated in neither prompt (code 5's cues are about vendors). `extract()` gets HL-010 right in every repeat, the agent in 2 of 5 runs; AIML-3338 states it in `extract()`'s prompt.
- **The harness's coverage reply**: when the agent's first save leaves a planned topic out, the scripted rep always answers "I didn't get to that", so the topic is saved not discussed even when the note discussed it (HL-002 in 4 of the 5 baseline runs; HS-002's three topics in one). Changing the harness is its own ticket.
- **HL-006** (a two-word note): the agent asks the rep a question and stages nothing, and the harness's scripted rep answers only after something is staged. NOT STAGED in all 9 runs checked, so it moves no comparison; also a harness ticket.
- **Sentence splitting**: evidence is no finer than a sentence. A note with no sentence end is one unit (30 of the 90 golden notes; 24 of them discuss no planned topic), so citing it counts for any topic. Splitting those on ";" or " - " would change 1 of the 30. "etc.", "a.m.", "p.m.", "Inc." and "St." still end a sentence; a mid-sentence "ft." before a capital splits.
- **Bracketed numbers**: in a summary every bracketed number is removed, so "Model X[2]" copied into a summary loses its "[2]". In a field, a bracket whose numbers all fall within the note's sentence count is removed as sentence numbers: "Suite [2]" in a note of two or more sentences, "Qty [10-12] units" (left as "Qty units") in one of 12 or more (3 of the 90 golden notes); a test pins it. Spoken input has no brackets, so neither is expected live.
- **Cost**: about 7% more ($3.60 → $3.86 per 1,000 notes; 2,836 → 3,178 input tokens per note, from the numbered sentences and the rules). Per-call time varies by day, so no speed difference is claimed.
- **Connection drops**: cases that lose their connection are retried once and then left out; a run over 10% is INVALID, and none of these runs was.
- **Text, not speech**: the golden notes are typed text; spoken input is not measured.
- **For the live-flow story**: an unconfirmed topic keeps its summary for the rep's question; nothing yet stops it being saved as confirmed.

## How to check

    uv run pytest tests/ -q                                         # 426 passed, 1 xfailed with the golden data
    uv run python -m evals.extract_eval.run --model gemini-3.8-flash --thinking low --allow-labelling-model --dispositions
    uv run python -m evals.agent_eval.run full
    uv run python -m evals.agent_eval.baseline show

Data: `gs://sellntell-eval-np/golden_v1.5/` into `evals/v1/`.
````

Send screenshots of 14a's output, the posted reply and the saved
description, and wait.

## Step 10 -- only after Suresh writes "verified" (or approves)

Nothing to do until then. If he asks for anything else, send a screenshot of
his comment first.

When he has verified:

1. Resolve each of his comment threads on the pull request.
2. Click Merge, choose "Squash", and use this commit message:

```text
AIML-3152: evidence by sentence number, the business rules in extract() and the agent's quote rule, answer key v1.5
```

3. In Jira, move AIML-3152 to Done.

Send a screenshot of the merged pull request.

## AIML-3346 (while Suresh reviews; nothing here touches the branch)

Done:

- Step 11: the field-miss count on extract-20261124-010326 against
  development: U-01 145 right of 192, U-04 57 of 73, U-06 5 of 18, U-07 27
  of 42, U-09 48 of 101.
- Step 12: the cause of each miss by fixed rules (field_causes.py); the
  missed and invented rows read against the note.
- Step 13: the 88 rows no rule decided (43 case and field pairs), read
  against the notes. Every one of the 144 misses now has a cause. If
  C:/tmp/field_values.txt is still on dev, delete it:
  `Remove-Item C:/tmp/field_values.txt`

The fixes start on a branch from development after AIML-3152 merges. Before
that, two more things to gather: Step 15 and Step 16.

## Step 15 -- which "right" values are right only loosely

The scorer counts a value right when one text is inside the other, so a
model value with the name only can pass against a key with name and role.
Before the scorer changes, this counts those values. Read-only, no model
calls, no commit.

```powershell
cd C:/Developer/sellNtell/sell-n-tell
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3152-extract-followup"
Invoke-WebRequest "$raw/tools/field_lenient.py" -OutFile C:/tmp/field_lenient.py -UseBasicParsing
(Get-FileHash C:/tmp/field_lenient.py).Hash.Substring(0, 12)
uv run python C:/tmp/field_lenient.py extract-20261124-010326 --values > C:/tmp/field_lenient.txt
Get-Content C:/tmp/field_lenient.txt
```

- The hash must print `D7C978FF284D` (`C:/tmp/field_causes.py` from Step 12
  must still be there).
- The first block has ids and counts; the part after "values of the flagged
  rows" prints values: screenshots only, do not paste it anywhere else.
- Send screenshots of all of it, then delete the output:
  `Remove-Item C:/tmp/field_lenient.txt`

## Step 16 -- four questions to Jeremy (Teams)

His earlier answers covered topics, outcome codes and the event type. Two
of these are about the fields (AIML-3346), two about quote cases his quote
answers leave open (Suresh's fifth comment). Send this as it is:

```text
Hi Jeremy, four questions: two on the CRM fields we fill from a rep's note, two on quotes that your earlier answers leave open.

1. Contact (name, role, whether they order or approve): sometimes the rep went to see someone but did not speak with them, e.g. "Stopped by for Dana, she was off today." Should Dana be recorded as the contact, or is the contact only someone the rep actually spoke with?

2. Next step (action, owner, date): a note can have more than one, e.g. "I'll send the price list; she'll check with her manager by Friday." Should we record all of them, or one? If one, which: the rep's own, or the first mentioned?

3. A quote together with another outcome on the same campaign, e.g. "Gave her a quote for the microwaves, she said it's too pricey", or "...and she ordered 4", or "asked for a quote, but they're contracted elsewhere". Which outcome do we record: Create Opportunity (the quote), or the other one (Pricing concerns, Order Placed, Contracted to a competitor)?

4. A quote where no product is named, e.g. "She needs the quote updated to the new address." If nothing ties it to a planned campaign, should it count toward that campaign as Create Opportunity, or not at all?
```

Send a screenshot of the sent message, and later of his answer.
