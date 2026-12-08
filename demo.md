# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 4 -- Teams: reply to Sainitheesh (same group)

> Sounds good, Sainitheesh. I'll raise a PR in agent-infra for the dev environment: the new bucket, read access on it for sa-sellntell-dev-run, and the new variable on the service, and keep the app work in sellNtell. Could you make sure I have access to agent-infra, and tell me which branch PRs go to? I'll tag you both on it.

Send: their reply (access, branch).

## Step 5 -- Teams: FYI to Suresh (if not sent yet; this replaces the earlier text)

> Hi Suresh, FYI on AIML-3195: the reference data gets its own bucket in prj-hds-np-data, not a folder in the eval bucket, so the app's service account never gets read access to the golden notes. Each file version goes in its own folder with a manifest naming the current ones. Sainitheesh asked that the bucket and its access go in through agent-infra, so I'll raise that PR there. Shout if you'd rather do it differently.

## Step 6 -- dev: how agent-infra sets up sellntell

Once you have access, clone agent-infra in a folder outside sellNtell, then
from inside it:

    git branch -a
    git grep -n -i -e "sellntell" -e "sa-sellntell-dev-run" -- "*.tf" "*.tfvars"
    git grep -n -l -e "google_storage_bucket" -- "*.tf"

Send: that output (file names and lines; leave out anything that looks like
a secret or key).
