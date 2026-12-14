# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Teams message to the team: the bucket line in app/.env

> Hi team, heads-up: once the AIML-3195 PR merges into development, the app won't start without the reference-data bucket. After you pull development, add this line to your `app/.env` (it's also in `.env.example`):
>
> `SELLNTELL_REFERENCE_BUCKET=hds-sellntell-reference-dev`
>
> Your own gcloud login needs read access to that bucket. Anyone with viewer or above on prj-hds-np-data already has it. If startup stops with "SELLNTELL_REFERENCE_BUCKET is not set", the line is missing. If it fails reading the bucket, send me the error. The agent eval needs the same line.

## Step 23 -- dev: Suresh's review round 1, files and tests

All ten of Suresh's threads on the sell-n-tell PR are fixed here (nine code
changes with tests, and the two questions answered in evals/README.md). Eight
files are downloaded whole; the three files that the development merge also
touched (resilience.py, its test, and the eval's run.py) get only this round's
lines, in place, by a small script. In PowerShell on dev:

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git switch feature/AIML-3195-reference-data
git status --short
git log --oneline -1
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/e340c7e22d11db8d271fda2652a6fc7c252fa5c7"
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
$files = @(
  "app/extraction/catalog.py"
  "app/extraction/extract.py"
  "app/extraction/reference.py"
  "evals/README.md"
  "evals/extract_eval/compare.py"
  "tests/test_extract_eval_runner.py"
  "tests/test_extraction.py"
  "tests/test_reference_data.py"
)
$files.Count
fp @files
```

Check the fingerprints before going on (the versions on the branch now):
`ea1f079866ab` catalog.py, `cfdbb8b2f61b` extract.py, `2c2e09fefc12`
reference.py, `1aef40dc865e` README.md, `41315c7bf2dc` compare.py,
`e8bfd20cc1b0` test_extract_eval_runner.py,
`91329d0d943c` test_extraction.py, `3344ec38c750` test_reference_data.py. If
any differs, stop and send the output. `$files.Count` must print 8. Otherwise:

```powershell
foreach ($f in $files) { Invoke-WebRequest "$raw/sell-n-tell/$f" -OutFile $f -UseBasicParsing }
fp @files
Invoke-WebRequest "$raw/tools/aiml3195_r1_patch.py" -OutFile "$env:TEMP/aiml3195_r1_patch.py" -UseBasicParsing
uv run python "$env:TEMP/aiml3195_r1_patch.py" .
git diff --stat
uv run pytest tests -q | Select-Object -Last 1
uv run python -m evals.golden_wording | Select-Object -Last 1
uvx ruff@0.14.0 check app/extraction/reference.py tests/test_reference_data.py app/extraction/catalog.py evals/extract_eval/compare.py
uv run python -m app.extraction.reference check --store gs://hds-sellntell-reference-dev
uv run python -m app.extraction.reference set-version --store gs://hds-sellntell-reference-dev --kind campaigns --version v1
```

Expected:

- The branch is `feature/AIML-3195-reference-data` at f0d3350; `git status`
  shows only the three untracked files from before (`evals/dataset/`, two
  `tests/test_dataset_fix_*.py`).
- After the download: `990ede020e1b` catalog.py, `52d7f24d2384` extract.py,
  `211a449b8194` reference.py, `5f5d3a20ee04` README.md, `5d4308275dbe`
  compare.py, `da04dde81326` test_extract_eval_runner.py, `b505fd44b5c1` test_extraction.py,
  `9de93ff8bc7c` test_reference_data.py.
- The script prints `patched app/voice_notes_agent/resilience.py`, `patched
  evals/extract_eval/run.py` and `patched tests/test_aiml_3013_resilience.py`.
  If it prints `STOP:`, nothing was written: send it.
- `git diff --stat`: 11 files changed, 440 insertions(+), 90 deletions(-);
  resilience.py `7 +-`, run.py `9 +-`, test_aiml_3013_resilience.py `2 +`.
- Tests: no failures, 24 more passed than before (891 -> about 915, 1
  xfailed).
- `0 lines hold golden wording`; ruff: `All checks passed!`
- `check` prints the same four lines as before (campaigns v1, catalog v1,
  event_types v1, dispositions v1; 658 / 65 / 3 / 11; two NOTE lines).
  `set-version` to the version already in use writes nothing and prints the
  same lines: it only shows the new command works against the bucket.

Send a screenshot of each part. Do not commit yet.

## Step 24 -- after Step 23 is committed and pushed: replies on the PR

Reply on each thread. Do not resolve yet: resolve each one after Suresh says it is verified.

1. Event rule raw (extract.py):
   > Fixed: the rule now goes through `_unmark`, and upload refuses `<<<` or `>>>` in a type or the rule. Test next to the title/description one; v1 has neither, so the prompt is unchanged.
2. compare.py and the dropped sha256 (run.py):
   > Added: summary.json records a sha256 per kind of the bytes read, and compare.py shows `reference` (c1/k1/e1/d1) and `ref_sha`, which changes when a local folder's v1 is edited.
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
