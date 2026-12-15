# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`. Do the steps in order; each
ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed); its steps come
back after AIML-3195.

Rounds 1 and 2 are replied. AIML-3559's hold work sits uncommitted on dev
(`feature/AIML-3559-version-holds`); step 1 stashes it, and it is rebuilt on
top of round 3 later.

## Now -- AIML-3195 review round 3 (2 comments)

Fixes are in poc commit 4eac315: a 403 on manifest.json says it needs
permission to overwrite it; a failed manifest write names the folders written;
a failed read-back says the manifest was updated; the README's rollout is an
hds-agent-infra PR, not gcloud. Local: 1056 passed, 1 xfailed.

### 1. sell-n-tell (C:\Developer\sellNtell): stash the AIML-3559 work, switch

```powershell
cd C:\Developer\sellNtell
git status --short
git stash push -u -m "aiml3559-hold"
git switch feature/AIML-3195-reference-data
git log -1 --oneline
git status --short
```

Expect: the last commit is 59af7f3, and the second status is empty.

### 2. Download the three files, check fingerprints

```powershell
cd C:\Developer\sellNtell\sell-n-tell
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/4eac315862ea9e0ab71f4af01e246fe12c090df4/sell-n-tell"
foreach ($f in "app/extraction/reference.py", "tests/test_reference_data.py", "evals/README.md") {
  Invoke-WebRequest "$base/$f" -OutFile $f
}
function fp { uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" @args }
fp app/extraction/reference.py tests/test_reference_data.py evals/README.md
```

Expect:

```
b742ecbb8ced app/extraction/reference.py
262f8df52a4d tests/test_reference_data.py
34bd25d3c07e evals/README.md
```

### 3. Tests, ruff, check

```powershell
uv run pytest tests -q
uv run ruff check app tests evals
uv run python -m app.extraction.reference check --store gs://hds-sellntell-reference-dev
git diff --stat
```

Expect: 927 passed, 1 xfailed (3 new tests); ruff clean; `check` prints the
same four sha256 as before (campaigns a629814d, catalog 58ba4a72, event_types
85220d06, dispositions 2873f341); the diff covers 3 files.
Send a screenshot.

### 4. Commit and push

```powershell
git add app/extraction/reference.py tests/test_reference_data.py evals/README.md
git commit -m "Manifest write and read-back errors name what changed; rollout through hds-agent-infra"
git push
```

### 5. hds-agent-infra: declare the rollout setting on the AIML-3559 PR

```powershell
cd <your hds-agent-infra clone>
git switch feature/AIML-3559-reference-bucket-env
git pull
$p = "apps/sell-n-tell/app.yaml"
$t = [IO.File]::ReadAllText($p)
$nl = if ($t -match "`r`n") { "`r`n" } else { "`n" }
$t = [regex]::Replace($t, '(?m)^([ \t]*)SELLNTELL_REFERENCE_BUCKET: hds-sellntell-reference-\w+[^\r\n]*', ('$0' + $nl + '${1}SELLNTELL_REFERENCE_ROLLOUT: initial'))
[IO.File]::WriteAllText($p, $t)
git diff
uvx --with pyyaml --with jsonschema pytest tests/test_apps.py -q
```

Expect: 3 insertions, one `SELLNTELL_REFERENCE_ROLLOUT: initial` under each
`SELLNTELL_REFERENCE_BUCKET` line (dev, qa, prod), same indent; tests pass.
Send a screenshot of the diff, then:

```powershell
git add apps/sell-n-tell/app.yaml
git commit -m "Declare the sell-n-tell reference rollout setting"
git push
```

### 6. Update the infra PR description, tell Sainitheesh

Add under "What this PR changes":

> Declares SELLNTELL_REFERENCE_ROLLOUT for dev, qa and prod. sell-n-tell reads its reference data once at startup; after a reference data change, a PR bumping this value starts a new revision. On merge, dev gets one new revision with the same image and data.

Send Sainitheesh (Teams):

> Added one small thing to the PR: SELLNTELL_REFERENCE_ROLLOUT for each environment. After a reference data change we bump it here to start a new revision, so nothing is changed outside Terraform. On merge dev gets one new revision, same image. Hope that is OK.

### 7. Reply on the AIML-3195 PR (after step 4 is pushed)

[Low] manifest errors:

> Fixed: a 403 on manifest.json now says it needs permission to overwrite it (storage.objects.delete); a failed manifest write names the folders written, and a failed read-back says the manifest was updated. Tests cover both.

[Question] rollout:

> Yes, hds-agent-infra manages it, so gcloud would drift. SELLNTELL_REFERENCE_ROLLOUT is now declared in app.yaml on the AIML-3559 infra PR, and the README says whoever ran the upload bumps it there with a PR.

## Later (not now)

- Rebuild AIML-3559's sell-n-tell branch on top of round 3 (the stash from
  step 1 conflicts with it; new files will come from poc).
- Jira: unblock AIML-3338 and AIML-3403, with these comments.

AIML-3338:

> Unblocked: Jeremy answered Contact (everyone the note names), blank when nothing applies, an order before the visit (Recently Purchased) and the priority of positive outcomes on one topic.
> Next: starts after AIML-3195; two follow-ups with him (a quote plus a negative outcome, the Commercial outcome field) are needed before the key fix script runs.

AIML-3403:

> Unblocked: Jeremy answered U-01 (every contact the note names) and that a blank field is right when nothing applies.
> Next: runs after AIML-3338's key v1.7; his Commercial outcome answer is needed before the U-04 rule.

- Waiting on Suresh: his check of rounds 1-3 on the AIML-3195 PR (resolve each
  thread only after he says it is verified), and his answer on PRs into
  development getting no build.
- Waiting on Jeremy: the two follow-ups.
- Waiting on Sainitheesh: approval of the AIML-3559 infra PR.
