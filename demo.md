# AIML-3338 -- your steps

Dev clone: `C:\Developer\sellNtell\sell-n-tell`. Do the steps in order; each ends with
what to send back.

AIML-3195 is merged into master (Jira Done). The dev stash `aiml3559-hold`
holds the AIML-3559 hold work and the untracked `evals/dataset/`,
`tests/test_dataset_fix_field_values.py` and
`tests/test_dataset_fix_left_material.py`; keep it (do not drop or pop it).

## Send now -- the questions that unblock AIML-3338 and AIML-3403

Everything else Jeremy was asked is answered (D-144, D-148). Send the
reply below to Jeremy and message 2 to Suresh; send back the replies (a
screenshot is fine).

1. Jeremy -- AIML-3338. Sent; he answered: "Created Quote means the customer
   has been given the quote and they have not rejected it. If they reject
   it, we capture Buying from preferred vendor already. Does this make
   sense?" Reply in the same chat (the code list also has "Contracted to
   buy from competitor", which my question left out):

> Yes, thanks, that makes sense. Two quick checks so we get it exactly right:
> 1. The list also has "Contracted to buy from competitor". For a customer under contract with another supplier, should we use that one, or "Buying from preferred vendor already" as you said?
> 2. When the quote is rejected, should Commercial outcome still say Created Quote (a quote was given), or stay empty?

2. Suresh -- AIML-3403 (he decides; Jeremy named Michelle Bura / Andy Hunter
   on the Salesforce team for field details):

> Hi Suresh, for AIML-3403 we need to settle how the note fields map to the Salesforce Event. Jeremy confirmed Commercial outcome (U-04) is a picklist, so only the category saves, and pointed us to Michelle Bura / Andy Hunter on the Salesforce team for field details.
>
> What we don't know yet:
> 1. Commercial outcome: single-select or multi-select, and its exact values? Today extract() writes "category: detail" and joins several outcomes with "; ", which a single-select picklist can't take.
> 2. A quote's value and number: is there a field for them, or only the description?
> 3. Service issue (backorder, mispick, damage, missing item, ETA request, warranty): picklist or text?
> 4. Text fields we fill (contact, objection/competitor, next step): any length limits?
> 5. Can one Event link several Contacts in our org? Jeremy wants every contact the note names.
>
> Our proposal: U-04 as the category only (the detail stays in the topic summary); if single-select, one value per note, ranked order placed > quote created > quote pending approval > return/credit.
>
> How would you like to take this: go ahead on the proposal, or should we check the points above with the Salesforce team first?

## Now -- AIML-3338 on top of master

AIML-3338's work (answers 3, 7, 8; the summary rule; the key v1.7 script) was
written before AIML-3195 merged. It now sits on the merged code, with its
tests and the probe updated for the event types and versions AIML-3195 added.
The old unpushed dev branch (fa395ef) stays as it is; this is a new branch.

Done: status clean, stash is `stash@{0}`, branch `feature/AIML-3338-key-v17`
made from origin/master (now 2374edd). Run all of this in
`C:\Developer\sellNtell\sell-n-tell`.

Done: master is 2374edd, the AIML-3195 merge (pull request #26), and its
files equal eabee30's (empty diff). Next:

Done: fingerprints all match; 943 passed, 1 xfailed; status as expected;
ruff per rule identical for master's copies and ours (11 and 32, all
pre-existing); the two new files clean.

Next, the probe (model calls; it reads the reference bucket):

```powershell
uv run python C:/tmp/answers_probe.py --model gemini-3.8-flash --repeats 3 --reference gs://hds-sellntell-reference-dev
```

Expect `reference: {... v1 ...}` and `12/12 as expected` (as before the move).
Do not commit yet. Send a screenshot of the probe's output.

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
