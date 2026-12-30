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

## Now -- AIML-3338 (PR 28): Suresh's three new comments, one probe

No code change, no commit and no PR reply yet: the replies depend on this run.

### Part 1 -- check the branch and the prompt

```powershell
cd C:\Developer\sellNtell\sell-n-tell
git status --short
git switch feature/AIML-3338-key-v17
git rev-parse --short HEAD
uv run python -c "import hashlib; print(hashlib.sha256(open('app/extraction/extract.py','rb').read().replace(b'\r\n', b'\n')).hexdigest()[:12])"
```

Expect: `51ea411`, then `591c42d79b45`. If `git status` lists changed files (lines
starting with M), or either value differs, stop and send a screenshot.

### Part 2 -- get the two scripts (not into the repo)

```powershell
$u = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/29e2d5114a23e3406e18ff7289970d3e4e7daff0/tools"
foreach ($f in "key99_probe.py", "quote_order_probe.py") { Invoke-WebRequest "$u/$f" -OutFile "C:\tmp\$f" -UseBasicParsing }
uv run python -c "import hashlib; [print(f, hashlib.sha256(open('C:/tmp/'+f,'rb').read().replace(b'\r\n', b'\n')).hexdigest()[:12]) for f in ('key99_probe.py', 'quote_order_probe.py')]"
```

Expect: `key99_probe.py 895fb5e54dae` and `quote_order_probe.py 1dd867d0d7b6`.

### Part 3 -- the probe (2,360 calls, about $10)

```powershell
$out = "\\tsclient\C\tmp\dev_out"
cmd /c "uv run python C:/tmp/quote_order_probe.py --reference gs://hds-sellntell-reference-dev > $out\quote_order.txt 2>&1"
Get-Content "$out\quote_order.txt" -Tail 7
```

Expect: a verdict for four prompts and a line starting `Taken:`; no `INVALID`.
Then tell me "done"; I read the file here. The replies to the three comments, and a
prompt change if the probe asks for one, come here next.

## Later (not now)

### Waiting and next

- AIML-3338: after the probe, three replies, the description, and two golden runs
  if the prompt changes. Resolve each thread after Suresh says verified.
- AIML-3403, on hold until Andy replies (its dev work is in the stash
  `aiml3403-move`; keep it). Still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1, pricing shared with no
  reaction is 99: HS-004) and one golden run.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow). It adds the app's check that the reference codes
  match the ones the prompt names, and a client time limit.
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- AIML-3581: pushed (`ba8ba6a`); Suresh approves, then merge. After the
  merge, the hold branch becomes `feature/AIML-3586-holds`, moves onto master and
  its PR is raised.
