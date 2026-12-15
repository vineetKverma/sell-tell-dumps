# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Next

Round 2 fixes are on the branch as 59af7f3 (924 passed, 1 xfailed on dev).
All round 2 replies are posted. The bucket's other environments and the upload
role are in AIML-3559 (backlog, 3 points), under AIML-2904.

Open, if not done yet: tell Sainitheesh about AIML-3559 (the work is in
hds-agent-infra), and mention it to Suresh. Message:

> Hi Sainitheesh, I've opened AIML-3559 for the reference-data bucket: each environment sell-n-tell is promoted to needs its own bucket, the run account's read access and SELLNTELL_REFERENCE_BUCKET before its first deploy, and an upload role that cannot overwrite version files. It came out of Suresh's review of the sell-n-tell PR, and it doesn't block that PR. Can you pick it up, or tell me who should?

Left: Suresh verifies rounds 1 and 2. Resolve each thread only after he says
it is verified. AIML-3116 steps come here after that.
