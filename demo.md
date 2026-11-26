# AIML-3346 -- the must-capture fields: prompt formats, part-by-part scoring, key v1.6

AIML-3152 is merged. AIML-3346 now gets its own branch from `development`.
Jeremy's quote answer is still pending; it only affects AIML-3338, so
nothing here waits on it.

## Done

- AIML-3152 merged into `development` (0018bf4, squash), build check
  green, Jira moved to Done.
- AIML-3346 analysis (Steps 11-15, 19): every one of the 144 field misses
  on extract-20261124-010326 has a cause; 19 U-01 values scored right drop a
  stated "orders"/"approves"; the bucket has golden_v1 to golden_v1.5.
- AIML-3362 created; Suresh told.
- Step 22: branch feature/AIML-3346-field-values from development
  (0018bf4); the four tracked files committed and pushed (604f849); the key
  script and its test untracked on dev; 472 passed, 1 xfailed.

## Step 23 -- the Jira update on AIML-3346 (a comment)

Paste this as a comment on AIML-3346:

```text
Analysis done: all 144 must-capture misses of the last extract() run have a cause (70 format or scorer, 39 model, 13 answer key, 22 business-rule questions answered from the field sheet and our labelling rules).
Code pushed on feature/AIML-3346-field-values: each field's format in extract()'s prompt, and a part-by-part scorer; next: answer key v1.6, re-score, one golden run, then the PR.
```

Send a screenshot of the posted comment.

## After Step 23 (written one at a time, after each output)

- Step 24: key v1.6: run the script on golden_v1.5, check its output, upload
  it to `gs://sellntell-eval-np/golden_v1.6/`.
- Step 25: re-score from saved rows (no model calls), all on v1.6 with the
  new scorer: development's extract run (extract-20261116-230453), the last
  AIML-3152 run (extract-20261124-010326), and the five agent baseline runs
  (then the baseline is exported again).
- Step 26: one golden run of extract() with the new prompt, compared with
  development's run, field by field.
