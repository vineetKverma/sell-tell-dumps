# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development. Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch until Jeremy replies; its steps come
back then.

## Step 1 -- Park AIML-3338 (commit on its branch, no push)

```powershell
cd C:\Developer\sellNtell\sell-n-tell
git switch feature/AIML-3338-answers-key-v17
git add app/extraction/extract.py evals/README.md tests/test_extraction.py
git commit -m "extract() prompt: the business's answers 3, 7 and 8"
git status -sb
```

Expect: the commit, then only `??` lines (evals/dataset/ and the
test_dataset_fix_* files stay untracked, as always).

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
