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

## Now -- AIML-3338 review fixes (Suresh's comments): what changed in the run

Parts 1-8 done: the settled prompt on dev (not committed); final golden run
extract-20261221-223542 (0 errors).

### Part 9 -- extract() against the agent on the final run (no model calls)

```powershell
$out = "\\tsclient\C\tmp\dev_out"
Invoke-WebRequest "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/1fdcb3dae355733859a3e72649b88b6d4e14bcb4/tools/paired_agent.py" -OutFile C:/tmp/paired_agent.py
uv run python -c "import hashlib; print(hashlib.sha256(open('C:/tmp/paired_agent.py','rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12])"
$runs = "full-20261119-234138", "full-20261120-113919", "full-20261120-141514", "full-20261122-211005", "full-20261122-233919"
$dirs = ($runs | ForEach-Object { "evals/runs/$_/rescore-full" }) -join " "
cmd /c "uv run python C:/tmp/paired_agent.py --agent $dirs --extract extract-20261221-223542 > $out\final_paired.txt 2>&1"
```

Expect: `131e64fcdded`; `final_paired.txt` written (ids and counts only).

### Part 10 -- commit and push (same branch, adds to the open PR)

```powershell
git status --short
git add app/extraction/extract.py evals/golden_wording.py evals/extract_eval/run.py evals/README.md tests/test_extraction.py tests/test_golden_wording.py tests/test_prompt_rules.py tests/test_reference_data.py
git commit -m "AIML-3338: a later order is not code 2, eval codes held to the repo's file, narrower name exemption"
git push
git log --oneline -3
```

Expect: status shows the eight files `M` and the usual `??` dataset files;
only the eight are added; push to `feature/AIML-3338-key-v17`; the log's top
line is the new commit over `0d0645f`. Send a screenshot.

### Part 11 -- after Part 10: replace the PR description (Bitbucket, the AIML-3338 PR)

Edit the description, select all, paste this (title unchanged):

```markdown
## What changes

- **Prompt:** `extract()` now states the business's answers (listed below). The agent's prompt does not change.
- **Answer key v1.7:** carries the same answers: 3 topics, 4 event types, 20 field values. It is in the eval bucket; v1.6 is unchanged.
- **Agent baseline:** the same five runs, re-scored on v1.7.
- **Eval runner:** an `extract_eval` run with codes stops INVALID (exit 2) before any call when the reference data's codes differ from the repo's `dispositions.yaml`, since the prompt's code rule names codes by meaning.
- **Golden-wording check:** a contact named like the voice agent's "skip" intent is not read as a name in a code comment; it still is in every other line and anywhere under `app/extraction/`.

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
| P1 value accuracy | no fields saved | 89.0 | | |

The paired columns compare the majority answer per item; p is a sign test. Invented fields: 0.9%. Cost: $4.42 per 1,000 notes, $8.83 from 2027. Median call 3.7 s, p95 7.5 s.

## How to read the numbers

- **Disposition:** the gain is not proven; 29 topics are too few.
- **p values:** not corrected for four tests. Corrected, none stays below 0.05.
- **Not the same start:** `extract()` was given the answers the key now holds; the agent was not. On key v1.6 the agent had 85.1 for event type and 83.6 for disposition.
- **Same model:** the model under test also helped label the key and judges faithfulness, so its scores may be flattering.
- **Wording chosen on these notes:** this flatters the prompt a little. Summary wording worth about 5 points of faithfulness was left out because it lowered event type.
- **Not in the golden set:** no note has a contract or a refused quote. Those rules were checked on made-up notes only.

## extract() before and after the review (same key)

| | First run of this PR | After the review |
|---|---|---|
| Event type | 96.1 | 95.0 |
| Disposition | 89.7 | 92.0 |
| Disposition, key has a real code | 38/39 | 39/39 |
| Disposition, key says 99 | 40/48 | 41/48 |
| Faithfulness | 87.0 | 87.8 |
| P1 field recall | 93.1 | 93.6 |

- **Key says 99:** IN-013 is wrong in every run, before this PR too (code 1 now, not discussed before). The other misses are single repeats (HS-004, HS-009, IS-001) and MH-001's third topic marked not discussed. The PR's prompt as is, without the refusal sentence, and without the sign-up sentence scored 44/48 each time (3 repeats each): neither sentence moves topics off 99.
- **Event type:** 95.0 is inside the spread of the earlier runs on this key (95.3, 96.1, 96.9).
- **TR-001:** its later order is wrong in 1 of 3 repeats with the new line, against 2 of 3 before; "a later order is code 1" is left to AIML-3403.

## Known limits

- **Contact fallback:** when the rep met only someone with no name and no role and the person the visit was for was out, the contact rule and the "unnamed counts as met" rule meet. On a made-up note of that kind the model is right 7 times in 10. Saying "nobody at all, not even someone unnamed" settles it but turns one-line notes that name nobody into Meetings (event type right 6 of 12 instead of 11 on the two such golden cases), so the wording stays.
- **Misses:** 54 were wrong in most repeats in this PR's first run. 34 are the model's, 12 are the same meaning scored as wrong, 4 are event type, topic or code, and 4 are open to question in the key. The largest group is who orders or approves (7). Field prompt and scorer work is AIML-3403.
- **No call time limit:** `extract()` sets no client timeout. Slow calls in the first run (up to 84 s) did not come back (p95 7.5 s); a time limit goes in before `extract()` is on the live path (AIML-3116).
- **Not stated in the prompt:** that a later order is code 1, and what a quote gets when the note records no reaction to it.

## Checks

949 tests pass (1 expected failure), and the golden-wording check finds nothing.
```

### Part 12 -- Jira (AIML-3338)

```text
Done: Suresh's first review round fixed on the PR branch (code rule lines, eval stops on differing codes, narrower name exemption, contact limit stated); final golden run in the description.
Next: Suresh's replies and his check of the threads.
```

## Later (not now)

### Waiting and next

- AIML-3338: after the probe, the prompt is settled, one fresh golden run for
  the PR's numbers, then the replies.
- AIML-3403, on hold until Andy replies (its dev work is in the stash
  `aiml3403-move`; keep it). Still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1) and one golden run.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow).
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- AIML-3581: PR to master raised; waiting for Suresh and Sainitheesh.
- AIML-3559 rebuild (feature/AIML-3559-holds from the AIML-3581 branch): its
  steps come back after AIML-3338's round (not started on dev).
