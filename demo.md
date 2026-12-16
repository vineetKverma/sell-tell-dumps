# AIML-3338 -- your steps

Dev clone: `C:\Developer\sellNtell\sell-n-tell`. Do the steps in order; each ends with
what to send back.

AIML-3195 is merged into master (Jira Done). The dev stash `aiml3559-hold`
holds the AIML-3559 hold work and the untracked `evals/dataset/`,
`tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it (do not drop or pop it).

## Waiting on -- the questions that unblock AIML-3338 and AIML-3403

Send the question below to Jeremy; send back the replies (a screenshot is fine).

1. Jeremy -- AIML-3338: the quote answers are settled (D-154). One last
   question, same chat, while he is on:

> Thanks Jeremy, that's clear and very helpful. One last one, on contacts: you said list everyone the note names. Some notes name people the rep didn't talk to, e.g. "Bob was not available, met with Felicia" or "Joe was at lunch". Should we list only the people the rep actually talked with (in person, by phone or email), so here just Felicia, or everyone named, Bob too?

2. Suresh -- AIML-3403: sent. The closing ask was left out; if he has not
   replied by tomorrow, add:

> Should we go ahead on this, or check these with the Salesforce team first?

## Now -- AIML-3338 on top of master

AIML-3338's work (answers 3, 7, 8; the summary rule; the key v1.7 script) was
written before AIML-3195 merged. It now sits on the merged code, with its
tests and the probe updated for the event types and versions AIML-3195 added.
The old unpushed dev branch (fa395ef) stays as it is; this is a new branch.

Done: status clean, stash is `stash@{0}`, branch `feature/AIML-3338-key-v17`
made from origin/master (now 2374edd). Run all of this in
`C:\Developer\sellNtell\sell-n-tell`.

Done: master is 2374edd, the AIML-3195 merge (pull request #26), and its
files equal eabee30's (empty diff). Next:

Done: fingerprints all match; 943 passed, 1 xfailed; status as expected;
ruff per rule identical for master's copies and ours (11 and 32, all
pre-existing); the two new files clean.

Next, the probe (model calls; it reads the reference bucket):

```powershell
uv run python C:/tmp/answers_probe.py --model gemini-3.8-flash --repeats 3 --reference gs://hds-sellntell-reference-dev
```

Expect `reference: {... v1 ...}` and `12/12 as expected` (as before the move).
Do not commit yet. Send a screenshot of the probe's output.

## Later (not now)

### Waiting and next

- AIML-3338 after the probe: Jeremy's answers into extract()'s prompt (a
  negative response wins over a quote; a program sign-up is code 3; an
  order before the visit is code 10; U-01 every contact), the PENDING list
  in fix_answers_v17.py cleared, key v1.7 built on dev, one golden run, the
  agent baseline on v1.7, paired numbers, PR to master. Waits only on
  question 1 above for its last prompt line.
- AIML-3403 after AIML-3338 (it is measured on key v1.7): waits on
  question 2 above (Suresh's call) for U-04's shape.
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- Sainitheesh's ask (after AIML-3338): the app must ignore manifest kinds it does
  not know (today a fifth kind stops it at the next restart). Small change in
  reference.py + tests, its own PR to master, before the AIML-3559 rebuild.
- After that: rebuild AIML-3559's sell-n-tell branch on top of it (new files will
  come from poc; the stash `aiml3559-hold` also holds the untracked dataset
  files, so restore those from it, do not drop it). The rebuilt create must
  also set the hold when a retried write turns out to be ours (D-147).
