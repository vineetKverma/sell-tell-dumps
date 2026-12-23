# Your steps

Dev clone: `C:\Developer\sellNtell\sell-n-tell`. Do the steps in order; each ends with
what to send back.

AIML-3195 is merged into master (Jira Done). The dev stash `aiml3559-hold`
holds the AIML-3559 hold work and the untracked `evals/dataset/`,
`tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it (do not drop or pop it).

## Waiting on -- AIML-3403 only (nothing blocks AIML-3338)

Suresh has the Salesforce field questions. If there is no reply yet, add:

> Should we go ahead on this, or check these with the Salesforce team first?

## Now -- AIML-3581 PR: Suresh's last comment, then the new ticket

Suresh approves after this one. Do A first, then B.

### A1 -- the right branch, dev's copy checked

```powershell
git switch feature/AIML-3581-manifest-kinds
git log --oneline -1
git status --short
uv run python -c "import hashlib; print(hashlib.sha256(open('app/extraction/reference.py','rb').read().replace(b'\r\n', b'\n')).hexdigest()[:12])"
```

Expect: the last commit is `d332c6b`; no ` M` files; `ae123444e04d`. If anything
differs, stop and send me a screenshot.

### A2 -- the file and the tests

```powershell
Invoke-WebRequest "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/8d6bbc0e6f1185fb2384ffed651af60bdd395cb2/sell-n-tell/app/extraction/reference.py" -OutFile app/extraction/reference.py -UseBasicParsing
uv run python -c "import hashlib; print(hashlib.sha256(open('app/extraction/reference.py','rb').read().replace(b'\r\n', b'\n')).hexdigest()[:12])"
git diff --stat
uv run pytest tests -q -p no:warnings | Select-Object -Last 3
uvx ruff@0.14.0 check app/extraction/reference.py tests/test_reference_data.py
```

Expect: `4e3657e69794`; 1 file, 2 insertions and 2 deletions; 951 passed, 1 xfailed,
and only the golden-wording test fails (it fails on master too, until AIML-3338
merges); `All checks passed!`. If anything differs, stop here.

### A3 -- commit and push

```powershell
git add app/extraction/reference.py
git commit -m "AIML-3581: the last two manifest annotations accept any value"
git push
git log --oneline -2
```

Expect: the new commit over `d332c6b`. Send a screenshot.

### A4 -- the reply (after the push)

**Comment:** "nit: Following up on the earlier annotation thread: load_reference(store, manifest: dict[str, str] | None) here and _names(...) ..."
**File:** `app/extraction/reference.py`
**Reply:**

> Fixed: load_reference and _names now take dict[str, Any], like the other manifest functions.

Do not resolve it; wait for Suresh. The PR description does not change.

### A5 -- Jira comment on AIML-3581

> Done: Suresh's last review comment fixed and pushed.
> Next: Suresh to approve, then merge.

### B -- the new ticket (Sainitheesh asked for one instead of reopening AIML-3559)

Create a story. Parent: AIML-2904 (as AIML-3581). Link it to AIML-3559 (relates to)
and to AIML-3581 (is blocked by).

Title:

```text
Reference data: upload puts a hold on every version file it writes
```

Description:

```text
The infra part of AIML-3559 is merged and that ticket is closed. The sell-n-tell part is not in master yet: today upload never overwrites a version file, but an account with write access still can by hand.
Change: upload puts a temporary hold on every version file it writes. Cloud Storage then refuses to overwrite or delete that file, for any account, until the hold is removed on purpose. manifest.json gets no hold, so upload and set-version can still move it.
It is built and checked on the dev bucket. Its PR goes up after AIML-3581 merges, as both change the same file.
```

Acceptance criteria:

```text
1. After an upload, every version file it wrote has a temporary hold; manifest.json has none.
2. Overwriting a held file is refused (403).
3. An upload retried after a lost response still puts the hold on the file.
4. upload and set-version still update manifest.json.
5. Tests cover the hold; the README says how to remove a hold to delete an old version on purpose.
```

Send me the ticket number. Leave AIML-3559 closed.

## Later (not now)

### Waiting and next

- AIML-3338: fix, description, reply and Jira posted; waiting for Suresh.
  Resolve each thread after Suresh says verified.
- AIML-3403, on hold until Andy replies (its dev work is in the stash
  `aiml3403-move`; keep it). Still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1) and one golden run.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow).
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- AIML-3581: after the push and the reply, Suresh approves; then merge. After the
  merge, the hold branch gets the new ticket's number, moves onto master and its PR
  is raised.
