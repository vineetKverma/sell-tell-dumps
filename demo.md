# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 23 -- dev: the startup log gets a sha256 per kind

The internal check of the round 1 fixes said "ready", with two optional
points, both taken: the startup log line (and the first line `check` /
`upload` / `set-version` print) now ends with the first 8 of each kind's
sha256, so a file replaced by hand inside v1 shows; and the runner test's four
lazy imports get their `noqa`. Three files are downloaded whole; main.py was
merged with development, so a small script changes only its lines. In
PowerShell on dev, one line at a time:

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git status --short
git log --oneline -1
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/6b5c63ba5cd421da760cafe2f72c90e3a65c4566"
$files = @(
  "app/extraction/reference.py"
  "tests/test_extract_eval_runner.py"
  "tests/test_reference_data.py"
)
$files.Count
fp @files
```

If `fp` is not defined any more (a new terminal), paste the `function fp`
line from before first. Expected: `$files.Count` prints 3; `211a449b8194`
reference.py, `da04dde81326` test_extract_eval_runner.py, `9de93ff8bc7c`
test_reference_data.py. If any differs, stop and send it. Otherwise:

```powershell
foreach ($f in $files) { Invoke-WebRequest "$raw/sell-n-tell/$f" -OutFile $f -UseBasicParsing }
fp @files
Invoke-WebRequest "$raw/tools/aiml3195_r1b_patch.py" -OutFile "$env:TEMP/aiml3195_r1b_patch.py" -UseBasicParsing
uv run python "$env:TEMP/aiml3195_r1b_patch.py" .
git diff --stat
uv run pytest tests -q | Select-Object -Last 1
uvx ruff@0.14.0 check app/extraction/reference.py tests/test_reference_data.py
uv run python -m app.extraction.reference check --store gs://hds-sellntell-reference-dev
```

Expected:

- `git status` shows only the three untracked files; the last commit is
  d5679ff.
- After the download: `d4c30ba32015` reference.py, `6b834828d005`
  test_extract_eval_runner.py, `71b6e477c39f` test_reference_data.py.
- The script prints `patched app/main.py`. If it prints `STOP:`, nothing was
  written: send it.
- `git diff --stat`: 4 files changed, 46 insertions(+), 10 deletions(-).
- Tests: 916 passed, 1 xfailed (one more than before).
- ruff: `All checks passed!`
- `check`'s first line is now `gs://hds-sellntell-reference-dev: campaigns
  v1, catalog v1, event_types v1, dispositions v1; sha256 campaigns ...,
  catalog ..., event_types ..., dispositions ...` (8 characters each); the
  other lines as before.

Send a screenshot of each part. Do not commit yet.

## Step 24 -- after Step 23 is committed and pushed: replies on the PR

Reply on each thread. Do not resolve yet: resolve each one after Suresh says it is verified.

1. Event rule raw (extract.py):
   > Fixed: the rule now goes through `_unmark`, and upload refuses `<<<` or `>>>` in a type or the rule. Test next to the title/description one; v1 has neither, so the prompt is unchanged.
2. compare.py and the dropped sha256 (run.py):
   > Added: summary.json records a sha256 per kind of the bytes read, and compare.py shows `reference` (c1/k1/e1/d1) and `ref_sha`, which changes when a local folder's v1 is edited. The startup log shows the first 8 of each too.
3. versions defaulting to None (extract.py):
   > `versions` is now a required keyword of `extract()`, `resilient_extract()` and `run_once()`; a test checks the signatures. Kept as an argument rather than a new shared class.
4. load_reference after replace (reference.py):
   > Fixed: the set the new manifest names is loaded before the write (`load_reference(store, manifest=new)`), so a failure leaves manifest.json as it was. The read-back stays.
5. Size cap (reference.py):
   > Added a 5 MB per-file cap (the export is about 0.5 MB): upload checks the size before reading the file, and load refuses it too. Tests for both.
6. set-version (reference.py):
   > Added `set-version --store --kind --version`, sharing upload's checks: version format, the set must load, generation guard, read-back. The README now uses it for going back.
7. DefaultCredentialsError (reference.py):
   > Fixed in `GcsStore`: no ADC is a ReferenceDataError ("no Google credentials: run gcloud auth application-default login"); check/upload print ERROR and exit 1, the eval stops with it.
8. load_catalog CRLF (catalog.py):
   > Changed to `read_bytes().decode("utf-8-sig")`; a test with CRLF in a quoted cell checks both readers agree.
9. notes() docstring (reference.py):
   > Reworded as suggested.
10. The two questions:
    > 1. A new revision (the normal deploy, same image) after an upload or set-version; in the README under "Rolling out". 2. Yes, on purpose: running instances are unaffected, a set that does not load is refused before it reaches the manifest, and reads retry for 20 s. Only dev has the bucket, grant and setting today; prod has the infra wiring but no resources yet (AIML-3446). README "Failing closed".

In the PR description, replace the line "Going back to an older version is
pointing the manifest at its folder." with:

> Going back is `set-version --kind <kind> --version vN`, with the same checks as an upload.

and in the "Upload command" bullet replace "Nothing is written unless every
file passes." with:

> Nothing is written unless every file passes (at most 5 MB each), and the manifest moves only if the whole set it would name loads.

Send a screenshot of the replies.

## Next

Left: Suresh's check of the round 1 replies; resolve each thread only after
he says it is verified. AIML-3116 steps come here after that.
