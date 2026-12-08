# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 5 -- Teams: FYI to Suresh (if not sent yet; this replaces the earlier text)

> Hi Suresh, FYI on AIML-3195: the reference data gets its own bucket in prj-hds-np-data, not a folder in the eval bucket, so the app's service account never gets read access to the golden notes. Each file version goes in its own folder with a manifest naming the current ones. Sainitheesh asked that the bucket and its access go in through agent-infra, so I'll raise that PR there. Shout if you'd rather do it differently.

## Step 8 -- Teams: reply to Sainitheesh (same group)

> Thanks Sainitheesh, clear, I'll follow all eight points and the order. On the files: six small files that extract() reads at startup, none with customer notes:
> - campaigns/v1/campaign_topics.csv (the Campaign Topics export: titles, descriptions, industry)
> - catalog/v1/universal_fields.csv and vertical_fields.csv (the must-capture field definitions)
> - event_types/v1/event_types.yaml (Meeting / On-site visit / Phone Call, and the rule for choosing one)
> - dispositions/v1/dispositions.yaml (the outcome codes)
> - manifest.json (which version of each the app uses)
>
> They aren't copied by hand: a command in the sell-n-tell repo checks each file and uploads it as a new numbered version, never overwriting an old one, so a new quarter's campaign list is just the next version.

Send: their reply, if any.

## Step 9 -- dev: the rest of what the platform change touches

Same PowerShell window as before (it only reads):

    cd C:\Developer\hds-agent-infra
    git pull
    $f = @(git ls-files terraform/modules/app_workload docs/runbooks Makefile scripts/ci .checkov.yaml .checkov.baseline .tflint.hcl apps/sell-n-tell)
    $f += @(git grep -l -i "datasets" -- docs terraform/modules tests scripts)
    $f = $f | Sort-Object -Unique | Where-Object { $_ -notmatch '\.(png|jpg|lock)$' }
    $f.Count
    & C:\tmp\export-files-md.ps1 -Files $f -Out \\tsclient\C\tmp\infra\files3.md
    Get-Command terraform, tflint, checkov -ErrorAction SilentlyContinue | Select-Object Name, Version

Send: the count, the last command's output (which tools dev has), and say
when it's done.
