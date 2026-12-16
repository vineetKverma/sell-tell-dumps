# AIML-3338 -- your steps

Dev clone: `C:\Developer\sellNtell`. Do the steps in order; each ends with
what to send back.

AIML-3195 is merged into master (Jira Done). The dev stash `aiml3559-hold`
holds the AIML-3559 hold work and the untracked `evals/dataset/`,
`tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it (do not drop or pop it).

## Now -- AIML-3338 on top of master

AIML-3338's work (answers 3, 7, 8; the summary rule; the key v1.7 script) was
written before AIML-3195 merged. It now sits on the merged code, with its
tests and the probe updated for the event types and versions AIML-3195 added.
The old unpushed dev branch (fa395ef) stays as it is; this is a new branch.

```powershell
cd C:\Developer\sellNtell
git status --short
git stash list
git fetch origin
git switch -c feature/AIML-3338-key-v17 origin/master
```

Expect: the status shows no `M` lines (untracked `??` lines are fine); the
stash list has one line ending `aiml3559-hold` -- note its number N
(`stash@{N}`). Then, with that N:

```powershell
git restore --source="stash@{N}^3" --worktree -- evals/dataset tests/test_dataset_fix_field_values.py tests/test_dataset_fix_left_material.py
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/60e1907d0388ebf988ed25d0412254f6c1ad00fa"
foreach ($f in "app/extraction/extract.py", "evals/README.md", "tests/test_extraction.py", "evals/dataset/fix_answers_v17.py", "tests/test_dataset_fix_answers_v17.py") {
  Invoke-WebRequest "$base/sell-n-tell/$f" -OutFile $f
}
Invoke-WebRequest "$base/tools/answers_probe.py" -OutFile C:/tmp/answers_probe.py
function fp { uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" @args }
fp app/extraction/extract.py evals/README.md tests/test_extraction.py evals/dataset/fix_answers_v17.py tests/test_dataset_fix_answers_v17.py C:/tmp/answers_probe.py
uv run pytest tests -q
uvx ruff@0.14.0 check app/extraction/extract.py tests/test_extraction.py evals/dataset/fix_answers_v17.py tests/test_dataset_fix_answers_v17.py
git status --short
```

Expect:
- fingerprints: `d1b4ff0dd138` extract.py, `b94ec891a6fd` README.md,
  `9a44229018c4` test_extraction.py, `87bf5bb27be3` fix_answers_v17.py,
  `8634328347cc` test_dataset_fix_answers_v17.py, `af3485716798`
  answers_probe.py;
- pytest: 943 passed, 1 xfailed (929 at the merge + 7 dataset tests back
  from the stash + 7 new). Send the number if it differs;
- ruff: All checks passed!;
- status: `M` for extract.py, evals/README.md, tests/test_extraction.py only;
  the rest `??`.

Then the probe (model calls; it reads the reference bucket):

```powershell
uv run python C:/tmp/answers_probe.py --model gemini-3.8-flash --repeats 3 --reference gs://hds-sellntell-reference-dev
```

Expect `reference: {... v1 ...}` and `12/12 as expected` (as before the move).
Do not commit yet. Send screenshots of each block's output.

## Later (not now)

### Waiting and next

- AIML-3338 after this step: Jeremy's answers into extract()'s prompt (a
  negative response wins over a quote; a program sign-up is code 3; an
  order before the visit is code 10; U-01 every contact), the PENDING list
  in fix_answers_v17.py cleared, key v1.7 built on dev, one golden run, the
  agent baseline on v1.7, paired numbers, PR to master. Still open with
  Jeremy: a quote plus a competitor contract.
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- Sainitheesh's ask (after AIML-3338): the app must ignore manifest kinds it does
  not know (today a fifth kind stops it at the next restart). Small change in
  reference.py + tests, its own PR to master, before the AIML-3559 rebuild.
- After that: rebuild AIML-3559's sell-n-tell branch on top of it (new files will
  come from poc; the stash `aiml3559-hold` also holds the untracked dataset
  files, so restore those from it, do not drop it). The rebuilt create must
  also set the hold when a retried write turns out to be ours (D-147).
- Waiting on Jeremy: a quote plus a competitor contract (he is checking with
  his stakeholders).
- AIML-3403: ask Suresh whether U-04 goes into a Salesforce picklist as is;
  Jeremy named the Salesforce team for field limits. Today U-04 is
  "category: detail"; a picklist keeps only the category.
