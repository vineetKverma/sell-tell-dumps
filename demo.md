# AIML-3152 -- closing it

No commands on the dev machine. Three things in the browser, in this order:
Step 5 on the pull request, Step 6 in Teams and Jira, Step 7 the merge after
Suresh's "verified". Everything not done in AIML-3152 goes to AIML-3338
(Step 6); after that, the live-flow wiring of `extract()`.

## Done

- `development` merged in; review rounds one, two and three fixed
  (`3bc5683`, `15a1bb2`, `1e24a26`); agent baseline from five runs committed
  (`1e24a26`).
- `extract()` re-run on the final code (`extract-20261122-210606`); the 21 of
  28 agent run explained (HS-002, the coverage reply).
- The questions to Jeremy sent, no reply yet; follow-up story AIML-3338
  created; the reply under the first reminder posted.

## Step 5 -- the three replies and the new description

### The replies

Under "Low: "ft." now never ends a sentence" (on `extract.py`):

```text
Fixed as suggested: "ft." ends a sentence unless a lowercase word follows, so "Pool is 40 ft. Wants heaters." is two; tests for that and the deck case. None of the 90 golden notes splits differently because of sq., ft. or no.
```

Under "Medium: the disposition limit is set from three identical runs" (on
`golden_v1.json`):

```text
Option (a): a metric named with --allow-noisy now leaves the verdict even when the runs agree (an unknown name is refused), quick:disposition is out, and two more full runs make five. Full disposition 75.0-85.7, limit 14.4; one new run got 21/28 and the three-run limit flagged it REGRESSION, as you expected (cause in the description).
```

Under "Follow-up on the production-impact comment: what is still open or
stale":

```text
All three updated in the description: the five-run baseline, the split line (none of the 90 golden notes splits differently because of sq., ft. or no.), extract() re-run on the final code, and the agent run of development next to the branch's five.
```

Do not resolve any of them: wait for Suresh's "verified".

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
  - a quote the rep has given for that topic's products is code 1 (Create Opportunity); a quote for other products, or asking the customer to order, is not.
- U-04 and U-07 values start with the business category ("order placed: ...", "mispick: ...").

**This PR changes the live agent in production.** It reads the same outcome list and its own prompt:
- `dispositions.yaml`: code 1 is also cued by "gave a quote". "Send a quote", "interested" and the bare "quoted" stay out: "quoted" also fits a vendor's quote or a quote for other products (2 of the 3 golden notes with it).
- `behavioral_rules.yaml`: the same quote rule as `extract()`. With a cue alone, the agent gave code 1 to "will email quote" in some runs and not others.
- Measured below: the agent's disposition is the same on `development` and this branch, and the quote case it was written for (MH-006) is right in every branch run.

**Answer key v1.5** (`gs://sellntell-eval-np/golden_v1.5/`): two topics where material was left with no one spoken to are now not discussed. 28 topics scored, was 30.

**Agent baseline** (`evals/baselines/golden_v1.json`, `baseline.py`): five full runs of this branch on key v1.5. A score named with `--allow-noisy` is now left out of the verdict even when the runs agree, and an unknown name is refused; quick-mode disposition (9 topics, one topic = 11 points) is left out.

**README**: the rules, the evidence layout and its limits, the baseline and its limits, `golden_v1.5`.

`development` (AIML-3012, the confirmation classifier) is merged in. It changes none of this PR's files.

## Results on key v1.5, on the final code

`extract()`, three repeats each. "Before" is `development` (`extract-20261116-230453`), "after" is this branch (`extract-20261122-210606`).

| Score | Before | After |
|---|---|---|
| Disposition | 80/84 = 95.2% | 81/84 = 96.4% |
| Topics right by majority | 27 of 28 | 27 of 28 |
| Topic status | 99.5% | 99.5% |
| Over-claimed | 0% | 0.7% (2 of 306) |
| Event type | 91.1% | 94.2% |
| Faithfulness | 90.7% | 91.8% |
| Invented fields | 1.6% | 1.2% |

