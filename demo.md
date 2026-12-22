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

## Now -- two parts, in order

### A -- AIML-3338 PR: Suresh's two new comments (description only, no code)

1. Edit the PR description, select all, paste this, Save:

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
| Orders | Placed before the visit: code 10, no commercial outcome. Placed during the visit: code 2, which wins over code 1. One the customer will place later: not code 2, no commercial outcome. |
| Refusals | The reason's code wins over a quote. No fitting reason: code 3. |
| Program sign-up | A program or rebate sign-up: code 3. |
| Other brands and vendors | Another brand or vendor preferred: code 5. Under contract elsewhere: code 4. Code 7 only for a stated brand or property guideline. |
| Substitutes | Other models of the campaign's own kind, talked about because the usual ones are unavailable, count as discussed. |

## extract() against the agent (90 golden notes, key v1.7)

| | Agent (5 runs) | extract() (3 repeats) | Only extract() right / only the agent right | p |
|---|---|---|---|---|
| Event type | 82.8 | 95.0 | 13 / 3 | 0.021 |
| Topic status | 92.5 | 99.5 | 9 / 1 | 0.022 |
| Over-claimed topics (lower is better) | 7.1 | 0.0 | | |
| Disposition | 79.3 | 92.0 | 5 / 3 | 0.73 |
| Faithfulness | 77.3 | 87.8 | 14 / 4 | 0.031 |
| P1 field recall | 0 | 93.6 | | |
| P1 value accuracy (last repeat) | no fields saved | 89.0 | | |

The paired columns compare the majority answer per item; p is a sign test. Invented fields: 0.9%. Cost: $4.42 per 1,000 notes, $8.83 from 2027. Median call 3.7 s, p95 7.5 s.

## How to read the numbers

- **Disposition:** the gain is not proven; 29 topics are too few.
- **p values:** not corrected for four tests. Corrected, none stays below 0.05.
- **Not the same start:** `extract()` was given the answers the key now holds; the agent was not. On key v1.6 the agent had 85.1 for event type and 83.6 for disposition.
- **Same model:** the model under test also helped label the key and judges faithfulness, so its scores may be flattering.
- **Wording chosen on these notes:** this flatters the prompt a little. Summary wording worth about 5 points of faithfulness was left out because it lowered event type.
- **Not in the golden set:** no note has a contract or a refused quote. Those rules were checked on made-up notes only.

## extract() before this PR, and before and after the review (same key, v1.7)

| | Before this PR (2 runs) | First run of this PR | After the review |
|---|---|---|---|
| Event type | 95.3, 96.9 | 96.1 | 95.0 |
| Disposition | 87.4, 89.7 | 89.7 | 92.0 |
| Disposition, key has a real code | 32/39, 33/39 | 38/39 | 39/39 |
| Disposition, key says 99 | 44/48, 45/48 | 40/48 | 41/48 |
| Faithfulness | 88.5, 88.9 | 87.0 | 87.8 |
| P1 field recall | 92.5, 91.7 | 93.1 | 93.6 |

- **Better:** the codes of IN-008 and MH-002 were wrong in every repeat before this PR and are right in both runs of this PR.
- **Key says 99:** IN-013 is wrong in every run, before this PR too (code 1 now, not discussed before). The other misses are single repeats (HS-004, HS-009, IS-001) and MH-001's third topic marked not discussed. A separate codes probe (3 repeats per prompt, no judge) gave the PR's prompt 44/48 as is, without the refusal sentence, and without the sign-up sentence, and the review prompt 43/48 with the refusal sentence and 42/48 without: neither sentence moves topics off 99, and one item in 48 cannot decide it. The refusal sentence stays because it is the business's answer (no fitting reason: code 3).
- **Event type:** 95.0 is about the same as the earlier runs on this key (95.3, 96.1, 96.9): one item in 258 below the lowest.
- **TR-001:** its later order is wrong in 1 of 3 repeats with or without the new line (codes probe); "a later order is code 1" is left to AIML-3403.

## Known limits

- **Contact fallback:** when the rep met only someone with no name and no role and the person the visit was for was out, the contact rule and the "unnamed counts as met" rule meet. On a made-up note of that kind the model is right 7 times in 10. Saying "nobody at all, not even someone unnamed" settles it but turns one-line notes that name nobody into Meetings (event type right 6 of 12 instead of 11 on the two such golden cases), so the wording stays.
- **Misses:** 54 were wrong in most repeats in this PR's first run. 34 are the model's, 12 are the same meaning scored as wrong, 4 are event type, topic or code, and 4 are open to question in the key. The largest group is who orders or approves (7). Field prompt and scorer work is AIML-3403.
- **No call time limit:** `extract()` sets no client timeout. Slow calls in the first run (up to 84 s) did not come back (p95 7.5 s); a time limit goes in before `extract()` is on the live path (AIML-3116).
- **Not stated in the prompt:** that a later order is code 1, and what a quote gets when the note records no reaction to it.

