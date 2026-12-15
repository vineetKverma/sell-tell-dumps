# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 25 -- dev: Suresh's round 2 fixes

Three changes:

- Every bucket call now turns a 403, expired credentials or used-up retries
  into one ERROR line that names the object.
- An upload whose pre-write load fails also names the folders it already
  wrote.
- upload and set-version print a reminder to start a new revision after a
  change. The README "Rolling out" section now gives the forced change.

All three files are downloaded whole. In PowerShell on dev, one line at a
time:

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git status --short
git log --oneline -1
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/b04594862eaeb0e21ae8408881ee1aabad4f40b1"
$files = @(
  "app/extraction/reference.py"
  "evals/README.md"
  "tests/test_reference_data.py"
)
$files.Count
fp @files
```

If `fp` is not defined (new terminal), paste the `function fp` line from
before first.

Expected:

- `$files.Count` prints 3.
- The fingerprints are `d4c30ba32015` reference.py, `5f5d3a20ee04` README.md
  and `71b6e477c39f` test_reference_data.py.

If any differs, stop and send it. Otherwise:

```powershell
foreach ($f in $files) { Invoke-WebRequest "$raw/sell-n-tell/$f" -OutFile $f -UseBasicParsing }
fp @files
git diff --stat
uv run pytest tests -q | Select-Object -Last 1
uvx ruff@0.14.0 check app/extraction/reference.py tests/test_reference_data.py
uv run python -m app.extraction.reference check --store gs://hds-sellntell-reference-dev
```

Expected:

- `git status` shows only the three untracked files, and the last commit is
  6485ec8.
- After the download, the fingerprints are `5ce8cfa79827` reference.py,
  `2bef681a1dbe` README.md and `d4f10a72f81b` test_reference_data.py.
- `git diff --stat`: 3 files changed, 145 insertions(+), 33 deletions(-).
- Tests: 924 passed, 1 xfailed (8 new).
- ruff: `All checks passed!`
- `check`: the same lines as last time, with no reminder line, because
  `check` changes nothing.

Send a screenshot of each part. Do not commit yet.

## Step 26 -- dev: commit and push

```powershell
git add app/extraction/reference.py evals/README.md tests/test_reference_data.py
git status --short
git commit -m "[AIML-3195] Bucket errors as one line, rollout reminder"
git push
git log --oneline -2
```

Expected:

- The 3 files are staged (`M `), and the three untracked files are the only
  others.
- The new commit is on top of 6485ec8 and pushed.

Send a screenshot.

## Step 27 -- after Step 26: AIML-3446 comment, then the replies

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
