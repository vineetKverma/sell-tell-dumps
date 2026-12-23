# Your steps

Dev clone: `C:\Developer\sellNtell\sell-n-tell`. Do the steps in order; each ends with
what to send back.

AIML-3195 is merged into master (Jira Done). The dev stash `aiml3559-hold`
holds the AIML-3559 hold work and the untracked `evals/dataset/`,
`tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it (do not drop or pop it).

## Waiting on -- AIML-3403 only (nothing blocks AIML-3338)

Suresh has the Salesforce field questions. If there is no reply yet, add:

> Should we go ahead on this, or check these with the Salesforce team first?

## Now -- AIML-3338: corrections from the internal review

No prompt or code change: one README fix, then the PR text. AIML-3581 and
AIML-3586 are posted and wait for Suresh.

### Part 1 -- the README on dev

```powershell
git switch feature/AIML-3338-key-v17
git log --oneline -1
uv run python -c "import hashlib; print(hashlib.sha256(open('evals/README.md','rb').read().replace(b'\r\n', b'\n')).hexdigest()[:12])"
```

Expect: `08a52b6` and `c50b5ec9ebcd`. If either differs, stop. Then:

```powershell
Invoke-WebRequest "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/73f9eb9ebc7977802bd8a65ad8975e6afbb578fe/sell-n-tell/evals/README.md" -OutFile evals/README.md -UseBasicParsing
uv run python -c "import hashlib; print(hashlib.sha256(open('evals/README.md','rb').read().replace(b'\r\n', b'\n')).hexdigest()[:12])"
uv run python -m evals.golden_wording
git add evals/README.md
git diff --cached --stat
git commit -m "AIML-3338: README says which code 99 examples are ours"
git push
git log --oneline -2
```

Expect: `048a7484e6ac`; 0 lines hold golden wording; 1 file, 12 insertions and 9
deletions; the new commit over `08a52b6`. Send a screenshot.

### Part 2 -- attach the two probe scripts to PR 28

On the PR page, Attachments, "Browse to upload": `C:\tmp\key99_probe.py` and
`C:\tmp\key99_fix_probe.py`. They hold no note text.

### Part 3 -- PR 28 description: select all, paste this, Save

```markdown
## What changes

- **Prompt:** `extract()` now states the business's answers (listed below). The agent's prompt does not change.
- **Answer key v1.7:** carries the same answers: 3 topics, 4 event types, 20 field values. It is in the eval bucket; v1.6 is unchanged.
- **Agent baseline:** the same five runs, re-scored on v1.7.
- **Eval runner:** an `extract_eval` run with codes stops INVALID (exit 2) before any call when the reference data's codes differ from the repo's `dispositions.yaml`, since the prompt's code rule names codes by meaning.
- **Golden-wording check:** a contact named like the voice agent's "skip" intent is not read as a name when it is the first word of a Python comment outside `app/extraction/` ("# 1. Skip in ..."); it still is anywhere else on that line, in every other line and file, and anywhere under `app/extraction/`.

## The business's answers

| Subject | Rule |
|---|---|
| Contacts | Every customer person the rep spoke with, one item each. Not the front desk, and not someone named but not reached. If nobody was reached, the person the visit was for. |
| Orders | Placed before the visit: code 10, no commercial outcome. Placed during the visit: code 2, which wins over code 1. One the customer will place later: not code 2, no commercial outcome (the business says code 1; not in the prompt yet, AIML-3403). |
| Refusals | The reason's code wins over a quote. No fitting reason: code 3. |
| Program sign-up | A program or rebate sign-up: code 3. |
| Other brands and vendors | Another brand or vendor preferred: code 5. Under contract elsewhere: code 4. Code 7 only for a stated brand or property guideline. |
| Substitutes | Other models of the campaign's own kind, talked about because the usual ones are unavailable, count as discussed. |

The prompt also says that interest alone is code 99. `dispositions.yaml` says that in its comment on code 1. The four examples in the prompt (looking at a product, liking it, asking about it, taking it to someone else to decide) are our reading, not an answer from the business. The last one follows how HS-009 is keyed, and the business is being asked about it.

## extract() against the agent (90 golden notes, key v1.7)

