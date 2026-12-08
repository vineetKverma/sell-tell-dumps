# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 4 -- Teams: reply to Dharun (same group)

> Thanks Dharun, that helps. I'll post the exact variable name and the bucket when the PR is up. Will you add those to the deployment repo, or should I raise it there myself? Also, is sellntell-private-dev something I should update, or is it a personal test service?

Send: their reply.

## Step 5 -- Teams: FYI to Suresh

> Hi Suresh, FYI on AIML-3195: I'll put the reference data in its own bucket, sellntell-reference-np in prj-hds-np-data (us-central1), not a folder in the eval bucket, so the app's service account never gets read access to the golden notes. Each file version goes in its own folder with a manifest naming the current ones, and Terraform can take the bucket over in AIML-2655. Shout if you'd rather do it differently.
