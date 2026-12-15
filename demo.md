# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed); its steps come
back after AIML-3195.

Round 2 fixes are on the branch as 59af7f3 (924 passed, 1 xfailed on dev),
and all round 2 replies are posted. AIML-3559's hold is done on dev, not
committed (`feature/AIML-3559-version-holds`: 926 passed, hold check OK, v1
held, `check` unchanged); its PR goes up after AIML-3195 merges.

## Now -- AIML-3559 infra PR: open it and tell Sainitheesh

Done on dev: `feature/AIML-3559-reference-bucket-env` committed as 28c0ec9
(1 file, 4 insertions) and pushed; `tests/test_apps.py` passes.

Open the PR (the link the push printed:
https://bitbucket.org/fm_ebiz/hds-agent-infra/pull-requests/new?source=feature/AIML-3559-reference-bucket-env&t=1),
into master, reviewer Sainitheesh.

**Title**

> [AIML-3559] sell-n-tell: reference bucket setting for qa and prod

**Description**: the repo's template fills the box. Keep it, and change
only these two parts:

1. Under **What this PR changes**, replace the grey `<!-- ... -->` lines with:

> Adds SELLNTELL_REFERENCE_BUCKET under environments.qa.env and environments.prod.env in apps/sell-n-tell/app.yaml (hds-sellntell-reference-qa and hds-sellntell-reference-prod, the names app_manifest gives the reference bucket there). sell-n-tell does not start without the setting (AIML-3195), and only dev had it. qa and prod are stage: none, so nothing is created and both plans should show no changes; when either goes live it still needs its other settings, and v1 uploaded to its bucket before the first deploy.
> - **Jira:** AIML-3559
> - **Environment:** qa, prod (stage: none, no change today)
> - **Agents affected:** none (the sell-n-tell app only)

2. Under **Agent details**, delete the table and write:

> Not applicable: no agent added or changed.

Leave **Reviewer checklist** and **What happens after merge** as they are
(they are for the reviewer). Add Sainitheesh under Reviewers, then Create.

Then send Sainitheesh (Teams, with the PR link):

> Hi Sainitheesh, thanks! The agent-infra PR for AIML-3559 is up: <PR link>. It only adds SELLNTELL_REFERENCE_BUCKET for sell-n-tell's qa and prod in app.yaml (hds-sellntell-reference-qa and -prod, your platform's naming), so those environments can start once they go live; nothing changes today. The overwrite protection went into the sell-n-tell upload command instead of a bucket role (a hold on each version file), since the ML admins group has storage admin across np anyway. Whenever you have a moment, could you take a look? Thanks!

Send a screenshot of the PR (and its build when it finishes).

## Later (not now)

- Jira: unblock AIML-3338 and AIML-3403, with these comments.

AIML-3338:

> Unblocked: Jeremy answered Contact (everyone the note names), blank when nothing applies, an order before the visit (Recently Purchased) and the priority of positive outcomes on one topic.
> Next: starts after AIML-3195; two follow-ups with him (a quote plus a negative outcome, the Commercial outcome field) are needed before the key fix script runs.

AIML-3403:

> Unblocked: Jeremy answered U-01 (every contact the note names) and that a blank field is right when nothing applies.
> Next: runs after AIML-3338's key v1.7; his Commercial outcome answer is needed before the U-04 rule.

- Waiting on Suresh: his check of rounds 1 and 2 on the AIML-3195 PR (resolve
  each thread only after he says it is verified), and his answer on PRs into
  development getting no build.
- Waiting on Jeremy: the two follow-ups.
- AIML-3559's sell-n-tell branch: its PR goes up after AIML-3195 merges.