By topic the two differ on 2, not significant (p = 1.0): the branch gets MH-006 (a quote given, code 1), `development` gets HL-005 (see the limits). No topic changed between the branch's repeats.

The agent on key v1.5: `development` one full run, this branch five.

| | `development` | This branch |
|---|---|---|
| Disposition, topics right of 28 | 24 | 24, 24, 24, 21, 24 |
| MH-006 (a quote given, key code 1) | wrong | right in 5 of 5 |

Paired with `development`'s run, the branch's first run differs on 3 topics each way (p = 1.0), and was PASS against the baseline committed at the time; none of the 3 `development` gets is a quote case. The 21 of 28 run lost one case's three topics: the agent's first save left them out, and the test harness's scripted rep answers the coverage reminder with "I didn't get to that", so they were saved not discussed (see the limits).

The new agent baseline (five full runs of this branch):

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
  - **Disposition:** about the same as `development` (81 vs 80 of 84, p = 1.0); the gain is against the agent (83.6%).
  - **What it brings:** evidence that cannot be misquoted, the business rules in the prompt, event type +3 points.
  - **Trade-off:** over-claimed 0 → 0.7% (2 of 306): the same topic of one 6-unit note (IN-013) in 2 of 3 repeats; its prompt is the same as in the previous run, where it was 1 of 3.
- **Two topics wait on the business** (measured with a focused experiment: 5 repeats, one rule changed at a time):
  - **HL-005** (the customer will send items to be quoted; key: code 1). Cause: the quote rule here gives 99 to a quote not yet given. Saying "a quote the customer asked for is code 1" gives HL-005 code 1 in 5 of 5 and keeps every other quote case right, but also turns "I will email her a quote" (no one asked) into code 1 in 3 of 5. The business has answered only for a quote given; the two other cases are asked of the product manager.
  - **IS-010** ("Revisit <campaign>" with no conversation about it stated; key: discussed, code 3). Right in all 3 repeats of the final run, but the topic rule here leaves it on the edge (discussed in 4 of 5 and 2 of 5 in the experiment); `development`'s wording gets it 5 of 5 but marked a material-left topic discussed once. By the business's answer on material left (discussed only when someone was spoken to about it), the key's "discussed" is the one to correct.
  - **AIML-3338:** the product manager's answers in the prompts, the label corrections in key v1.5, the re-runs, and a paired `extract()`-against-agent comparison report.
- **The agent and `extract()` follow different rules, by design**:
  - **Topic and event-type rules:** the agent's prompt has the quote rule only, not the topic rule (material left) or the event-type rule, so key v1.5 counts those cases against it.
  - **Code 5:** "another brand preferred" (the business's answer 3) is stated in neither prompt (code 5's cues are about vendors). `extract()` gets HL-010 right in every repeat, the agent in 2 of 5 runs; AIML-3338 states it in `extract()`'s prompt.
  - **MH-002** ("ownership wants a different brand"): the key says 7, `extract()` gets it, the agent gives 99 in 4 of 5 runs. Whether it is 5 or 7 is asked of the product manager.