| | Agent (5 runs) | extract() (2 runs, 3 repeats each) | Only extract() right / only the agent right | p |
|---|---|---|---|---|
| Event type | 82.8 | 96.7 | 13 / 2 | 0.007 |
| Topic status | 92.5 | 99.6 | 9 / 1 | 0.022 |
| Over-claimed topics (lower is better) | 7.1 | 0.0 | | |
| Disposition | 79.3 | 95.4 | 5 / 2 | 0.45 |
| Faithfulness | 77.3 | 89.8 | 15 / 6 | 0.078 |
| P1 field recall | 0 | 93.4, 94.2 | | |
| P1 value accuracy (last repeat of each run) | no fields saved | 91.4, 87.1 | | |

The paired columns compare the majority answer per item; an item right in exactly half its repeats counts as wrong (`extract()` on IN-013 and IS-010). p is a sign test. Invented fields: 0.9% and 1.0%. Cost: about $4.43 per 1,000 notes, about $8.86 from 2027. Median call 3.9 s, p95 6.7 and 7.5 s.

## How to read the numbers

- **Disposition:** the gain is not proven; 29 topics are too few.
- **p values:** not corrected for four tests. Corrected, only event type stays below 0.05.
- **Not the same start:** `extract()` was given the answers the key now holds; the agent was not. On key v1.6 the agent had 85.1 for event type and 83.6 for disposition.
- **Same model:** the model under test also helped label the key and judges faithfulness, so its scores may be flattering.
- **Wording chosen on these notes:** this flatters the prompt, the code 99 sentence most of all. Nine made-up notes (interest, a quote, a refusal, a sign-up, an order and others, 5 repeats each) were all right with it, but also without it, so they show no harm, not a gain. Summary wording worth about 5 points of faithfulness was left out because it lowered event type.
- **Not in the golden set:** no note has a contract or a refused quote. Those rules were checked on made-up notes only; the contract one before the last wording change, which did not touch its sentence.

## extract() before this PR and now (same key, v1.7)

| | Before this PR (2 runs) | First run of this PR | After the first review | Now (2 runs) |
|---|---|---|---|---|
| Event type | 95.3, 96.9 | 96.1 | 95.0 | 97.3, 96.1 |
| Disposition | 87.4, 89.7 | 89.7 | 92.0 | 97.7, 93.1 |
| Disposition, key has a real code | 32/39, 33/39 | 38/39 | 39/39 | 38/39, 37/39 |
| Disposition, key says 99 | 44/48, 45/48 | 40/48 | 41/48 | 47/48, 44/48 |
| Faithfulness | 88.5, 88.9 | 87.0 | 87.8 | 90.4, 89.3 |
| P1 field recall | 92.5, 91.7 | 93.1 | 93.6 | 93.4, 94.2 |

## The topics the key says are 99

The drop to 40 and 41 came from this PR's prompt, not from noise. An earlier version of this text said neither sentence moved topics off 99; that was wrong. Two later probes used the golden run's own call (judge off) with 10 repeats per prompt:

| | Key says 99 | Key has a real code | Both |
|---|---|---|---|
| Prompt before this PR (probe 1) | 151/160 | 103/130 | 254/290 |
| Prompt after the first review (probe 1) | 129/160 | 130/130 | 259/290 |
| Prompt after the first review (probe 2) | 135/160 | 129/130 | 264/290 |
| Prompt now (probe 2) | 157/160 | 125/130 | 282/290 |
| Prompt now (golden runs) | 91/96 | 75/78 | 166/174 |

- **IS-001** (code 1, 9 of 10 in probe 1): mostly "Codes 1 and 2 need the customer's positive response", which made interest look like code 1. Without that line: 3 of 10. The line is gone; a refusal still wins over a quote. Right in all 6 golden repeats now.
- **IS-002** (not discussed, 8 of 10 in probe 1): the new topic and field rules together with the new code rules; 1 of 10 with either alone. Right in all 6 golden repeats now.
- **HS-009** (code 3): 2 of 10 with the refusal sentence, 0 of 10 without; too few to name a cause. That sentence stays, as it is the business's answer. Right in all 6 golden repeats now.
- **HS-004 is a new miss:** never wrong before this PR (0 of 16 repeats), code 1 in 4 of 16 now (2 of 10 in probe 2, 2 of 6 in the golden runs). The note only says that pricing was shared; the model probably reads it as a quote given. Whether it is one is a question for the business.
- **IN-013 is not settled:** right 10 of 10 in probe 2, but code 1 in 3 of 6 golden repeats, all in one run. For the prompt as it is now, the golden runs' 91/96 is the number to use, not the probe's 157/160.
- **IS-010 is the cost:** marked not discussed in 3 of 6 golden repeats and 5 of 10 in probe 2, as often as before this PR (5 of 10 in probe 1). That is every miss where the key has a real code.
- **How the wording was chosen:** probe 2 compared three wordings. None met both limits set beforehand; this one got 125 of 130 real codes against a limit of 127. It was taken because no topic with a real code got a wrong code in exchange. Its lead over the next wording (157 to 151 on key-99) is within the spread: the same prompt moved 6 items between the two probes.
- **Not explained:** a first codes probe (3 repeats, earlier wordings of this prompt) read 43 and 44 of 48, above every block of 3 repeats in probe 1 (37, 40, 39).
- **To repeat the counts:** `uv run python -m evals.extract_eval.run --model gemini-3.8-flash --thinking low --allow-labelling-model --dispositions --repeats 10 --reference gs://<bucket>` at any commit of this PR; the scorecard prints both counts (this also runs the judge). The two probe scripts are attached to this PR. They are not in the repo because they swap sentences that this PR has since removed, so they only run on the commit before the last wording change (`ad5cce2`).

