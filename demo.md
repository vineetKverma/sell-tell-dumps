# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 12 -- Teams: Bobby, add AIML-3446 to the sprint

> Hi Bobby, could you add AIML-3446 to the current sprint? It's the hds-agent-infra change that creates the Cloud Storage bucket AIML-3195 needs; the PR is up and with Sainitheesh for review. Thanks!

## Step 12b -- Jira: comment on AIML-3195

> Loaders done: reference data is read from a versioned bucket at startup, with the version ids on every result. Blocked by AIML-3446 (the bucket in hds-agent-infra, PR in review); next, once it merges: upload v1 of the files and raise the sell-n-tell PR.

## Step 12c -- Jira: comment on AIML-3446

> hds-agent-infra PR raised (two commits: buckets for apps, and sell-n-tell's reference bucket for dev); the plan build passes, CI fails only at checkov on bucket access logging. Next: fix it the way Sainitheesh picks, re-run the builds, then review and merge.

## Step 13 -- Jira: finish AIML-3446

AIML-3446 is created. Two things left on it, if not done yet: link it
"blocks" AIML-3195, and add the hds-agent-infra PR URL as a web link.

## Step 14 -- dev: hds-agent-infra, commit 3 (the checkov fix)

Sainitheesh picked option (a). In PowerShell on dev:

    cd C:\Developer\hds-agent-infra
    git switch feature/AIML-3195-app-buckets
    git pull
    Invoke-WebRequest "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/23f119319bac688c760da82cf80a22475ee0b7fa/infra-aiml3195/3/terraform/modules/app_workload/main.tf" -OutFile terraform/modules/app_workload/main.tf
    function fpx { param($f) $b = [IO.File]::ReadAllBytes((Resolve-Path $f).Path); $l1 = [Text.Encoding]::GetEncoding(28591); $n = $l1.GetBytes($l1.GetString($b).Replace("`r`n", "`n")); $h = [Security.Cryptography.SHA256]::Create().ComputeHash($n); (($h | ForEach-Object { $_.ToString('x2') }) -join '').Substring(0, 12) + ' ' + $f }
    fpx terraform/modules/app_workload/main.tf
    git diff --stat

It must print `a81eda65a5d9`, and the diff must be 1 file, 1 insertion
(the `#checkov:skip=CKV_GCP_62:...` line in the bucket resource). Then:

    git add -A
    git commit -m "[AIML-3195] fix(apps): skip the bucket access-logging check, with the reason"
    git push

Then in the PR description, replace the checkov note with:

    checkov: the new bucket has an inline checkov:skip=CKV_GCP_62 (access logging) with its reason, agreed with Sainitheesh; the baseline is not edited.

And reply to Sainitheesh in Teams:

> Thanks, pushed the inline skip with its reason; the builds are re-running on the PR.

Send: the fpx line, `git diff --stat`, and the push output.

## Step 15 -- Bitbucket: the PR's build results (after commit 3)

The hds-agent-infra PR is open with Sainitheesh as reviewer. When the two
Cloud Build runs (`cb-agentops-infra-ci` and `cb-agentops-infra-np-pr-plan`)
have finished, send:

- the result of each run (and the log lines of a failed one),
- the plan comment(s) posted on the PR,
- the three Wiz IaC findings (click "Wiz IaC Scanner").

I'll then give you the plan and check summary to add to the PR description.
