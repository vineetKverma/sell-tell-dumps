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
Progress so far

Analysis (done): every must-capture miss of the last AIML-3152 extract() run (U-01, U-04, U-06, U-07, U-09; 144 misses over 3 repeats) was read against its note and given a cause:
- 70 the same information, missed only because of format or the scorer (no format in the prompt for U-01/U-06; U-01 written with commas, "not stated" in a slot; the rep's "me" against "rep")
- 39 the model (a contact or next step missed, a quote request taken for a quote created, work in progress taken for a next step)
- 13 the answer key (a wrong role, values not in the category format, an owner left empty)
- 16 a business question, answered from the business field sheet (the contact is the person the rep came for, even when not reached; several next steps are all recorded)
- 3 the key's labelling rules and extract()'s prompt disagreed ("Will follow up" alone is not a next step)
- 3 the note reads both ways
Also: 19 U-01 values the scorer counted right drop a stated "orders"/"approves"; a part-by-part scorer counts them wrong (126 of 192 right, not 145).

Code (branch feature/AIML-3346-field-values):
- extract()'s prompt gives each field its format: U-01 "name | role | authority" (authority only when stated; a job title is not authority), U-06 "competitor | objection", U-09 "action | owner | date" with the owner "rep" when the rep does it; U-04 is a category or "none" (a quote the customer only asks for is not "quote created"); several outcomes or next steps are all recorded.
- The scorer compares U-01, U-06 and U-09 part by part, so a dropped part is a miss; U-04 and U-09 can hold several items. Each rule has a test that a different value still fails.
- Answer key v1.6: seven key values corrected (script on golden_v1.5).

Next:
- Answer key v1.6 into gs://sellntell-eval-np/golden_v1.6/.
- Re-score from the saved runs, no model calls: development's extract() run, the last AIML-3152 run, and the five agent baseline runs (baseline exported again on v1.6).
- One golden extract() run with the new prompt, compared with development's field by field.

Known limit: three notes state more than one next step; the key keeps the one it has, so the other steps are not checked on those notes.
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
