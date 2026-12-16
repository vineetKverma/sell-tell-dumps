# AIML-3338 -- your steps

Dev clone: `C:\Developer\sellNtell\sell-n-tell`. Do the steps in order; each ends with
what to send back.

AIML-3195 is merged into master (Jira Done). The dev stash `aiml3559-hold`
holds the AIML-3559 hold work and the untracked `evals/dataset/`,
`tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it (do not drop or pop it).

## Waiting on -- the questions that unblock AIML-3338 and AIML-3403

Send the question below to Jeremy; send back the replies (a screenshot is fine).

1. Jeremy -- AIML-3338: contacts answered (only the people the rep spoke
   with). One follow-up for the visit where nobody was reached, same chat:

> Got it, thanks! And when the rep reached nobody, e.g. "Jesse was out, will follow up next week", should Contact be left empty, or name Jesse as the person the visit was for?

2. Suresh -- AIML-3403: sent. The closing ask was left out; if he has not
   replied by tomorrow, add:

> Should we go ahead on this, or check these with the Salesforce team first?

## Now -- AIML-3338: the business's answers in the prompt and the key script

Done: AIML-3338 on master (943 passed), probe 12/12.

New since then (D-155): extract()'s prompt states Jeremy's answers
(contacts, orders before the visit, refused quotes, contract elsewhere); the
key v1.7 script makes the matching key edits (27 values) and still waits on
one answer (contact when nobody was reached); the golden-wording check
allows two category spellings v1.7 needs; the probe has five more notes.
In `C:\Developer\sellNtell\sell-n-tell`, on `feature/AIML-3338-key-v17`:

```powershell
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/4752e080173ddae9ad5fda00c50f5d544187f06a"
foreach ($f in "app/extraction/extract.py", "evals/README.md", "tests/test_extraction.py", "evals/dataset/fix_answers_v17.py", "tests/test_dataset_fix_answers_v17.py", "evals/golden_wording.py") {
  Invoke-WebRequest "$base/sell-n-tell/$f" -OutFile $f
}
Invoke-WebRequest "$base/tools/answers_probe.py" -OutFile C:/tmp/answers_probe.py
function fp { uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" @args }
fp app/extraction/extract.py evals/README.md tests/test_extraction.py evals/dataset/fix_answers_v17.py tests/test_dataset_fix_answers_v17.py evals/golden_wording.py C:/tmp/answers_probe.py
uv run pytest tests -q
uvx ruff@0.14.0 check app/extraction/extract.py --statistics
uvx ruff@0.14.0 check tests/test_extraction.py --statistics
uvx ruff@0.14.0 check evals/dataset/fix_answers_v17.py tests/test_dataset_fix_answers_v17.py evals/golden_wording.py
uv run python -m evals.golden_wording --require-data
git status --short
```

Expect:
- fingerprints: `3b2818784b8f` extract.py, `39a3c8772be5` README.md,
  `1faf24b9f831` test_extraction.py, `4460cc800b25` fix_answers_v17.py,
  `b5135f2458c4` test_dataset_fix_answers_v17.py, `bdeb5044f728`
  golden_wording.py, `78220f0abe12` answers_probe.py;
- pytest: 947 passed, 1 xfailed (943 + 4 new);
- ruff: extract.py 11 and test_extraction.py 32, the same rules as before
  (6 RUF001, 2 PLC0415, 2 UP045, 1 PLR0912 / 15 PLC0415, 9 PLR2004, 4 B017,
  2 I001, 2 RUF001); the other three All checks passed!;
- golden_wording: 0 lines hold golden wording (on dev's key, v1.6);
- status: `M` for extract.py, evals/README.md, tests/test_extraction.py,
  evals/golden_wording.py; the rest `??`.

Then the probe (27 model calls):

```powershell
uv run python C:/tmp/answers_probe.py --model gemini-3.8-flash --repeats 3 --reference gs://hds-sellntell-reference-dev
```

Expect `27/27 as expected`; for `earlier` and `contacts` each line also shows
U-01 and U-04. Any MISS: send the screenshot as it is. Do not commit yet.

## Later (not now)

### Waiting and next

- AIML-3338 after the probe: Jeremy's answers into extract()'s prompt (a
  negative response wins over a quote; a program sign-up is code 3; an
  order before the visit is code 10; U-01 every contact), the PENDING list
  in fix_answers_v17.py cleared, key v1.7 built on dev, one golden run, the
  agent baseline on v1.7, paired numbers, PR to master. Waits only on
  question 1 above for its last prompt line.
- AIML-3403 after AIML-3338 (it is measured on key v1.7): waits on
  question 2 above (Suresh's call) for U-04's shape.
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- Sainitheesh's ask (after AIML-3338): the app must ignore manifest kinds it does
  not know (today a fifth kind stops it at the next restart). Small change in
  reference.py + tests, its own PR to master, before the AIML-3559 rebuild.
- After that: rebuild AIML-3559's sell-n-tell branch on top of it (new files will
  come from poc; the stash `aiml3559-hold` also holds the untracked dataset
  files, so restore those from it, do not drop it). The rebuilt create must
  also set the hold when a retried write turns out to be ours (D-147).
