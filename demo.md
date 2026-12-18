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

## Now -- AIML-3338: save the list of misses to the shared folder

Done: the golden run; the two earlier runs copied and re-scored on v1.7 (do
not copy them again).

Output can go to the shared C drive, so no more screenshots. Find its path
once, then save the two outputs there:

```powershell
$out = "\\tsclient\C\tmp\dev_out", "\\Client\C$\tmp\dev_out" | Where-Object { Test-Path $_ } | Select-Object -First 1; $out
$new = "extract-20261218-205927"; $a = "extract-20261127-163227"; $b = "extract-20261127-174245"
uv run python -m evals.extract_eval.compare "evals/runs/$a-v17" "evals/runs/$b-v17" "evals/runs/$new" | Out-File "$out\compare.txt" -Encoding utf8
uv run python C:/tmp/miss_table.py --new $new --old "$a-v17" "$b-v17" | Out-File "$out\misses.txt" -Encoding utf8
Get-ChildItem $out
```

Expect: the first line prints a path; the last lists `compare.txt` and
`misses.txt`, neither empty. Then say "done".

If the first line prints nothing, stop there. In File Explorer open `C on
EPINGUGW0009`, then `tmp`, click the address bar and send the path it shows.

Only ids, labels and counts go to that folder: no notes, no answer key, no
run folders. Do not upload v1.7 or commit yet.

## Later (not now)

### Waiting and next

- AIML-3338 after the golden run: read the misses, upload v1.7, re-score the
  agent baseline on it (no model calls), paired numbers against the agent,
  commit, PR to master.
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
