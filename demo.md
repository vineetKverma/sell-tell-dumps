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

## Now -- manifest kinds fix: new story, commit, push, PR to sell-n-tell master

Dev is on `feature/reference-manifest-kinds` with the three changed files.

### Part 0 -- create the story in Jira (link it to AIML-3559)

Title:

```text
Reference data: ignore manifest kinds this version does not read
```

Description:

```text
The app refuses a reference manifest that holds any kind besides the four it reads (campaigns, catalog, event types, dispositions). Adding a new kind to the bucket would therefore stop every running image at its next restart. Raised by Sainitheesh on the reference rollout.
Change: the four kinds are still required and checked; any other kind is ignored, kept when upload and set-version rewrite the manifest, and named in the startup log and in check. A new kind can then go out data first and the image that reads it second.
```

Acceptance criteria:

```text
1. A manifest with an extra kind loads the four kinds and names the extra one in the startup log and in check.
2. upload and set-version keep the extra kind in the manifest.
3. A manifest missing one of the four kinds is still refused.
4. Tests cover each case; the README's Reference data section says a new kind goes out data first, the image that reads it second.
```

Send the story number; Part 1 gets it in place of AIML-XXXX.

### Part 1 -- commit and push

```powershell
$t = "AIML-XXXX"
git branch -m "feature/$t-manifest-kinds"
git add app/extraction/reference.py tests/test_reference_data.py evals/README.md
git status --short
git commit -m "${t}: a manifest kind this version does not read is kept, not refused"
git push -u origin "feature/$t-manifest-kinds"
git log --oneline -2
```

Expect: status shows the three files as `M ` (staged) and the dataset files
as `??` (not added); the commit names the ticket; push makes the branch on
origin; the log's second line is master's last commit. Send a screenshot.

### Part 2 -- the PR (Bitbucket, sell-n-tell)

Source `feature/<ticket>-manifest-kinds`, target `master`. Reviewers: Suresh
(architect, approves sell-n-tell code) and Sainitheesh (raised the ask).

Title:

```text
<ticket>: Reference data: a manifest kind this version does not read is kept, not refused
```

Description (paste as is):

```text
**What**
- A manifest kind this version does not read no longer stops the app. The four kinds it reads are still required and checked; any other kind is ignored.
- `upload` and `set-version` keep that kind when they rewrite the manifest.
- The startup log and `check` name it: `; not read by this version: <kind>`.
- README (Reference data): a new kind goes out data first, the image that reads it second.

**Why**
- Raised by Sainitheesh on the reference rollout: the manifest had to hold exactly the four kinds, so adding a fifth would stop running images at their next restart.

**Tests**
- 6 new tests in `tests/test_reference_data.py`: an extra kind (a version, a bare number, a list) loads the four; the log line names it, and says nothing when there is none; `upload` and `set-version` keep it; a manifest missing one of the four is still refused.
- Full suite: 947 passed, 1 xfailed, 1 failed. The failure is `test_no_golden_wording_in_the_prompts_scorer_or_tests`, which fails on master too (941 passed without this change). It reads the local golden set (it skips without it) and clears when the AIML-3338 PR merges.
- ruff: all checks passed on both files.

**Not in this PR**
- Refusing an uploaded code list whose labels differ from the codes the prompt names: a separate change.
```

### Part 3 -- Jira (the new ticket)

```text
Done: ignore-unknown-manifest-kinds fix on its own branch; tests pass on dev; PR to sell-n-tell master raised.
Next: review by Suresh and Sainitheesh, then AIML-3559's rebuild on top of it.
```

## Later (not now)

### Waiting and next

- AIML-3338: PR open, waiting for Suresh's review.
- AIML-3403, on hold until Andy replies (its dev work is in the stash
  `aiml3403-move`; keep it). Still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1) and one golden run.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow).
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- After the manifest PR: rebuild AIML-3559's sell-n-tell branch on top of it (new files will
  come from poc; the stash `aiml3559-hold` also holds the untracked dataset
  files, so restore those from it, do not drop it). The rebuilt create must
  also set the hold when a retried write turns out to be ours (D-147).
