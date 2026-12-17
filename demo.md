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

Done: fingerprints all match; 947 passed, 1 xfailed; ruff 11 and 32 with
the same rules, the other three clean; golden_wording 0 lines (49 files);
status as expected.

The first probe run (23/27) was a probe bug, not the model: the probe
passed the previous answer's values to extract() in place of the field
list, so U-01 and U-04 were never asked. Fixed; get the new probe and run
it again (27 model calls):

```powershell
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/4de5915cdeb0d628e0a52cc9154131d4aae81669"
Invoke-WebRequest "$base/tools/answers_probe.py" -OutFile C:/tmp/answers_probe.py
function fp { uv run python -c "import hashlib,sys; [print(hashlib.sha256(open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12], f) for f in sys.argv[1:]]" @args }
fp C:/tmp/answers_probe.py
uv run python C:/tmp/answers_probe.py --model gemini-3.8-flash --repeats 3 --reference gs://hds-sellntell-reference-dev
```

Expect: fingerprint `b3236e2db293`; `27/27 as expected`; the `earlier` lines show
a U-01 (the facilities lead) and `U-04=None`; the `contacts` lines show
Priya and Tomas only. Any MISS: send the screenshot as it is. Do not
commit yet.

## Later (not now)

### Waiting and next

- AIML-3338 after the probe: Jeremy's answer to question 1 into the prompt
  and the PENDING list in fix_answers_v17.py, key v1.7 built on dev, one
  golden run, the agent baseline on v1.7, paired numbers, PR to master.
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
