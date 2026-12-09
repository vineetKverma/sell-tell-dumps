# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 14 -- dev: hds-agent-infra, commit 4 (terraform test fix)

The CI build now passes checkov but fails `terraform test` in app_manifest:
a release file with both a service image and job images (the buckets
fixture) breaks `coalesce` on line 37. Fixed with `merge`; all 18
app_manifest runs pass locally on Terraform 1.9.8. In PowerShell on dev:

    cd C:\Developer\hds-agent-infra
    git switch feature/AIML-3195-app-buckets
    git pull
    Invoke-WebRequest "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/30b2b526a0baa76acbd415f031cc3110d0b8d1a1/infra-aiml3195/4/terraform/modules/app_manifest/main.tf" -OutFile terraform/modules/app_manifest/main.tf
    function fpx { param($f) $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $l1 = [Text.Encoding]::GetEncoding(28591); $n = $l1.GetBytes($l1.GetString($b).Replace("`r`n", "`n")); $h = [Security.Cryptography.SHA256]::Create().ComputeHash($n); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f }
    fpx terraform/modules/app_manifest/main.tf
    git diff --stat

It must print `4bdba38c1245`, and the diff must be 1 file, 3 insertions,
1 deletion. Then:

    git add -A
    git commit -m "[AIML-3195] fix(apps): read a release file that has both a service image and job images"
    git push

Then in the PR description, under the "Commit 3, checkov:" bullet, add:

    Commit 4, release files:
    - app_manifest read each release file with coalesce(yamldecode(...), {}), which fails when the file holds both a service image and job images (their values have different types). It now uses merge, which takes any shape and still turns an empty file into {}. Found by the new buckets fixture, the first with both; no real app has both today.

Send: the fpx line, `git diff --stat`, and the push output.

## Step 15 -- Bitbucket: the PR's build results (after commit 4)

The hds-agent-infra PR is open with Sainitheesh as reviewer. When the two
Cloud Build runs (`cb-agentops-infra-ci` and `cb-agentops-infra-np-pr-plan`)
have finished, send:

- the result of each run (and the log lines of a failed one),
- the plan comment(s) posted on the PR,
- the three Wiz IaC findings (click "Wiz IaC Scanner").

I'll then give you the plan and check summary to add to the PR description.
