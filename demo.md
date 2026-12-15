# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed); its steps come
back after AIML-3195.

Round 2 fixes are on the branch as 59af7f3 (924 passed, 1 xfailed on dev),
and all round 2 replies are posted.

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

## Step 35 -- AIML-3559: the story (final)

Update AIML-3559 to this.

**Title**

> Reference data: the bucket setting for qa and prod, and version files protected from overwrites

**Description**

> Two follow-ups from the sell-n-tell PR review (AIML-3195).
>
> 1. qa and prod. hds-agent-infra (AIML-3446) already creates the reference bucket and the run account's read access for each environment that is live in the app's release file, but the app also needs SELLNTELL_REFERENCE_BUCKET, which only dev has. sell-n-tell's app.yaml lists qa and prod, which are not live yet; without the setting they would not start when they get an image. An hds-agent-infra PR adds it to both now (hds-sellntell-reference-qa, hds-sellntell-reference-prod). Nothing live changes. v1 is uploaded to each bucket before its first deploy.
> 2. Overwrites. The upload command never overwrites a version, but anyone with write access can replace a file inside a vN folder, and the sha256 in the startup log only shows it afterwards. A narrower bucket role can't prevent it: uploads come from the ML admins group, which has storage admin on the whole np project, and IAM only adds access. Instead, the upload command puts a temporary hold on every version file it writes. Cloud Storage then refuses to overwrite or delete a held file, for any account, until someone removes the hold on purpose. manifest.json gets no hold, so upload and set-version still move it. The v1 files already in the dev bucket get the hold once, by hand.

**Acceptance criteria**

> - app.yaml sets SELLNTELL_REFERENCE_BUCKET for qa and prod; the infra checks pass and the plan shows no change to live resources.
> - The upload command writes every version file with a temporary hold, and manifest.json without one; unit tests check both, and that a hold that can't be set stops the upload.
> - On dev, a file written the way upload writes it carries the hold, and overwriting it is refused.
> - The v1 files in the dev bucket carry the hold.
> - The README covers the hold, how to remove it on purpose, and the upload before a new environment's first deploy.
> - The full test suite passes.

**Story points**

> 3

## Step 36 -- dev, sell-n-tell: the hold on v1 (do not commit yet)

Done on dev, on `feature/AIML-3559-version-holds`: 3 files changed (55+,
10-), 926 passed and 1 xfailed, ruff clean, and the hold check on the bucket
said `HOLD CHECK OK` (hold set, overwrite refused with 403, scratch file
removed). Left: the hold on v1, which was written before this change. In the
sell-n-tell terminal, one line at a time:

```powershell
gcloud storage objects update "gs://hds-sellntell-reference-dev/campaigns/**" "gs://hds-sellntell-reference-dev/catalog/**" "gs://hds-sellntell-reference-dev/event_types/**" "gs://hds-sellntell-reference-dev/dispositions/**" --temporary-hold
gcloud storage objects describe gs://hds-sellntell-reference-dev/catalog/v1/universal_fields.csv | Select-String hold
uv run python -m app.extraction.reference check --store gs://hds-sellntell-reference-dev
```

Expected: 5 objects updated; `temporary_hold: true`; `check` as before (same
sha256 values). Send a screenshot.

## Step 37 -- dev, hds-agent-infra: the qa and prod setting

```powershell
cd C:/Developer/hds-agent-infra
git switch -c feature/AIML-3559-reference-bucket-env
$lines = Get-Content apps/sell-n-tell/app.yaml
$lines[75..($lines.Count-1)]
```

Send a screenshot (line 76 to the end: dev, qa, prod and their settings).
The exact edit, the checks and the PR text come next, from that layout.

When the infra PR is up, send Sainitheesh (Teams, put the PR link in):

> Hi Sainitheesh, thanks! The agent-infra PR for AIML-3559 is up: <PR link>. It only adds SELLNTELL_REFERENCE_BUCKET for sell-n-tell's qa and prod in app.yaml (hds-sellntell-reference-qa and -prod, your platform's naming), so those environments can start once they get an image; nothing live changes. The overwrite protection went into the sell-n-tell upload command instead of a bucket role (a hold on each version file), since the ML admins group has storage admin across np anyway. Whenever you have a moment, could you take a look? Thanks!

## Next

Waiting on:

- Suresh: his check of rounds 1 and 2 on the PR (resolve each thread only
  after he says it is verified), and his answer on PRs into development
  getting no build.
- Jeremy: the two follow-ups (a quote plus a negative outcome; the
  Commercial outcome field).

AIML-3116 steps come here after AIML-3195 merges.
