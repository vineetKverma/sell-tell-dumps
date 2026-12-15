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

## Step 35 -- "0 builds": ask Suresh

Not ours alone: Suresh's own PR into development (#27) also has 0 builds and
the same two red checks, while the PR into master (#24) has a green build. So
builds seem to run only for PRs into master, and nothing builds a PR into
development. Checked on dev: prj-hds-np-data has no Cloud Build trigger, and its
recent builds belong to another team. Send Suresh (Teams):

> Hi Suresh, PRs into development (mine and your #27) never get a build, so "1+ build passed" can't pass; only PRs into master seem to. Should we merge into development without it, or is there a build to run? Thanks!

Send his answer.

## Step 36 -- AIML-3559: no infra PR needed now; the story is rewritten

Why no hds-agent-infra PR:

- Other environments: the platform from AIML-3446 already makes the bucket
  and the run account's read access for every environment that is live in
  the app's release file (dev and qa in np, stg and prod in prod).
  sell-n-tell has only `release.np.yaml`, so prod gets nothing until someone
  adds it. When an environment is added, the only extra is one
  `SELLNTELL_REFERENCE_BUCKET` line under it in app.yaml, plus a v1 upload.
- Upload role: a narrower bucket role takes nothing away from the ML admins
  group, which has storage admin on the whole np project. The protection goes
  in sell-n-tell's upload command instead: a temporary hold on each version
  file.

First, check which environments sell-n-tell has. In PowerShell on dev, in
hds-agent-infra, one line at a time:

```powershell
cd C:/Developer/hds-agent-infra
git switch master
git pull
Get-ChildItem apps/sell-n-tell
Select-String -Path apps/sell-n-tell/app.yaml -Pattern "^\s{2}(dev|qa|stg|prod):|SELLNTELL_REFERENCE_BUCKET"
Get-Content apps/sell-n-tell/release.np.yaml
```

Expected: app.yaml and release.np.yaml only (no release.prod.yaml); dev
(maybe qa) under environments, with the bucket line under dev. Send a
screenshot (the Select-String lines show no emails).

Then update AIML-3559 to:

**Title**

> Reference data: protect version files from overwrites, and the steps for other environments

**Description**

> Two follow-ups from the sell-n-tell PR review (AIML-3195).
>
> 1. Version files can be overwritten by hand. The upload command never overwrites a version, but anyone with write access can replace a file inside a vN folder; the sha256 in the startup log only shows it afterwards. A narrower bucket role can't prevent it: uploads come from the ML admins group, which has storage admin on the whole np project, and IAM only adds access. Instead, the upload command puts a temporary hold on every version file it writes. Cloud Storage then refuses to overwrite or delete a held file, for any account, until someone removes the hold on purpose. manifest.json gets no hold, so upload and set-version still move it. The v1 files already in the dev bucket get the hold once, by hand.
> 2. Other environments. hds-agent-infra (AIML-3446) already creates the bucket and the run account's read access for each environment that is live in the app's release file. sell-n-tell runs only in np today, so nothing changes there now. When an environment is added, app.yaml needs SELLNTELL_REFERENCE_BUCKET under it, and v1 is uploaded to its bucket before the first deploy; the README records this.

**Acceptance criteria**

> - The upload command writes every version file with a temporary hold, and manifest.json without one; unit tests check both.
> - On dev, after an upload, the new version files show the hold, overwriting one of them is refused, and set-version still moves the manifest.
> - The v1 files in the dev bucket carry the hold.
> - The README covers the hold, how to remove it on purpose, and the steps for a new environment.
> - The full test suite passes.

**Story points**

> 2

Then tell Sainitheesh (Teams):

> Thanks Sainitheesh! Looking closer, no agent-infra PR is needed for now: your platform already gives each live environment its bucket and grant, and sell-n-tell only runs in np. The overwrite protection will live in the sell-n-tell upload command (a hold on each version file) instead of a bucket role, since the ML admins group has storage admin across np anyway. I'll come back with a PR if a new environment needs the env line.

## Next

Left: Suresh verifies rounds 1 and 2 on the PR. Resolve each thread only
after he says it is verified. AIML-3116 steps come here after that.
