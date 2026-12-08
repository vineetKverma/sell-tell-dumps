# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 5 -- Teams: FYI to Suresh (if not sent yet; this replaces the earlier text)

> Hi Suresh, FYI on AIML-3195: the reference data gets its own bucket in prj-hds-np-data, not a folder in the eval bucket, so the app's service account never gets read access to the golden notes. Each file version goes in its own folder with a manifest naming the current ones. Sainitheesh asked that the bucket and its access go in through agent-infra, so I'll raise that PR there. Shout if you'd rather do it differently.

## Step 6b -- dev: the app side of hds-agent-infra

Same PowerShell window as Step 6 (it only reads):

    cd C:\Developer\hds-agent-infra
    $f = @(git ls-files apps/app.schema.json apps/mlops-dashboard terraform/modules/app_manifest terraform/environments/np terraform/environments/np-identity tests/test_apps.py)
    $f = $f | Sort-Object -Unique | Where-Object { $_ -notmatch '\.(png|jpg|lock)$' }
    $f.Count
    & C:\tmp\export-files-md.ps1 -Files $f -Out \\tsclient\C\tmp\infra\files2.md

Send: the count, and say when it's done.

Step 4 (reply to Sainitheesh) is sent; waiting on his answer.
