# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`. Do the steps in order; each
ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed); its steps come
back after AIML-3195.

The AIML-3195 PR is at abb3467 (rounds 1-3 replied; round 4 open). The dev stash
`aiml3559-hold` holds the AIML-3559 hold work and the untracked
`evals/dataset/`, `tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it.

## Now -- AIML-3195 review round 4 (1 comment)

Fix in poc commit f2833af: a manifest write that failed with a 5xx, 408, 429
or RetryError now says it "may not have been updated (run check ...)"; 403 and
expired credentials keep the firm wording. A 412 on a write of our own that
already landed (same manifest, same file bytes) is no longer reported as a
conflict. Local: 1063 passed, 1 xfailed; ruff clean.

### 1. Download the two files, check fingerprints

In C:\Developer\sellNtell\sell-n-tell (on feature/AIML-3195-reference-data):

```powershell
git status --short
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/f2833afa8fc70ccb982db6e3f45b9527ce1aadbe/sell-n-tell"
foreach ($f in "app/extraction/reference.py", "tests/test_reference_data.py") {
  Invoke-WebRequest "$base/$f" -OutFile $f
}
function fp { uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" @args }
fp app/extraction/reference.py tests/test_reference_data.py
```

Expect: the first status is empty; then

```
42d53a2801a8 app/extraction/reference.py
da97efe9bf27 tests/test_reference_data.py
```

### 2. Tests, ruff, check, diff

```powershell
uv run pytest tests -q
uvx ruff@0.14.0 check app/extraction/reference.py tests/test_reference_data.py
uv run python -m app.extraction.reference check --store gs://hds-sellntell-reference-dev
git diff --stat
```

Expect: 927 passed, 1 xfailed (7 new); All checks passed!; `check` shows the
same four sha256; the diff covers 2 files. Send a screenshot.

### 3. Commit and push

```powershell
git add app/extraction/reference.py tests/test_reference_data.py
git commit -m "A manifest write that may have landed says so; a retried write of our own is not a conflict"
git push
```

### 4. Reply (after the push)

> Fixed: 5xx, 429 and RetryError now say "may not have been updated (run check ...)"; 403 and credentials stay firm. A 412 on our own landed write is now checked (same manifest, same file bytes) and not reported as a conflict. Tests cover each.

### 5. Then: Jira, unblock AIML-3338 and AIML-3403

Move each out of Blocked and add the comment.

AIML-3338:

> Unblocked: Jeremy answered Contact (everyone the note names), blank when nothing applies, an order before the visit (Recently Purchased) and the priority of positive outcomes on one topic.
> Next: starts after AIML-3195; two follow-ups with him (a quote plus a negative outcome, the Commercial outcome field) are needed before the key fix script runs.

AIML-3403:

> Unblocked: Jeremy answered U-01 (every contact the note names) and that a blank field is right when nothing applies.
> Next: runs after AIML-3338's key v1.7; his Commercial outcome answer is needed before the U-04 rule.

## Later (not now)

- Rebuild AIML-3559's sell-n-tell branch on top of round 3 (new files will
  come from poc; the stash `aiml3559-hold` also holds the untracked dataset
  files, so restore those from it, do not drop it). The rebuilt create must
  also set the hold when a retried write turns out to be ours (D-147).
- Waiting on Suresh: his "verified" on rounds 1-4 on the AIML-3195 PR (resolve each
  thread only after he says it is verified), and his answer on PRs into
  development getting no build.
- Waiting on Jeremy: the two follow-ups.
- Waiting on Sainitheesh: approval of the AIML-3559 infra PR.
