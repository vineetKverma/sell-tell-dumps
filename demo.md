# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 23 -- dev: commit and push the review fixes

Done on dev: the round 1 files are in, 11 files changed (440+, 90-), 915
passed and 1 xfailed, golden wording 0 lines, ruff clean, and `check` and
`set-version` work against the bucket. In PowerShell on dev:

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git add app/extraction/catalog.py app/extraction/extract.py app/extraction/reference.py app/voice_notes_agent/resilience.py evals/README.md evals/extract_eval/compare.py evals/extract_eval/run.py tests/test_aiml_3013_resilience.py tests/test_extract_eval_runner.py tests/test_extraction.py tests/test_reference_data.py
git status --short
git commit -m "[AIML-3195] Review fixes: prompt markers, size cap, set-version, digests"
git push
git log --oneline -2
```

Expected: `git status` shows the 11 files as `M ` (staged) and only the three
untracked files from before; the push goes to
`origin/feature/AIML-3195-reference-data`; the log shows the new commit on
top of f0d3350. Send a screenshot.

## Step 24 -- after the push: replies on the PR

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