- **The harness's coverage reply**: when the agent's first save leaves a planned topic out, the scripted rep always answers "I didn't get to that", so the topic is saved not discussed even when the note discussed it (HL-002 in 4 of the 5 branch runs; HS-002's three topics in one). Changing the harness is its own ticket.
- **HL-006** (a two-word note): the agent asks the rep a question and stages nothing, and the harness's scripted rep answers only after something is staged. NOT STAGED in all 9 runs checked before the last two, so it moves no comparison; also a harness ticket.
- **Sentence splitting**: evidence is no finer than a sentence. A note with no sentence end is one unit (30 of the 90 golden notes; 24 of them discuss no planned topic), so citing it counts for any topic. Splitting those on ";" or " - " would change 1 of the 30. "etc.", "a.m.", "p.m.", "Inc." and "St." still end a sentence; a mid-sentence "ft." before a capital splits.
- **Bracketed numbers**: in a summary every bracketed number is removed, so "Model X[2]" copied into a summary loses its "[2]". In a field, "Suite [2]" in a note of two or more sentences is removed with the sentence numbers. Spoken input has no brackets, so neither is expected live.
- **Cost**: about 7% more ($3.60 → $3.85 per 1,000 notes; 2,836 → 3,172 input tokens per note, from the numbered sentences and the rules). Per-call time varies by day, so no speed difference is claimed.
- **Connection drops**: cases that lose their connection are retried once and then left out; a run over 10% is INVALID, and none of these runs was.
- **Text, not speech**: the golden notes are typed text; spoken input is not measured.
- **For the live-flow story**: an unconfirmed topic keeps its summary for the rep's question; nothing yet stops it being saved as confirmed.

## How to check

    uv run pytest tests/ -q                                         # 425 passed, 1 xfailed with the golden data
    uv run python -m evals.extract_eval.run --model gemini-3.8-flash --thinking low --allow-labelling-model --dispositions
    uv run python -m evals.agent_eval.run full

Data: `gs://sellntell-eval-np/golden_v1.5/` into `evals/v1/`.
````

Send a screenshot once the three replies and the description are posted, then
wait for Suresh's "verified" and Jeremy's answers.

## Step 6 -- question 7 to Jeremy, and the AIML-3338 story

### Question 7 to Jeremy (Teams, the same chat)

```text
Hi Jeremy, one more, from your answer 3 (another brand or vendor preferred = code 5). One note says the property's ownership decided on a different brand of refrigerators instead of ours. Is that 5 (Buying from preferred vendor already) or 7 (Does not meet brand/property guidelines)? "7: 5" or "7: 7" works. Thanks!
```

### Jira AIML-3338: replace the description with this, and set it to 5 points

```text
Goal: the proof that extract() can replace the agent in the live flow. extract() was introduced because the agent falls short (no guaranteed record shape, no must-capture fields, unsteady between identical runs). This story finishes what AIML-3152 left open and puts one comparison in front of the architect for approval. After it, extract() is wired into the live flow (AIML-3011/3116/3117).

1. Business answers. Apply the product manager's answers to questions 5-7 (a quote the customer asked for; a quote the rep offers unasked; "ownership wants a different brand"). State answer 3 (another brand or vendor preferred = code 5) in extract()'s prompt. The agent's quote rule follows the same answer while it is still live. Tests for each rule, with a control case that must not change.
2. Answer key, inside v1.5. Correct HL-005 (per answer 5), IS-010 (not discussed, per answer 1) and MH-002 (per answer 7) with a fix script and its test; upload to the bucket.
3. Focused experiment on "Revisit <topic>" notes, so IS-010's corrected label is given steadily; the wording change only if the experiment shows it is needed.
4. Explain every remaining miss: IN-013 (over-claimed in 2 of 3 repeats of the last run), and any new one.
5. Re-runs on the corrected key: one extract() golden run (3 repeats) against development; five full agent runs; the agent baseline re-exported; README figures updated.
6. Comparison report, extract() against the agent: same 90 notes, same key, same scorer, paired per item with significance, for disposition, topic status, over-claimed, event type, faithfulness, fields, cost and time per note. The agent shown with and without the topics lost to the test harness's coverage reply. What extract() does not cover (the dialogue with the rep) is named and left to the live-flow stories.
7. If disposition cannot reach significance on the golden topics (it needs about 6 topics extract() gets right and the agent misses, none the other way), the report says how many more labelled topics are needed.

Acceptance: the report is posted for the architect; every miss is explained; key v1.5 and the baseline match the business's answers.
```

## Step 7 -- after Suresh's "verified": resolve and merge

1. Resolve each thread Suresh has marked verified (read the whole thread first,
   in case an ask was reversed).
2. Merge with **Squash**, as the earlier PRs; message:
   `AIML-3152: evidence by sentence number, the business rules in extract(), key v1.5`
3. Move AIML-3152 to Done in Jira.

Send a screenshot after the merge.
