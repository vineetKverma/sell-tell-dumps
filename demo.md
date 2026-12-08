# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 4 -- Teams: the dev Terraform (group with Dharun and Sainitheesh)

> Hi Dharun, Sainitheesh, I'm on AIML-3195, which moves extract()'s reference data (campaign list, field catalog, event types and disposition codes) into a Cloud Storage bucket the app reads at startup.
>
> Why I'm asking: from what I can see, sellntell-dev is deployed by Terraform (image pinned by digest, variables set there) and runs as sa-sellntell-dev-run. When the next image with this change goes out, the service needs one new variable (the bucket name) and that account needs read access to the bucket, or the app stops at startup, on purpose. I'd like that change to go in with the image bump, not after.
>
> 1. Which repo holds the sellntell-dev Terraform, and who applies it? Can I raise the change there, or should I hand it to you?
> 2. Is sellntell-private-dev (the hand-deployed one) something I should update too, or is it a personal test service?
>
> Thanks!

Send: their reply.

## Step 5 -- Teams: FYI to Suresh

> Hi Suresh, FYI on AIML-3195: I'll put the reference data in its own bucket, sellntell-reference-np in prj-hds-np-data (us-central1), not a folder in the eval bucket, so the app's service account never gets read access to the golden notes. Each file version goes in its own folder with a manifest naming the current ones, and Terraform can take the bucket over in AIML-2655. Shout if you'd rather do it differently.
