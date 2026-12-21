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

## Now -- AIML-3581 review (Suresh's 3 comments, Sainitheesh's README reply)

Pushed on dev as `73550e3` over `3336a13` (3 files, +51/-20, same as local).
Do the parts below in order.

### Part 2 -- PR description: select all, paste this, Save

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

### Part 3 -- replies (paste under each; resolve after verified)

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
