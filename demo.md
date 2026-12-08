# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 5 -- Teams: FYI to Suresh (if not sent yet; this replaces the earlier text)

> Hi Suresh, FYI on AIML-3195: the reference data gets its own bucket in prj-hds-np-data, not a folder in the eval bucket, so the app's service account never gets read access to the golden notes. Each file version goes in its own folder with a manifest naming the current ones. Sainitheesh asked that the bucket and its access go in through agent-infra, so I'll raise that PR there. Shout if you'd rather do it differently.

## Step 10 -- dev: hds-agent-infra, commit 1 (the platform change)

In PowerShell on dev:

    cd C:\Developer\hds-agent-infra
    git switch master
    git pull
    git switch -c feature/AIML-3195-app-buckets
    $base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/02963d47296b41ec7c2e42e239d7871537b73992/infra-aiml3195/1"
    $files = @(
      "apps/app.schema.json",
      "docs/runbooks/app-jobs.md",
      "terraform/environments/np/main.tf",
      "terraform/modules/app_manifest/main.tf",
      "terraform/modules/app_manifest/tests/app_manifest.tftest.hcl",
      "terraform/modules/app_manifest/tests/fixtures/bucket_bad_principal/demo/app.yaml",
      "terraform/modules/app_manifest/tests/fixtures/bucket_bad_principal/demo/release.np.yaml",
      "terraform/modules/app_manifest/tests/fixtures/buckets/demo/app.yaml",
      "terraform/modules/app_manifest/tests/fixtures/buckets/demo/release.np.yaml",
      "terraform/modules/app_workload/main.tf",
      "terraform/modules/app_workload/tests/app_workload.tftest.hcl",
      "tests/test_apps.py"
    )
    foreach ($f in $files) { New-Item -ItemType Directory -Force (Split-Path $f) | Out-Null; Invoke-WebRequest "$base/$f" -OutFile $f }

Then one hand edit in VS Code, in `terraform/environments/prod/main.tf`
(the same wiring as np). In the `module "app_workloads"` block, under the
line that starts with `datasets`, add (lined up with the `=` above it):

    buckets                = { for key, b in module.apps.buckets : key => b if b.app_id == each.key }

and, if that file's `output "apps"` has a `jobs       = m.jobs` line, add
under it:

    buckets    = m.buckets

Check and commit:

    function fpx { param($f) $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $l1 = [Text.Encoding]::GetEncoding(28591); $n = $l1.GetBytes($l1.GetString($b).Replace("`r`n", "`n")); $h = [Security.Cryptography.SHA256]::Create().ComputeHash($n); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f }
    foreach ($f in $files) { fpx $f }
    git diff --stat
    git diff terraform/environments/prod/main.tf
    git add -A
    git commit -m "[AIML-3195] feat(apps): per-environment buckets in app.yaml with bucket-level grants"

The fingerprints must be:

    3e6b0157fcf3 apps/app.schema.json
    d1b04edf7bbb docs/runbooks/app-jobs.md
    67e90460934b terraform/environments/np/main.tf
    97f5a761e14d terraform/modules/app_manifest/main.tf
    1824570c4fa4 terraform/modules/app_manifest/tests/app_manifest.tftest.hcl
    7cdb38695bf9 terraform/modules/app_manifest/tests/fixtures/bucket_bad_principal/demo/app.yaml
    ea962b5f9bc7 terraform/modules/app_manifest/tests/fixtures/bucket_bad_principal/demo/release.np.yaml
    598ddc1e163d terraform/modules/app_manifest/tests/fixtures/buckets/demo/app.yaml
    9cb8ada7f973 terraform/modules/app_manifest/tests/fixtures/buckets/demo/release.np.yaml
    4183eb5f44a1 terraform/modules/app_workload/main.tf
    1bcbb823e650 terraform/modules/app_workload/tests/app_workload.tftest.hcl
    ce919e577f85 tests/test_apps.py

## Step 11 -- dev: hds-agent-infra, commit 2 (sell-n-tell uses it)

    Invoke-WebRequest "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/02963d47296b41ec7c2e42e239d7871537b73992/infra-aiml3195/2/terraform/modules/app_manifest/tests/app_manifest.tftest.hcl" -OutFile terraform/modules/app_manifest/tests/app_manifest.tftest.hcl
    fpx terraform/modules/app_manifest/tests/app_manifest.tftest.hcl

It must print `3f71f0400c12`. Then two hand edits in
`apps/sell-n-tell/app.yaml`:

1. Above the line `auth:`, add (with a blank line after it):

        # extract()'s reference data (campaign list, field catalog, event types, disposition codes), read
        # at startup (AIML-3195): hds-sellntell-reference-<env>, read-only for the service.
        buckets:
          reference:
            access:
              - {principal: service, role: roles/storage.objectViewer}

2. Under `environments:` / `dev:` / `env:`, after the
   `VERTEX_AI_AGENT_ENGINE_LOCATION: us-central1` line, add (same indent):

        SELLNTELL_REFERENCE_BUCKET: hds-sellntell-reference-dev

Then:

    git diff apps/sell-n-tell/app.yaml
    git add -A
    git commit -m "[AIML-3195] feat(sell-n-tell): reference data bucket and its variable for dev"
    git log --oneline -3
    git push -u origin feature/AIML-3195-app-buckets

Don't open the PR yet; I'll write its description.

Send: the fingerprint output, `git diff --stat`, both `git diff` outputs
(prod/main.tf and app.yaml), and the `git log` lines.
