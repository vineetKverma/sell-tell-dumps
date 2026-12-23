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

## Now -- AIML-3338: Suresh's open thread on the 99 topics

The probe is read: the drop on the 99 topics comes from this PR's prompt, not
from noise. Next is a small wording fix, picked by one more probe. No golden run
yet (it comes after the fix), no commit, and no reply on the PR yet.

### Part 1 -- the wording probe (1,140 calls, about $5)

Same terminal, still on `feature/AIML-3338-key-v17`.

```powershell
$out = "\\tsclient\C\tmp\dev_out"
$sha = "63b19e1adfc05f33f870678e847f1ff33c3a2c1b"
Invoke-WebRequest "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/$sha/tools/key99_fix_probe.py" -OutFile "C:\tmp\key99_fix_probe.py" -UseBasicParsing
uv run python -c "import hashlib; print(hashlib.sha256(open('C:/tmp/key99_fix_probe.py','rb').read().replace(b'\r\n', b'\n')).hexdigest()[:12])"
cmd /c "uv run python C:/tmp/key99_fix_probe.py --reference gs://hds-sellntell-reference-dev > $out\key99_fix.txt 2>&1"
```

Expect: the fingerprint is `8e00d137a8c2` (if not, stop before the last line). The
probe prints nothing on screen; when the prompt is back, tell me "written".

## Later (not now)

### Waiting and next

- AIML-3338: after the wording probe: the fix, one golden run, then the reply and the new
  description. Resolve
  each thread after Suresh says verified.
- AIML-3403, on hold until Andy replies (its dev work is in the stash
  `aiml3403-move`; keep it). Still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1) and one golden run.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow).
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- AIML-3581: all replies posted; waiting for Suresh. Resolve each thread after
  he says verified. When it merges, the AIML-3559 branch moves onto master and
  its PR is raised.

### AIML-3559 and AIML-3581 messages (skip any you already sent)

#### Part 1 -- Teams, to Sainitheesh

> Hi Sainitheesh, a question on AIML-3559. The infra part is merged and the ticket is closed, but the other half, the hold on each version file in the sell-n-tell upload command, is not in master yet. It is built and checked on dev (an overwrite is refused). I'll open the sell-n-tell PR for it once AIML-3581 merges, as both change the same file.
>
> Are we allowed to reopen AIML-3559 for this, or should I create a new ticket?

#### Part 2 -- Jira comment (can go now)

AIML-3581:

> Done: second review round pushed (upload options come from the kinds list, a refusal names the missing kind).
> Next: Suresh to verify, then merge.

#### Part 3 -- after Sainitheesh answers

If he says reopen: move AIML-3559 to In Progress and add this comment. If he says
new ticket: leave AIML-3559 as it is and tell me; the story text comes here.

> Reopened: the infra part is merged, but the upload hold is not in sell-n-tell master yet; it is built and checked on dev.
> Next: raise its PR once AIML-3581 is merged, as both change the same file.
