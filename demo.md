# AIML-3338 -- your steps

Dev clone: `C:\Developer\sellNtell\sell-n-tell`. Do the steps in order; each ends with
what to send back.

AIML-3195 is merged into master (Jira Done). The dev stash `aiml3559-hold`
holds the AIML-3559 hold work and the untracked `evals/dataset/`,
`tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it (do not drop or pop it).

## Waiting on -- AIML-3403 only (nothing blocks AIML-3338)

Suresh has the Salesforce field questions. If there is no reply yet, add:

> Should we go ahead on this, or check these with the Salesforce team first?

## Now -- AIML-3338: one test file, then open the PR

Done: commit `7d4ee7e` pushed. The review before the PR asked for a fuller PR
text and a guard on the code list. One test file changes; the prompt does not,
so nothing is measured again.

### Part 1 -- the test file, commit, push

```powershell
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/80b8475922b79b7752e7c4819f2e21c91ecfdab8"
Invoke-WebRequest "$base/sell-n-tell/tests/test_extraction.py" -OutFile tests/test_extraction.py
uv run python -c "import hashlib; print(hashlib.sha256(open('tests/test_extraction.py','rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12])"
uv run python -m evals.golden_wording --require-data
uv run pytest tests -q | Select-Object -Last 1
git diff --stat
```

Expect: `74d82db6345a`; `0 lines hold golden wording`; `948 passed, 1 xfailed`;
one file in the diff. If any differs, stop and send a screenshot. Then:

```powershell
git add tests/test_extraction.py
git commit -m "AIML-3338: a test holds the code rule to the code list"
git push
```

### Part 2 -- open the PR (base: master)

Use this text, not the earlier one.

Title:

```text
AIML-3338: extract() follows the business's answers, measured against the agent on key v1.7
```

Description:

```markdown
## What changes

- **`extract()`'s prompt** states the business's answers:
  - Contacts: every customer person the rep spoke with, one item each. Someone
    named but not reached is not a contact, nor is the front desk. If nobody
    was reached, it is the person the visit was for.
  - Orders: one placed before the visit is code 10 with no commercial outcome.
    One placed during the visit is code 2 and wins over code 1.
  - Refusals: the reason's code wins over a quote. No fitting reason is code 3.
  - Another brand or vendor preferred is code 5; under contract elsewhere is
    code 4; code 7 is only for a stated brand or property guideline.
  - Other models of the campaign's own kind, talked about because the usual
    ones are unavailable, count as discussed.
- **Answer key v1.7** carries the same answers: 3 topics, 4 event types, 20
  field values. It is in the eval bucket; v1.6 is unchanged.
- **The agent's baseline** is re-scored on v1.7 (same five runs).
- **The golden-wording check** no longer reads the app's own commands ("skip",
  "cancel") as contact names.

The agent's prompt does not change.

## extract() against the agent (90 golden notes, key v1.7)

| | Agent (5 runs) | extract() (3 repeats) | Only extract() right / only the agent right | p |
|---|---|---|---|---|
| Event type | 82.8 | 96.1 | 14 / 1 | 0.001 |
| Topic status | 92.5 | 99.0 | 9 / 1 | 0.02 |
| Over-claimed topics (lower is better) | 7.1 | 0.3 | | |
| Disposition | 79.3 | 89.7 | 5 / 2 | 0.45 |
| Faithfulness | 77.3 | 87.0 | 15 / 5 | 0.04 |
| P1 field recall | 0 | 93.1 | | |
| P1 value accuracy | no fields saved | 89.8 | | |

Invented fields: 0.9%. Cost: $4.41 per 1,000 notes, $8.82 from 2027. The paired
columns compare the majority answer per item; p is a sign test.

## How to read the numbers

- The disposition gain is not proven: 29 topics are too few.
- `extract()` was given the answers the key now holds; the agent was not. On
  key v1.6 the agent had 85.1 for event type and 83.6 for disposition.
- The model under test also helped label the key and judges faithfulness, so
  its scores may be flattering.
- No golden note has a contract or a refused quote. Those rules were checked
  on made-up notes only.
- The p values are not corrected for four tests; corrected, only event type
  stays below 0.05.
- Against `extract()`'s two runs before this change, on the same key, the
  totals are level: event type 95.3 and 96.9, disposition 87.4 and 89.7,
  faithfulness 88.5 and 88.9, P1 recall 92.5 and 91.7. Underneath, topics
  keyed with a real code rose (82.1 and 84.6 to 97.4) and topics keyed 99 fell
  (91.7 and 93.8 to 83.3).
- Of the new rules' golden cases, the codes of IN-008 and MH-002 went from
  always wrong to always right. IN-013's code is still wrong, and TR-001's
  later order, right before, is now read as an order placed in 2 of 3 repeats.
- The prompt wording was chosen on these 90 notes, which flatters it a little.
  Summary wording worth about 5 points of faithfulness was left out because it
  lowered event type.

## Known limits

- 54 misses are wrong in most repeats: 34 are the model's, 12 are the same
  meaning scored as wrong, 4 are event type, topic or code, and 4 are open to
  question in the key. The largest group is who orders or approves (7). Field
  prompt and scorer work is AIML-3403.
- Some calls were slow: over 10 s in 1, 10 and 18 of 90 calls in the three
  repeats, 84 s at most. The same notes and prompt go out each time, so the
  prompt does not explain the rise. The median is 4.6 s, against 3.2 to 3.5 s
  before; the longer prompt may be part of that.
- The prompt gives nine code numbers a meaning, while the code list is versioned
  in the bucket. A test holds the repo's list to the prompt. For the bucket's,
  `reference upload` and `reference check` report a list that differs from the
  repo's but do not refuse it.
- The prompt does not say two things about codes: that a later order is code 1
  (the one golden note keyed this way, HS-003, is right in every repeat), and
  what a quote gets when the note records no reaction to it.

## Checks

948 tests pass (1 expected failure), and the golden-wording check finds
nothing.
```

Send a screenshot of the open PR.

## Later (not now)

### Waiting and next

- AIML-3338 after the PR is open: Jira update, then the review.
- AIML-3403 after AIML-3338 (it is measured on key v1.7): on hold until the
  Salesforce team answers the five field questions.
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- Sainitheesh's ask (after AIML-3338): the app must ignore manifest kinds it does
  not know (today a fifth kind stops it at the next restart). Small change in
  reference.py + tests, its own PR to master, before the AIML-3559 rebuild.
- After that: rebuild AIML-3559's sell-n-tell branch on top of it (new files will
  come from poc; the stash `aiml3559-hold` also holds the untracked dataset
  files, so restore those from it, do not drop it). The rebuilt create must
  also set the hold when a retried write turns out to be ours (D-147).
