# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 27 -- AIML-3446 comment, then the replies

Round 2 fixes are on the branch as 59af7f3 (924 passed, 1 xfailed on dev).

First, comment on AIML-3446 (Suresh's point 1 asks for the dependency to be
written down):

> sell-n-tell (AIML-3195) does not start without the reference bucket, the run account's read access and SELLNTELL_REFERENCE_BUCKET, so deploying it to an environment waits on those here; only dev has them today.
> Follow-up for infra: an upload role that cannot overwrite version files (objectCreator, plus overwrite of manifest.json only under an IAM condition).

Then reply on each new thread. Do not resolve any of them yet.

1. GCS failures beyond credentials (reference.py, the `create` line):
   > Fixed: every bucket call goes through one wrapper in `GcsStore`. A 403 says which access is missing (read or write), expired credentials give the gcloud login hint, and other API errors (retries used up, 503) give one ERROR line naming the object. Tests cover `create` raising Forbidden, plus RefreshError, RetryError and 503, through upload, set-version and check.
2. New revision (README, "Rolling out"):
   > Agreed. This repo can't confirm it, so the README no longer relies on it: it forces a template change with `gcloud run services update <service> --update-env-vars SELLNTELL_REFERENCE_ROLLOUT=<what changed>` (the app doesn't read the value). upload and set-version now print that reminder after a change.
3. Folders already written (reference.py, `_switch`):
   > Fixed: when the load before the write fails, an upload now also names the folders it wrote ("campaigns/v2 were written but are not used"). set-version writes nothing, so its message is unchanged.
4. The two follow-ups (general comment):
   > 1. Noted on AIML-3446, and README "Failing closed" says a deploy elsewhere waits on it. 2. Right: only the commands enforce it, and the README now says so. The bucket grants only the run account's objectViewer; uploads use the developer's own login through project roles. The setup you describe fits our code exactly (create with generation 0, conditional replace of manifest.json only), and it's on AIML-3446 as an infra follow-up.

Optional: in the PR description, change the tests line to "Tests: 924 passed,
1 xfailed on dev".

Send a screenshot of the replies.

## Next

Left: Suresh verifies rounds 1 and 2. Resolve each thread only after he says
it is verified. AIML-3116 steps come here after that.
