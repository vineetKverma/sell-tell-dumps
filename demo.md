# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`. Do the steps in order; each
ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed); its steps come
back after AIML-3195.

The AIML-3195 PR is at eabee30, approved by Suresh. The dev stash
`aiml3559-hold` holds the AIML-3559 hold work and the untracked
`evals/dataset/`, `tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it.

## Now -- AIML-3195: point the PR at master (Suresh approved)

The follow-ups are pushed (eabee30). The PR goes to development today; it has
to go to master (PRs into master get builds).

### 1. Change the PR's destination to master

Checked: master and development are the same commit, and the branch carries
only its own 9 AIML-3195 commits on top. So nothing else comes along.

The "..." menu has no Edit. Try in this order, stop at the first that works:
1. Click the "development" label in the branch pair under the title; if it
   opens a branch picker, pick master and confirm.
2. Open https://bitbucket.org/fm_ebiz/sell-n-tell/pull-requests/26/edit ; if
   it shows a destination branch field, set master -> Save.
3. If neither works: Create pull request -> source
   feature/AIML-3195-reference-data, destination master; title and
   description copied from this PR (with step 2's changes); reviewer Suresh.
   Then add a comment on the old PR "Moved to the master PR: <new link>, so the
   pipeline runs" and Decline it. The comments stay readable on the old PR.

Then check: "Files changed" is 18, and within a few minutes the builds panel
shows a build. Send a screenshot.

Note: Suresh's approval was reset by the last push ("1+ approval" is red
again), so he has to approve once more; the reply in step 3 asks for it.

### 2. PR description (edit the PR, after step 1)

Replace the "Tests:" line with:

> Tests: 929 passed, 1 xfailed on dev; ruff clean on the changed files. New tests cover the manifest and versions, every refused input, two uploads at once (also against a mocked bucket), bucket errors (one line naming the object; firm or "may not have been updated"), a retried write of our own, startup stopping before background work, and the version ids on every record. No test reaches the network.

Add after it:

> Reference data on dev (v1 of each kind; sha256, first 8): campaigns a629814d, catalog 58ba4a72, event_types 85220d06, dispositions 2873f341. The app logs these at startup and `check` prints them, so a change shows.
>
> Rolling out: each instance reads the manifest once, at startup. After an upload or set-version, whoever ran it opens an hds-agent-infra PR that changes SELLNTELL_REFERENCE_ROLLOUT in apps/sell-n-tell/app.yaml for that environment; merging it starts a new revision. Not gcloud run services update: the next infra apply would undo it. Details in evals/README.md.
>
> Fails closed: an instance that cannot load the data (setting missing, no read access, a file missing or malformed, the bucket unreachable for 20 s of retries) does not start; there is no last-known-good copy. Running instances are not affected, and a new revision that fails keeps traffic on the old one.

### 3. Reply to his approval comment (after steps 1 and 2)

> Thanks! Both follow-ups are in (set_version returns whether it changed; fullmatch), the description now has the digests, the rollout step and fail-closed, and the PR now targets master so the pipeline runs. The last push reset your approval; could you approve again once the build passes?

Then resolve every thread on the PR (he approved: that is his verify).

### 4. Merge (when the build has passed and every check is green)

Merge -> merge strategy "Merge commit" -> leave "Close source branch"
unticked (AIML-3559 is rebuilt from this branch) -> Merge. Send a screenshot
of the merged PR.

## Later (not now)

### Teams (Jeremy, direct chat): thank him

Jeremy answered (no need to send the Likhit message). Reply:

> Thanks Jeremy, that's clear: Commercial outcome is the category only (the detail won't save in the picklist), a rebate sign-up maps to "No current need - revisit in the future", and a negative customer response wins over a quote. I'll wait for your answer on the contract one.

### Jira, unblock AIML-3338 and AIML-3403

Move each out of Blocked and add the comment.

AIML-3338:

> Unblocked: Jeremy answered Contact (everyone the note names), blank when nothing applies, an order before the visit (Recently Purchased), the order of positive outcomes, a negative response winning over a quote, and a program sign-up as "No current need - revisit in the future".
> Next: starts after AIML-3195; his answer on a quote plus a competitor contract is still open.

AIML-3403:

> Unblocked: Jeremy answered U-01 (every contact the note names), a blank field when nothing applies, and U-04 (Commercial outcome) as the picklist category only, without the detail.
> Next: runs after AIML-3338's key v1.7; whether the U-04 field limits values is to be checked with the Salesforce team.

### Waiting and next

- After AIML-3195 merges: rebuild AIML-3559's sell-n-tell branch on top of it (new files will
  come from poc; the stash `aiml3559-hold` also holds the untracked dataset
  files, so restore those from it, do not drop it). The rebuilt create must
  also set the hold when a retried write turns out to be ours (D-147).
- Waiting on Jeremy: a quote plus a competitor contract (he is checking with
  his stakeholders).
- AIML-3403: ask Suresh whether U-04 goes into a Salesforce picklist as is;
  Jeremy named the Salesforce team for field limits. Today U-04 is
  "category: detail"; a picklist keeps only the category.
- Waiting on Sainitheesh: approval of the AIML-3559 infra PR.
