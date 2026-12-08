# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 5 -- Teams: FYI to Suresh (if not sent yet; this replaces the earlier text)

> Hi Suresh, FYI on AIML-3195: the reference data gets its own bucket in prj-hds-np-data, not a folder in the eval bucket, so the app's service account never gets read access to the golden notes. Each file version goes in its own folder with a manifest naming the current ones. Sainitheesh asked that the bucket and its access go in through agent-infra, so I'll raise that PR there. Shout if you'd rather do it differently.

## Step 6 -- dev: send me the sellntell parts of hds-agent-infra

In PowerShell on dev. It only reads; nothing in the repo changes.

    Set-ExecutionPolicy -Scope Process Bypass -Force
    if (-not (Test-Path C:\tmp\export-files-md.ps1)) { Invoke-WebRequest https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/9a6aa18f9399afc0e70a06dc020854f64d06912c/tools/export-files-md.ps1 -OutFile C:\tmp\export-files-md.ps1 }
    cd C:\Developer\hds-agent-infra
    git pull
    $f = @(git grep -l -i "sellntell") + @(git ls-files manifests terraform/modules/storage_bucket terraform/modules/agent_core terraform/modules/agent_manifest README.md)
    $f = $f | Sort-Object -Unique | Where-Object { $_ -notmatch '\.(png|jpg|lock)$' }
    $f.Count
    & C:\tmp\export-files-md.ps1 -Files $f -Out \\tsclient\C\tmp\infra\files.md

Send: the count it printed, and say when it's done (the file lands in
C:\tmp\infra\files.md on this machine).

Step 4 (reply to Sainitheesh) is sent; waiting on his answer.
