# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 14 -- Bitbucket: add commit 4 to the PR description (pushed, 6f1d2eb)

If not done yet, under the "Commit 3, checkov:" bullet, add:

    Commit 4, release files:
    - app_manifest read each release file with coalesce(yamldecode(...), {}), which fails when the file holds both a service image and job images (their values have different types). It now uses merge, which takes any shape and still turns an empty file into {}. Found by the new buckets fixture, the first with both; no real app has both today.

## Step 15 -- Bitbucket: the plan comment and the Wiz IaC findings

All 8 builds pass on commit 4 (CI: fmt, validate, terraform test, tflint,
checkov, python). Send:

- the plan comment(s) the plan build posted on the PR (scroll below the
  description to the activity; screenshot of the whole comment, expanded),
- the three Wiz IaC findings (click "Wiz IaC Scanner").

I'll then give the final "Plan and checks" paragraph for the description,
and the Teams reply to Sainitheesh.