## Known limits

- **Contact fallback:** when the rep met only someone with no name and no role and the person the visit was for was out, the contact rule and the "unnamed counts as met" rule meet. On a made-up note of that kind the model is right 7 times in 10. Saying "nobody at all, not even someone unnamed" settles it but turns one-line notes that name nobody into Meetings (event type right 6 of 12 instead of 11 on the two such golden cases), so the wording stays.
- **Misses:** 54 were wrong in most repeats in this PR's first run. 34 are the model's, 12 are the same meaning scored as wrong, 4 are event type, topic or code, and 4 are open to question in the key. The largest group is who orders or approves (7). Field prompt and scorer work is AIML-3403.
- **No call time limit:** `extract()` sets no client timeout. Slow calls in the first run (up to 84 s) did not come back (p95 under 8 s in every golden run since); a time limit goes in before `extract()` is on the live path (AIML-3116).
- **Codes check in the eval only:** the app does not compare the reference data's codes with the ones the prompt names. It needs that check before `extract()` is on the live path (AIML-3116).
- **Not stated in the prompt:** that a later order is code 1, and what a quote gets when the note records no reaction to it. Both are left to AIML-3403.

## Checks

949 tests pass (1 expected failure), and the golden-wording check finds nothing.
```

### Part 4 -- PR 28 reply: edit the one you posted

**Comment (yours, under Suresh in the catch-all thread):** "Neither: the drop was real and came from our prompt ..."
**File:** `app/extraction/extract.py` (lines 228-231)
**Edit it, replace all the text with:**

> Neither: the drop was real and came from our prompt; our earlier answer was wrong. The probe makes the same call as the golden run. With 10 repeats, the prompt before this PR gets 151 of 160 on key-99 and the reviewed one 129. Why the first probe read 44 at 3 repeats is not explained.
>
> IS-001 came mostly from "Codes 1 and 2 need the customer's positive response", read as "interest is code 1". HS-009 was wrong 2 times in 10 with the refusal sentence and 0 without, too few to name a cause. MH-001 was the model's own "not discussed" (nothing in `rejected`), once in 10. HS-004 is a new miss: 0 of 16 before this PR, 4 of 16 now; probably "pricing shared" read as a quote given, which we are asking the business about.
>
> Rather than accept the trade, I changed the wording: that line is out, and interest alone is now code 99. Two golden runs of the new prompt give 47 and 44 of 48 on key-99, and 38 and 37 of 39 on real codes. IN-013 is not settled (wrong in one run, right in the other). Details are in the description, and the probe scripts are attached.

### Part 5 -- Teams, to Jeremy

> Hi Jeremy, two short questions on the topic outcome codes:
>
> 1. The rep only says they shared pricing with the customer. No quote is mentioned, and no reaction. Is that Create Opportunity, or should it go to manual review?
> 2. The customer is interested but will talk to someone else who decides. Should that go to manual review, or is it "No current need - revisit in the future"?

Send me the answers when they come. A changed answer goes into AIML-3403's prompt
round, not this PR.

## Later (not now)

### Waiting and next

- AIML-3338: after the corrections above, waiting for Suresh.
  Resolve each thread after Suresh says verified.
- AIML-3403, on hold until Andy replies (its dev work is in the stash
  `aiml3403-move`; keep it). Still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1) and one golden run.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow). It adds the app's check that the reference codes
  match the ones the prompt names, and a client time limit.
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- AIML-3581: pushed (`ba8ba6a`); Suresh approves, then merge. After the
  merge, the hold branch becomes `feature/AIML-3586-holds`, moves onto master and
  its PR is raised.
