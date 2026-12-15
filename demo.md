# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`. Do the steps in order; each
ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed); its steps come
back after AIML-3195.

Rounds 1 and 2 are replied. Done: dev is on `feature/AIML-3195-reference-data`
at 59af7f3; the three round 3 files are downloaded and their fingerprints match; 920 passed, 1 xfailed, ruff clean, `check` unchanged; committed and pushed as abb3467. The stash `aiml3559-hold` holds the AIML-3559 hold work and
the untracked `evals/dataset/`, `tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; leave it until AIML-3559 is rebuilt.

## Now -- AIML-3195 review round 3 (2 comments)

Fixes are in poc commit 4eac315: a 403 on manifest.json says it needs
permission to overwrite it; a failed manifest write names the folders written;
a failed read-back says the manifest was updated; the README's rollout is an
hds-agent-infra PR, not gcloud. Local: 1056 passed, 1 xfailed.

### 5. hds-agent-infra: commit and push the rollout setting

Done: the diff adds `SELLNTELL_REFERENCE_ROLLOUT: initial` under dev, qa and
prod; tests/test_apps.py passes.

```powershell
git add apps/sell-n-tell/app.yaml
git commit -m "Declare the sell-n-tell reference rollout setting"
git push
```

Then open the infra PR page and send a screenshot once its builds finish (both
should pass again).

### 6. Update the infra PR description, tell Sainitheesh

Add under "What this PR changes":

> Declares SELLNTELL_REFERENCE_ROLLOUT for dev, qa and prod. sell-n-tell reads its reference data once at startup; after a reference data change, a PR bumping this value starts a new revision. On merge, dev gets one new revision with the same image and data.

Send Sainitheesh (Teams):

> Added one small thing to the PR: SELLNTELL_REFERENCE_ROLLOUT for each environment. After a reference data change we bump it here to start a new revision, so nothing is changed outside Terraform. On merge dev gets one new revision, same image. Hope that is OK.

### 7. Reply on the AIML-3195 PR (abb3467 is pushed, so these can go now)

[Low] manifest errors:

> Fixed: a 403 on manifest.json now says it needs permission to overwrite it (storage.objects.delete); a failed manifest write names the folders written, and a failed read-back says the manifest was updated. Tests cover both.

[Question] rollout:

> Yes, hds-agent-infra manages it, so gcloud would drift. SELLNTELL_REFERENCE_ROLLOUT is now declared in app.yaml on the AIML-3559 infra PR, and the README says whoever ran the upload bumps it there with a PR.

## Later (not now)

- Rebuild AIML-3559's sell-n-tell branch on top of round 3 (new files will
  come from poc; the stash `aiml3559-hold` also holds the untracked dataset
  files, so restore those from it, do not drop it).
- Jira: unblock AIML-3338 and AIML-3403, with these comments.

AIML-3338:

> Unblocked: Jeremy answered Contact (everyone the note names), blank when nothing applies, an order before the visit (Recently Purchased) and the priority of positive outcomes on one topic.
> Next: starts after AIML-3195; two follow-ups with him (a quote plus a negative outcome, the Commercial outcome field) are needed before the key fix script runs.

AIML-3403:

> Unblocked: Jeremy answered U-01 (every contact the note names) and that a blank field is right when nothing applies.
> Next: runs after AIML-3338's key v1.7; his Commercial outcome answer is needed before the U-04 rule.

- Waiting on Suresh: his check of rounds 1-3 on the AIML-3195 PR (resolve each
  thread only after he says it is verified), and his answer on PRs into
  development getting no build.
- Waiting on Jeremy: the two follow-ups.
- Waiting on Sainitheesh: approval of the AIML-3559 infra PR.
