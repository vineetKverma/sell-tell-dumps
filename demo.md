# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed); its steps come
back after AIML-3195.

Round 2 fixes are on the branch as 59af7f3 (924 passed, 1 xfailed on dev),
and all round 2 replies are posted. The bucket's other environments and the
upload role are in AIML-3559 (backlog, 3 points); Sainitheesh has the message.
Suresh has his answer about Jeremy's chat.

## Step 34 -- Jira: unblock AIML-3338 and AIML-3403, with a comment each

Unblocking is right now: most answers are in, and the work can start (after
AIML-3195). The two open answers are needed only for AIML-3338's key fix
script and AIML-3403's U-04 rule, both late in each story.

AIML-3338:

> Unblocked: Jeremy answered Contact (everyone the note names), blank when nothing applies, an order before the visit (Recently Purchased) and the priority of positive outcomes on one topic.
> Next: starts after AIML-3195; two follow-ups with him (a quote plus a negative outcome, the Commercial outcome field) are needed before the key fix script runs.

AIML-3403:

> Unblocked: Jeremy answered U-01 (every contact the note names) and that a blank field is right when nothing applies.
> Next: runs after AIML-3338's key v1.7; his Commercial outcome answer is needed before the U-04 rule.

## Step 35 -- "0 builds": asked Suresh

Sent: whether PRs into development merge without a build (his #27 has none
either), or there is a build to run. Send his answer when it comes.

## Step 36 -- AIML-3559: a small infra PR after all, plus the hold

Checked on dev (hds-agent-infra master d0624e5): sell-n-tell's app.yaml has
three environments, dev, qa and prod, but only dev is live (the one image in
release.np.yaml). Only dev has `SELLNTELL_REFERENCE_BUCKET`. When qa or prod
gets an image, the platform makes its bucket and grant, but the app would
not start there, because the setting is missing. So the infra PR adds the
setting to qa and prod now (hds-sellntell-reference-qa and
hds-sellntell-reference-prod, the platform's naming). It changes nothing
live until those environments get an image.

First, show the environment block, so the edit matches its layout (one line
at a time):

```powershell
git switch -c feature/AIML-3559-reference-bucket-env
$lines = Get-Content apps/sell-n-tell/app.yaml
$lines[75..($lines.Count-1)]
```

Expected: the new branch, then app.yaml from line 76 to the end (dev, qa,
prod and their settings). Send a screenshot. Don't edit yet.

Then update AIML-3559 to:

**Title**

> Reference data: the bucket setting for qa and prod, and version files protected from overwrites

**Description**

> Two follow-ups from the sell-n-tell PR review (AIML-3195).
>
> 1. qa and prod. hds-agent-infra (AIML-3446) already creates the reference bucket and the run account's read access for each environment that is live in the app's release file, but the app also needs SELLNTELL_REFERENCE_BUCKET, which only dev has. sell-n-tell's app.yaml lists qa and prod, which are not live yet; without the setting they would not start when they get an image. An hds-agent-infra PR adds it to both now (hds-sellntell-reference-qa, hds-sellntell-reference-prod). Nothing live changes. v1 is uploaded to each bucket before its first deploy.
> 2. Overwrites. The upload command never overwrites a version, but anyone with write access can replace a file inside a vN folder, and the sha256 in the startup log only shows it afterwards. A narrower bucket role can't prevent it: uploads come from the ML admins group, which has storage admin on the whole np project, and IAM only adds access. Instead, the upload command puts a temporary hold on every version file it writes. Cloud Storage then refuses to overwrite or delete a held file, for any account, until someone removes the hold on purpose. manifest.json gets no hold, so upload and set-version still move it. The v1 files already in the dev bucket get the hold once, by hand.

**Acceptance criteria**

> - app.yaml sets SELLNTELL_REFERENCE_BUCKET for qa and prod; the infra checks pass and the plan shows no change to live resources.
> - The upload command writes every version file with a temporary hold, and manifest.json without one; unit tests check both.
> - On dev, after an upload, the new version files show the hold, overwriting one of them is refused, and set-version still moves the manifest.
> - The v1 files in the dev bucket carry the hold.
> - The README covers the hold, how to remove it on purpose, and the upload before a new environment's first deploy.
> - The full test suite passes.

**Story points**

> 3

Hold the Sainitheesh message from before; he gets one when the PR is up.

## Next

Left: Suresh verifies rounds 1 and 2 on the PR. Resolve each thread only
after he says it is verified. AIML-3116 steps come here after that.
