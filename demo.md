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

## Now -- AIML-3338: the golden run beside the earlier ones (no model calls)

Done: key v1.7 made and in `evals/v1`; 947 passed; the golden run
`extract-20261218-205927`, 0 errors.

The last runs were scored on key v1.6, so their numbers cannot be put beside
this one yet. Copy two of them (the final AIML-3346 run, and one with almost
the same prompt, to see the normal spread), score the copies on v1.7, and
list every miss side by side:

```powershell
$base = "https://raw.githubusercontent.com/vineetKverma/sell-tell-dumps/25d07c9a0206359b59de9f253fb233242a8cae68"
Invoke-WebRequest "$base/tools/miss_table.py" -OutFile C:/tmp/miss_table.py
uv run python -c "import hashlib; print(hashlib.sha256(open('C:/tmp/miss_table.py','rb').read().replace(b'\r\n',b'\n')).hexdigest()[:12])"
$new = "extract-20261218-205927"; $a = "extract-20261127-163227"; $b = "extract-20261127-174245"
foreach ($r in $a, $b) { Copy-Item -Recurse "evals/runs/$r" "evals/runs/$r-v17"; uv run python -m evals.extract_eval.run --rescore "evals/runs/$r-v17" | Select-String -Pattern "re-scoring|INVALID|written" }
uv run python -m evals.extract_eval.compare "evals/runs/$a-v17" "evals/runs/$b-v17" "evals/runs/$new"
uv run python C:/tmp/miss_table.py --new $new --old "$a-v17" "$b-v17"
```

Expect: fingerprint `25767c8c81cc`; each re-score prints `re-scoring run 1/3` to
`3/3`, no INVALID; `compare` prints three rows with the same key `59552994`;
then the list of misses (ids, labels and counts only, no note text). Send
screenshots of all of it. Run the copy line once only. Do not upload v1.7 or
commit yet.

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
