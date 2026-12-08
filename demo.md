# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development. Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 2 -- New branch from the latest development

```powershell
git switch development
git pull --ff-only
git switch -c feature/AIML-3195-reference-data
git log --oneline -3
git status -sb
```

## Step 3 -- Fingerprint every tracked file (so local is not stale)

Paths and 12-character hashes only; no file content.

```powershell
function fpx { param($f) $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $l1 = [Text.Encoding]::GetEncoding(28591); $n = $l1.GetBytes($l1.GetString($b).Replace("`r`n", "`n")); $h = [Security.Cryptography.SHA256]::Create().ComputeHash($n); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f }
git ls-files | ForEach-Object { fpx $_ } | Set-Content -Encoding ascii C:\tmp\dev_fp.txt
(Get-Content C:\tmp\dev_fp.txt).Count
```

Send: the screenshot of Steps 1-3, and the whole text of
`C:\tmp\dev_fp.txt` pasted into the chat.

## Step 4 -- GCP facts for the bucket (read-only, creates nothing)

```powershell
gcloud config get-value project
gcloud run services list --format="table(metadata.name,region,spec.template.spec.serviceAccountName)"
gcloud storage buckets list --format="value(name)"
```

Send: the screenshot. The bucket gets created in a later step, with its
settings in one command.
