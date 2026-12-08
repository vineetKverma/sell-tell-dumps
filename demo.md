# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 3 -- Bundle the files local is missing or has old

The fingerprints showed 11 files changed and 20 new since local's copy
(AIML-3011, AIML-2936 and AIML-3013's work). The bundle carries 23 of them
exactly, with a checksum per file; the 8 images and audio clips are left out
(not needed).

```powershell
cd C:\Developer\sellNtell\sell-n-tell
$raw = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/0f747aab950cb4fd196602f9ae22d94a6f5c0034"
Invoke-WebRequest "$raw/tools/export-files-md.ps1" -OutFile C:\tmp\export-files-md.ps1 -UseBasicParsing
$sync = ".gitignore", "app/.env.example", "app/main.py", "app/voice_notes_agent/confirmation.py",
  "app/voice_notes_agent/live_credentials.py", "app/voice_notes_agent/tools.py", "demo_assets/gen_flows.py",
  "pyproject.toml", "scripts/ws_smoke_test.py", "tests/test_confirmation_classifier.py", "uv.lock",
  ".env.example", "app/voice_notes_agent/dialogue_state.py", "app/voice_notes_agent/resilience.py",
  "cloudbuild.yaml", "docs/AIML-2936-e2e-deployment-testing.md", "evals/baselines/golden_v1.json",
  "scripts/_deployed.py", "scripts/run_smoke_test.ps1", "scripts/ws_audio_smoke_test.py",
  "tests/test_aiml_3013_resilience.py", "tests/test_dialogue_state.py", "tests/test_session_create_endpoint.py"
Set-ExecutionPolicy -Scope Process Bypass -Force
& C:\tmp\export-files-md.ps1 -Out \\tsclient\C\tmp\sync\files.md -Files $sync
```

Expect: `done -> \\tsclient\C\tmp\sync\files.md  (23 files)`. It lands on this
machine directly; tell me when it is done.

## Step 4 -- GCP facts for the bucket (read-only, creates nothing)

```powershell
gcloud config get-value project
gcloud run services list --format="table(metadata.name,region,spec.template.spec.serviceAccountName)"
gcloud storage buckets list --format="value(name)"
```

Send: the screenshot. The bucket gets created in a later step, with its
settings in one command.
