# AIML-3338 -- your steps

Dev clone: `C:\Developer\sellNtell\sell-n-tell`. Do the steps in order; each ends with
what to send back.

AIML-3195 is merged into master (Jira Done). The dev stash `aiml3559-hold`
holds the AIML-3559 hold work and the untracked `evals/dataset/`,
`tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it (do not drop or pop it).

## Waiting on -- AIML-3403 only (nothing blocks AIML-3338)

Suresh has the Salesforce field questions. If there is no reply yet, add:

> Should we go ahead on this, or check these with the Salesforce team first?

## Now -- AIML-3338: publish key v1.7, README, why some calls were slow

Done: every miss has its cause written. No prompt or key change comes out of
it, so key v1.7 is final.

Short: stays in the terminal, send a screenshot.

### Part 1 -- README and the slow calls (no model calls)

```powershell
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/289d34305ec8679cf14085b9355de8c602ce0547"
Invoke-WebRequest "$base/sell-n-tell/evals/README.md" -OutFile evals/README.md
uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" evals/README.md evals/v1/golden_v1.evalset.json
uv run python -m evals.golden_wording --require-data
uv run python -c "import json,glob; [print(p[-8:-6], 'calls', len(s), 'median', s[len(s)//2], 'over 10 s:', sum(x>10 for x in s), 'max', s[-1]) for p in sorted(glob.glob('evals/runs/extract-20261218-222832/raw_golden_r*.jsonl')) for s in [sorted(json.loads(l)['usage']['seconds'] for l in open(p, encoding='utf-8') if l.strip())]]"
```

Expect: `00d2648451cb` README, `ad71e6057592` key, `0 lines hold golden wording`,
and one line per repeat. If the key differs, stop: do not do part 2.

### Part 2 -- upload key v1.7 (a new folder; v1.6 is not touched)

```powershell
gcloud storage ls "gs://sellntell-eval-np/golden_v1.7/"
gcloud storage cp --no-clobber evals/v1/golden_v1.evalset.json evals/v1/golden_v1.7.manifest.json "gs://sellntell-eval-np/golden_v1.7/"
gcloud storage cp --no-clobber "gs://sellntell-eval-np/golden_v1.6/*.csv" "gs://sellntell-eval-np/golden_v1.7/"
gcloud storage ls -l "gs://sellntell-eval-np/golden_v1.7/"
New-Item -ItemType Directory -Force C:/tmp/key_check | Out-Null
gcloud storage cp "gs://sellntell-eval-np/golden_v1.7/golden_v1.evalset.json" C:/tmp/key_check/
uv run python -c "import hashlib; print(hashlib.sha256(open('C:/tmp/key_check/golden_v1.evalset.json','rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12])"
Remove-Item -Recurse C:/tmp/key_check
git status --short
```

Expect: the first `ls` finds nothing (an error saying no objects matched is
right; if it lists files, stop). The second lists four files: evalset,
manifest, universal_fields.csv, vertical_fields.csv. The fingerprint of the
copy in the bucket: `ad71e6057592`. Do not commit yet.

## Later (not now)

### Waiting and next

- AIML-3338 after this step: commit, push, PR to master, Jira update.
- AIML-3403 after AIML-3338 (it is measured on key v1.7): waits on
  Suresh's call above for U-04's shape.
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- Sainitheesh's ask (after AIML-3338): the app must ignore manifest kinds it does
  not know (today a fifth kind stops it at the next restart). Small change in
  reference.py + tests, its own PR to master, before the AIML-3559 rebuild.
- After that: rebuild AIML-3559's sell-n-tell branch on top of it (new files will
  come from poc; the stash `aiml3559-hold` also holds the untracked dataset
  files, so restore those from it, do not drop it). The rebuilt create must
  also set the hold when a retried write turns out to be ours (D-147).