## Checks

949 tests pass (1 expected failure), and the golden-wording check finds nothing.
```

2. Replies:

**Comment:** "Two small points on the updated description. 1. The before and after table ..."
**File:** none (PR overall comment)
**Reply:**

> Both done: the table has the before-this-PR column back (key has a real code 32 and 33 of 39, IN-008 and MH-002 with it), and event type now says about the same, one item in 258 below the lowest earlier run.

**Comment (reply under Suresh in the catch-all thread):** "Thanks, the sign-up sentence and the answers table are what I wanted. One loose end on the evidence ..."
**File:** `app/extraction/extract.py` (lines 228-231)
**Reply:**

> The description now says where each number comes from: 44 and 45 of 48 are the two golden runs before this PR, 40 and 41 this PR's golden runs, and 44 / 43 / 42 a separate codes probe (3 repeats, no judge). The probe was a one-off script, not in the repo. Agreed: the refusal sentence stays because it is the business's answer, and the description says so.

### B -- AIML-3581 PR (pushed as `73550e3`): description and replies

#### B1 -- PR description: select all, paste this, Save

```markdown
**What**

- A manifest kind this version does not read no longer stops the app. The four kinds it reads are still required and checked; any other kind is ignored.
- `upload` and `set-version` keep that kind when they rewrite the manifest.
- The startup log and `check` name it: `; not read by this version: <kind>`.
- `upload` takes a stored manifest without one of the kinds this version reads only when that kind's file is given in the same call, so a new kind goes out data first. README: dev `upload --<newkind> <path>`; qa/stg/prod: pin it in the agent-infra release file (AIML-3569).

**Why**

- Raised by Sainitheesh on the reference rollout: the manifest had to hold exactly the four kinds, so adding a fifth would stop running images at their next restart.

**Tests**

- 8 new tests in `tests/test_reference_data.py`: an extra kind (a version, a bare number, a list) loads the four; the log line names it, and says nothing when there is none; `check` prints it; `upload` and `set-version` keep it; `upload` adds a missing kind only when that kind's file is given; a manifest missing one of the four is still refused.
- Full suite: 949 passed, 1 xfailed, 1 failed. The failure is `test_no_golden_wording_in_the_prompts_scorer_or_tests`, which fails on master too (941 passed without this change). It reads the local golden set (it skips without it) and clears when the AIML-3338 PR merges.
- ruff: all checks passed on both files.

**Not in this PR**

- Refusing an uploaded code list whose labels differ from the codes the prompt names: a separate change.
```

#### B2 -- replies (paste under each; resolve after verified)

**1. Comment:** "nit: _check_manifest still returns dict[str, str], but extra-kind values are no longer validated ..."
**File:** `app/extraction/reference.py` (lines 383-384)
**Reply:**

> Fixed: the manifest functions now return dict[str, Any], and the docstring says only the values of the kinds this version reads are checked to be versions.

**2. Comment:** "nit: The description says the startup log and check both name the ignored kind ... nothing exercises main(["check", ...])"
**File:** `tests/test_reference_data.py` (lines 162-165)
**Reply:**

> Added: a test runs main(["check", "--store", ...]) on a manifest with an extra kind and checks the "not read by this version" line and exit 0.

**3. Comment:** "Reviewed the diff and checked it out ... upload cannot add it to an existing four-kind manifest ..."
**File:** none (PR overall comment)
**Reply:**

> Thanks. Fixed as discussed on the README thread: upload now gives the data-first path on dev.

**4. Comment (README thread, reply under Sainitheesh):** "Agree with option 1, scoped to dev ..."
**File:** `evals/README.md` (lines 411-414)
**Reply:**

> Done as agreed: upload takes a stored manifest without a kind only when that kind's file is given in the same call, and still refuses one missing any other kind (test added). The README keeps the sentence and adds the dev / qa-stg-prod line with AIML-3569.

## Later (not now)

### Waiting and next

- AIML-3338: all 7 replies posted; waiting for Suresh. Resolve each thread
  after he says verified; send any new comment.
- AIML-3403, on hold until Andy replies (its dev work is in the stash
  `aiml3403-move`; keep it). Still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1) and one golden run.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow).
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- AIML-3559 rebuild: after AIML-3581's round; its commit is rebuilt on top of
  the AIML-3581 fix first (both change reference.py), then new dev steps.
