# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 4 -- Teams: wait for Dharun's answer on the rename

Dharun is answering Sainitheesh. Only if it stays unclear, send:

> In case it helps: in the console today both services exist. sellntell-dev was last changed by the Terraform account (agentops-tf-apply); sellntell-private-dev was deployed by hand recently. Both run as sa-sellntell-dev-run.

Send: Dharun's reply.

## Step 4b -- dev: find sellntell in the agent-infra repo

In a folder outside sellNtell, clone agent-infra (same Bitbucket as
sellNtell), then:

    git grep -n -i "sellntell" -- "*.tf" "*.tfvars"

Send: that output (file names and lines only, no values that look like secrets).

## Step 5 -- Teams: FYI to Suresh

> Hi Suresh, FYI on AIML-3195: I'll put the reference data in its own bucket, sellntell-reference-np in prj-hds-np-data (us-central1), not a folder in the eval bucket, so the app's service account never gets read access to the golden notes. Each file version goes in its own folder with a manifest naming the current ones, and Terraform can take the bucket over in AIML-2655. Shout if you'd rather do it differently.
