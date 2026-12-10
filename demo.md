# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 19 -- dev: the sell-n-tell code (both review rounds in), test, check

The reviewer passed it ("ready, with notes"). This takes all 17 files of the
story onto the dev branch, runs the tests and checks the real v1 files
against the new upload checks in a local folder (no bucket, nothing
uploaded). In PowerShell on dev:

```powershell
cd C:/Developer/sellNtell/sell-n-tell
git fetch origin
git switch feature/AIML-3195-reference-data      # if it says no such branch: git switch -c feature/AIML-3195-reference-data origin/development
git branch --show-current
git status --short
git log --oneline -1
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/dcd4a40ab474717a147fb8b7f6b47164babe6786/sell-n-tell"
function fp { foreach ($f in $args) { $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $o = New-Object System.Collections.Generic.List[byte]; for ($i = 0; $i -lt $b.Length; $i++) { if (-not ($b[$i] -eq 13 -and $i + 1 -lt $b.Length -and $b[$i + 1] -eq 10)) { $o.Add($b[$i]) } }; $h = [Security.Cryptography.SHA256]::Create().ComputeHash($o.ToArray()); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f } }
$files = "app/.env.example", "app/extraction/__init__.py", "app/extraction/campaigns.py", "app/extraction/catalog.py", "app/extraction/dispositions.py", "app/extraction/extract.py", "app/main.py", "app/voice_notes_agent/resilience.py", "evals/README.md", "evals/agent_eval/cases.py", "evals/extract_eval/run.py", "tests/test_aiml_3013_resilience.py", "tests/test_extract_eval_runner.py", "tests/test_extraction.py", "app/extraction/reference.py", "reference_seed/event_types.yaml", "tests/test_reference_data.py"
$before = $files[0..13]; fp @before
New-Item -ItemType Directory -Force reference_seed | Out-Null
foreach ($f in $files) { Invoke-WebRequest "$raw/$f" -OutFile $f -UseBasicParsing }
fp @files
uv run pytest tests -q | Select-Object -Last 1
uv run python -m evals.golden_wording | Select-Object -Last 1
uvx ruff@0.14.0 check app/extraction/reference.py tests/test_reference_data.py app/extraction/campaigns.py app/extraction/catalog.py app/extraction/dispositions.py
Remove-Item -Recurse -Force C:/tmp/ref-v1-check -ErrorAction SilentlyContinue
uv run python -m app.extraction.reference upload --store C:/tmp/ref-v1-check --campaigns evals/reference/campaign_topics.csv --catalog evals/v1 --event-types reference_seed/event_types.yaml --dispositions app/voice_notes_agent/resources/dispositions.yaml
```

Expected:

- The branch is `feature/AIML-3195-reference-data`; `git status` shows no
  changed tracked files.
- Before the download (the development versions): `18be4fecb260`
  .env.example, `69205903f2fc` \_\_init\_\_.py, `c31fa0e14926` campaigns.py,
  `711d5855c279` catalog.py, `3da562733dea` dispositions.py, `6d4f1f211982`
  extract.py, `0efec706f817` main.py, `9a131295f13b` resilience.py,
  `6e29d66854f5` README.md, `ad4796221c53` cases.py, `d55045a0e748` run.py,
  `61706f7de83c` test_aiml_3013_resilience.py, `44ecf7a26173`
  test_extract_eval_runner.py, `bfba6ccbc9f9` test_extraction.py. If any
  differs, stop and send it.
- After: `72709771e50a` .env.example, `bb40ea58645b` \_\_init\_\_.py,
  `ea6d1fbe27b9` campaigns.py, `ea1f079866ab` catalog.py, `e1645f1d77e4`
  dispositions.py, `cfdbb8b2f61b` extract.py, `e9d60094b896` main.py,
  `2d00089e044f` resilience.py, `1aef40dc865e` README.md, `074d736aeed3`
  cases.py, `89397fb3f9d4` run.py, `0532e8430f50`
  test_aiml_3013_resilience.py, `e8bfd20cc1b0` test_extract_eval_runner.py,
  `91329d0d943c` test_extraction.py, `2c2e09fefc12` reference.py,
  `5eae88444b7a` event_types.yaml, `3344ec38c750` test_reference_data.py.
- Tests: no failures (about 884 passed, if the same tests skip as in the
  reviewer's dev-set count).
- `0 lines hold golden wording`.
- ruff: `All checks passed!`
- The upload prints `campaigns v1, catalog v1, event_types v1, dispositions
  v1`, then `campaigns 658, fields 65, event types 3, codes 11`, then two
  `NOTE: campaigns:` lines (32 rows with no known vertical; 6 titles listed
  twice for one vertical).

Send a screenshot of each part. Do not commit yet.

## Step 16 -- optional, before the merge: the plan from the build log

On the PR, click the cb-agentops-infra-np-pr-plan build, open its log and
search for `Plan:` (one line per stack: identity, workload, access). Send a
screenshot of those lines, plus any `will be created` / `will be updated` /
`will be destroyed` lines for the workload stack. Not blocking.

## Step 18 -- dev, after the infra PR is merged: check the bucket

Don't create the bucket by hand: the workload apply that runs on merge
creates it, and a hand-made one would make that apply fail. Once the
`cb-agentops-infra-np-workload-apply` build for the merge commit is green,
in PowerShell on dev:

    gcloud storage buckets describe gs://hds-sellntell-reference-dev --project prj-hds-np-data --format="yaml(name,location,uniform_bucket_level_access,public_access_prevention,versioning_enabled,labels)"
    gcloud storage buckets get-iam-policy gs://hds-sellntell-reference-dev --format="yaml(bindings)"

Expected: location US-CENTRAL1, uniform access true, public access
prevention enforced, versioning true, the four labels; and a binding of
roles/storage.objectViewer for sa-sellntell-dev-run. Send both outputs.

## Next, once Steps 18 and 19 are back

Commit on dev (when told), upload v1 to the bucket, start the app against
it, then the sell-n-tell PR. Those steps come here then.

