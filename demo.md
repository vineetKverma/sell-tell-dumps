# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Step 12 -- Teams: Sainitheesh, the checkov failure on the infra PR

> Hi Sainitheesh, the CI build on the infra PR fails at checkov on one finding: CKV_GCP_62 (bucket access logging) on the new app bucket. The agent buckets carry the same check in the baseline. You asked for no skips and no baseline edits, so how would you like it cleared? Options: (a) an inline `checkov:skip=CKV_GCP_62:<reason>` on the bucket resource, which .checkov.yaml allows; (b) access logging to an existing log bucket, if there is one I should use. I'd go with (a) unless you prefer (b).

Send: his reply.

## Step 13 -- Jira: a ticket to track the hds-agent-infra PR

Child of AIML-2904. Story points 2, assignee you, link "blocks" AIML-3195,
and add the hds-agent-infra PR URL as a web link (its commits carry
AIML-3195, so Bitbucket won't link it to this ticket).

Summary:

    Platform: per-environment Cloud Storage buckets for apps in hds-agent-infra

Description:

    Apps in hds-agent-infra can declare BigQuery datasets in app.yaml but not Cloud Storage buckets. AIML-3195 needs a bucket for sell-n-tell's reference data, and the infra team asked for it to go in as a platform change in hds-agent-infra, done by us.

    Scope:
    - app.yaml gets a buckets section, mirroring datasets: one bucket per live environment (hds-<app>-<key>-<env>), bucket-level read or read/write grants only, uniform access, public access prevention, versioning on, never force-deleted.
    - sell-n-tell declares hds-sellntell-reference-dev, read-only for its dev runtime account, and gets SELLNTELL_REFERENCE_BUCKET in dev.

    Acceptance criteria:
    - hds-agent-infra PR approved and merged, CI green.
    - np plan: identity and access no change; workload adds the bucket and its grant and updates the sellntell-dev service; prod no change.
    - After apply, the bucket exists in prj-hds-np-data and sa-sellntell-dev-run can read it.
    - Existing agent buckets unchanged.

Send: the new ticket's key.

## Step 14 -- Bitbucket: the PR's build results

The hds-agent-infra PR is open with Sainitheesh as reviewer. When the two
Cloud Build runs (`cb-agentops-infra-ci` and `cb-agentops-infra-np-pr-plan`)
have finished, send:

- the result of each run (and the log lines of a failed one),
- the plan comment(s) posted on the PR,
- the three Wiz IaC findings (click "Wiz IaC Scanner").

I'll then give you the plan and check summary to add to the PR description.
