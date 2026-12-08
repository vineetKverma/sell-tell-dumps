# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 4 -- Teams: reply to Sainitheesh (same group)

> Agreed, thanks Sainitheesh, and thanks for the load balancer FYI. So the order is: (1) my hds-agent-infra PR for np with the bucket and read access for sa-sellntell-dev-run, (2) the sellNtell PR, (3) you add the new image digest to the sellntell module. Two things I'd like to put in the first PR too: the new variable on sellntell-dev (the current image just ignores it, so the image bump needs nothing more), and upload access on the bucket for whoever loads the reference files, since the files must be in the bucket before the new image starts. Does that work?

Send: their reply.

## Step 5 -- Teams: FYI to Suresh (if not sent yet; this replaces the earlier text)

> Hi Suresh, FYI on AIML-3195: the reference data gets its own bucket in prj-hds-np-data, not a folder in the eval bucket, so the app's service account never gets read access to the golden notes. Each file version goes in its own folder with a manifest naming the current ones. Sainitheesh asked that the bucket and its access go in through agent-infra, so I'll raise that PR there. Shout if you'd rather do it differently.

## Step 6 -- dev: how hds-agent-infra sets up sellntell

Clone hds-agent-infra (branch master, not development: its README says all
changes go to master) in a folder outside sellNtell, then from inside it:

    git log --oneline -1
    git grep -n -i "sellntell" -- manifests apps terraform
    Get-ChildItem apps -Directory | Select-Object Name
    Get-ChildItem terraform/modules/storage_bucket, terraform/modules/agent_core -File | Select-Object Name

Send: that output (file names and lines; leave out anything that looks like
a secret or key).
