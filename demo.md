# AIML-3152 -- what is left

Run everything in `C:/Developer/sellNtell/sell-n-tell`. Do the steps in order;
do not start a step until the one before it is confirmed.

## Done

- `development` merged in; review rounds one and two fixed (`3bc5683`,
  `15a1bb2`); agent baseline committed (`1d97230`).
- The two misses traced (HL-005, IS-010); the questions to Jeremy; follow-up
  story AIML-3338 created; the reply under the first reminder posted.

## The third review round asks for

- **"ft." before a capital** (`extract.py`): split after "ft." unless a
  lowercase word follows, plus a test for "Pool is 40 ft. Wants heaters.".
- **The baseline gate** (`golden_v1.json`): leave quick-mode disposition out
  of the verdict (one topic is 11 points) and add two full runs, so the
  full-mode limit does not rest on three equal runs.
- **The description** is out of date: it is replaced after the measurements,
  with the agent before/after and the re-run `extract()`.

Plan: **Step 1** the files and the tests (done); **Step 2** the
measurements (done); **Step 3** why one new run dropped (done); **Step 4** the
README figures, one commit and push; **Step 5** the replies and the new
description.

## Step 4 -- the README figures, the commit and the push

Step 3 is done: the 21 of 28 run lost one case's three topics (HS-002) to the
coverage reminder; it was flagged REGRESSION by the three-run baseline and is
within the new five-run limit (14.4 points). The README now says so.

```powershell
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/feature/AIML-3152-extract-followup"
Invoke-WebRequest "$raw/sell-n-tell/evals/README.md" -OutFile evals/README.md -UseBasicParsing
fp evals/README.md
uv run pytest tests/ -q
git status --short
```

- `fp` must print `a112ee81e714`.
- Tests: 425 passed, 1 xfailed, 0 failed.
- `git status --short` lists ` M` for exactly seven files: the six from
  Step 1 and `evals/baselines/golden_v1.json`, plus the two untracked items.

If all three match:

```powershell
git add app/extraction/extract.py tests/test_extraction.py evals/agent_eval/baseline.py evals/agent_eval/run.py tests/test_agent_eval_regression.py evals/README.md evals/baselines/golden_v1.json
git commit -m "AIML-3152: ft. ends a sentence before a capital; baseline from five runs, quick disposition out of the verdict"
git push
git log --oneline -2
```

Send the output and wait.

## Only if not sent yet: the message to Jeremy (Teams, the chat with his earlier answers)

```text
Hi Jeremy, thanks again for the answers. Following your answer 2 (a quote given = Create Opportunity), two follow-ups on quotes not given yet. This only decides the campaign's outcome; the quote itself is recorded in the commercial outcome field either way.

5. The customer asks for a quote on the campaign's products ("She asked me for a quote on the microwaves" or "He'll send me what he orders so I can quote it"). Create Opportunity, or needs review (99)?

6. The rep offers to send a quote, but the customer didn't ask for one ("Went over the microwaves, I'll email her a quote"). Create Opportunity, or needs review (99)?

Something like "5: 1, 6: 99" works perfectly. Thanks!
```
