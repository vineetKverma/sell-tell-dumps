# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed); its steps come
back after AIML-3195.

Round 2 fixes are on the branch as 59af7f3 (924 passed, 1 xfailed on dev),
and all round 2 replies are posted. AIML-3559's hold is done on dev, not
committed (`feature/AIML-3559-version-holds`: 926 passed, hold check OK, v1
held, `check` unchanged); its PR goes up after AIML-3195 merges.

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

## Step 37 -- dev, hds-agent-infra: the qa and prod setting

On `feature/AIML-3559-reference-bucket-env` (from master d0624e5). qa and prod
are `stage: none` with no `env` block; the schema allows `env` there, and a
`stage: none` environment creates nothing, so the plan does not change.

In VS Code, open `apps/sell-n-tell/app.yaml` and add two lines under qa and
two under prod, right after each `stage:` line, with the same indents as
dev's `env:` (4 spaces, then 6):

```yaml
  qa:
    hostname: qa-sellntell.agents.hdsupply.com
    stage: none
    env:
      SELLNTELL_REFERENCE_BUCKET: hds-sellntell-reference-qa
  prod:
    hostname: sellntell.agents.hdsupply.com
    stage: none               # needs a prod Agent Engine and auth.mode: entra
    env:
      SELLNTELL_REFERENCE_BUCKET: hds-sellntell-reference-prod
```

Save, then in the hds-agent-infra terminal, one line at a time:

```powershell
git diff --stat
git diff apps/sell-n-tell/app.yaml
python -m pytest tests -q
git add apps/sell-n-tell/app.yaml
git commit -m "[AIML-3559] sell-n-tell: reference bucket setting for qa and prod"
git push -u origin feature/AIML-3559-reference-bucket-env
```

Expected: 1 file changed, 4 insertions(+); the diff shows only the four
lines above; the tests pass (if `python -m pytest` is not found, send it and
skip that line); the branch is pushed.

Then open the PR into master (Bitbucket, hds-agent-infra), reviewer
Sainitheesh.

**Title**

> [AIML-3559] sell-n-tell: reference bucket setting for qa and prod

**Description**

> **What:** `SELLNTELL_REFERENCE_BUCKET` under `environments.qa.env` and `environments.prod.env` in `apps/sell-n-tell/app.yaml`: `hds-sellntell-reference-qa` and `hds-sellntell-reference-prod`, the names app_manifest gives the reference bucket in those environments.
>
> **Why:** sell-n-tell does not start without this setting (AIML-3195). The platform creates each environment's reference bucket and read access when the environment goes live, but the setting is per environment, and only dev had it.
>
> **Effect:** none today. qa and prod are `stage: none`, so nothing is created and the plan does not change. When either goes live it still needs its other settings (project and Agent Engine; prod also Entra auth), and v1 uploaded to its bucket before the first deploy.
>
> **Checks:** schema tests pass locally; terraform tests and checkov run in CI.

Then send Sainitheesh (Teams, with the PR link):

> Hi Sainitheesh, thanks! The agent-infra PR for AIML-3559 is up: <PR link>. It only adds SELLNTELL_REFERENCE_BUCKET for sell-n-tell's qa and prod in app.yaml (hds-sellntell-reference-qa and -prod, your platform's naming), so those environments can start once they go live; nothing changes today. The overwrite protection went into the sell-n-tell upload command instead of a bucket role (a hold on each version file), since the ML admins group has storage admin across np anyway. Whenever you have a moment, could you take a look? Thanks!

Send screenshots of the terminal and the PR.

## Next

Waiting on:

- Suresh: his check of rounds 1 and 2 on the PR (resolve each thread only
  after he says it is verified), and his answer on PRs into development
  getting no build.
- Jeremy: the two follow-ups (a quote plus a negative outcome; the
  Commercial outcome field).

AIML-3116 steps come here after AIML-3195 merges.
