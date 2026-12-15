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

Done: the four lines are in, with the right indents. Left: the edit also
added a line of spaces at the end of the file (the diff shows 5 insertions,
the last `+` in red). In the hds-agent-infra terminal (press `q` first if git's
pager is still open), one line at a time:

```powershell
$p = "apps/sell-n-tell/app.yaml"
[IO.File]::WriteAllText($p, ([IO.File]::ReadAllText($p).TrimEnd() + "`r`n"))
git diff --stat
git --no-pager diff apps/sell-n-tell/app.yaml
```

Expected: `1 file changed, 4 insertions(+)`; the diff shows only the two
`env:` lines and the two bucket lines, with no red `+` at the end. If VS Code
asks to reload app.yaml, reload; don't save its copy over the fix. Send a
screenshot, then, one line at a time:

```powershell
python -m pytest tests -q
git add apps/sell-n-tell/app.yaml
git commit -m "[AIML-3559] sell-n-tell: reference bucket setting for qa and prod"
git push -u origin feature/AIML-3559-reference-bucket-env
```

Expected: the tests pass (if `python -m pytest` is not found, send it and
skip that line); the commit and the branch are pushed.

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
