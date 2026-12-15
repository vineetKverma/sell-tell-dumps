# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed) until Jeremy
replies; its steps come back then.

Round 2 fixes are on the branch as 59af7f3 (924 passed, 1 xfailed on dev),
and all four round 2 replies are posted.

## Step 28 -- fix reply 3 (cut off)

On the [Nit] thread (reference.py, `_switch`), edit the reply so it ends:

> ... set-version writes nothing, so its message is unchanged.

## Step 29 -- new infra story for the bucket's other environments and upload role

AIML-3446 is closed, so it takes no new scope. Nothing here blocks this PR:
Suresh marked both points non-blocking. But the work is real, it lives in
hds-agent-infra, and Sainitheesh owns that repo. Open one new story, tell
Sainitheesh about it, and mention it to Suresh (it answers his question, and
he decides its priority).

Story text:

**Title**

> Reference-data bucket: other environments and an upload role

**Description**

> sell-n-tell (AIML-3195) loads its reference data from a bucket at startup and does not start without it. AIML-3446 created the bucket for dev only.
>
> 1. Other environments. Each environment the image is promoted to needs, before its first deploy: its own reference bucket, `roles/storage.objectViewer` for the service's run account, and `SELLNTELL_REFERENCE_BUCKET` set on the service.
> 2. Upload role. Uploads today use the developer's own login through project roles, which can overwrite any version file. Proposed for an upload group on the bucket:
>    - `roles/storage.objectViewer`: the upload command lists and reads.
>    - `roles/storage.objectCreator`: creates new version files but cannot overwrite them, because overwriting needs `storage.objects.delete`.
>    - `roles/storage.objectUser` with the IAM condition `resource.name == "projects/_/buckets/<bucket>/objects/manifest.json"`: only the manifest can be replaced.
>
>    This matches the upload command: version files are created only if absent (generation 0), and only manifest.json is replaced, conditionally.

**Acceptance criteria**

> - Each target environment has its reference bucket, the run account's `roles/storage.objectViewer` on it, and `SELLNTELL_REFERENCE_BUCKET` set on its service.
> - An upload group exists with the three roles above on each bucket.
> - As the upload group, the upload and set-version commands succeed.
> - As the upload group, overwriting an existing version file (e.g. `catalog/v1/universal_fields.csv`) is refused with 403.
> - The run account still has read access only.

**Story points**

> 3

objectViewer is in the list because the upload command also lists and reads
the bucket, and objectCreator alone allows neither.

Skip the AIML-3446 comment drafted earlier: the new story replaces it.

Send the new story's number.

## Step 30 -- after Step 29: fix reply 4

On Suresh's general [Question - non-blocking] comment, edit the reply to
(put the new story's number in both places):

> 1. Raised as <NEW-TICKET> (AIML-3446 is closed), and README "Failing closed" says a deploy elsewhere waits on it. 2. Right: only the commands enforce it, and the README now says so. The bucket grants only the run account's objectViewer; uploads use the developer's own login through project roles. Your setup fits our code (create with generation 0, conditional replace of manifest.json only), with objectViewer added because upload lists the bucket; it's in <NEW-TICKET>.

Optional: in the PR description, change the tests line to "Tests: 924 passed,
1 xfailed on dev".

Send a screenshot of both edited replies.

## Next

Left: Suresh verifies rounds 1 and 2. Resolve each thread only after he says
it is verified. AIML-3116 steps come here after that.
