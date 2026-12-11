# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

## Teams message to the team: the bucket line in app/.env

> Hi team, heads-up: once the AIML-3195 PR merges into development, the app won't start without the reference-data bucket. After you pull development, add this line to your `app/.env` (it's also in `.env.example`):
>
> `SELLNTELL_REFERENCE_BUCKET=hds-sellntell-reference-dev`
>
> Your own gcloud login needs read access to that bucket. Anyone with viewer or above on prj-hds-np-data already has it. If startup stops with "SELLNTELL_REFERENCE_BUCKET is not set", the line is missing. If it fails reading the bucket, send me the error. The agent eval needs the same line.

## Next

AIML-3195 is done on dev: infra merged, v1 in the bucket, the app starts on
it, the PR is open with Suresh, Jira and Teams posted, and the team told to
add the bucket line to app/.env. Left: Suresh's review of the PR. AIML-3116
steps come here next.
