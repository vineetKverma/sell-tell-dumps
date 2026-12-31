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

## Now -- PR 29 (AIML-3581), if not merged yet

1. PR 29: resolve every thread that still shows a Resolve button. One is Suresh's nit
   on `reference.py` ("Following up on the earlier annotation thread ..."). Suresh asked
   for the open threads to be resolved, and this one is confirmed fixed.
2. PR 29 (AIML-3581): wait for the green tick next to Suresh's name, then Merge. If
   Bitbucket shows a failed check or asks for another approval, send a screenshot.
   If the tick does not come, Teams message to Suresh:

> Hi Suresh, thank you for the review on AIML-3581. The threads are resolved, but the PR doesn't show your approval yet. Could you please click Approve when you get a chance?

3. After the merge, comment on AIML-3581 and move it to Done:

```text
Done: merged to master; a manifest kind this version does not read is kept, not refused.
Next: nothing left here; the upload hold follows in AIML-3586.
```

PR 28 (AIML-3338): everything is posted. Leave its threads open until Suresh says
verified. If Suresh asks why "both" is not in, reply:

> The last wording change raised the total from 264 to 282 of 290. "Both" keeps it level (280 against 281) and starts dropping IS-002, so I left it for AIML-3403, where it's the first thing to try.

## Later (not now)

### Waiting and next

- AIML-3338: waiting for Suresh after the replies. Resolve each thread after Suresh
  says verified.
- AIML-3403, on hold until Andy replies (its dev work is in the stash
  `aiml3403-move`; keep it). Still to do: the scorer's same-meaning misses (12), the
  value-accuracy gate, then the prompt lines (IS-009, who orders or approves,
  a later order and a quote with no reaction are code 1, pricing shared with no
  reaction is 99: HS-004) and one golden run. Try the quote words and the price sentence
  together first: they fix HS-004, IS-010 and the made-up "come back to it" note but drop IS-002 4 of 10.
  U-04's shape waits on the Salesforce team's answers.
- AIML-3116 after AIML-3403 (it needs AIML-3338 merged: it runs that
  extract() in the live flow). It adds the app's check that the reference codes
  match the ones the prompt names, and a client time limit.
- Optional, any time: sellntell-dev revision 00004's logs, search
  `Reference data loaded` (confirms the bucket is read on dev).
- AIML-3586: after AIML-3581 merges, the hold branch becomes `feature/AIML-3586-holds`, moves onto master and
  its PR is raised.
