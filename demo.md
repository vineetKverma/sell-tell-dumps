# AIML-3152 -- closing it, and AIML-3338

No commands on the dev machine. What is left is in Teams, Jira and the pull
request.

## Done

- `development` merged in; review rounds one, two and three fixed
  (`3bc5683`, `15a1bb2`, `1e24a26`); agent baseline from five runs committed
  (`1e24a26`).
- `extract()` re-run on the final code (`extract-20261122-210606`); the 21 of
  28 agent run explained (HS-002, the coverage reply).
- Questions 5 and 6 sent to Jeremy, no reply yet; follow-up story AIML-3338
  created.
- The replies on all of Suresh's comments and the new PR description posted.

## Step 6 -- question 7 to Jeremy (Teams, the same chat; skip if already sent)

```text
Hi Jeremy, one more, from your answer 3 (another brand or vendor preferred = code 5). One note says the property's ownership decided on a different brand of refrigerators instead of ours. Is that 5 (Buying from preferred vendor already) or 7 (Does not meet brand/property guidelines)? "7: 5" or "7: 7" works. Thanks!
```

## Step 7 -- the AIML-3338 story in Jira

Replace the title, the description and the acceptance criteria with the text
below, and set the story to 5 points.

**Title**

```text
extract(): the business's last answers, the answer-key corrections, and the proof that it replaces the agent
```

**Description**

```text
Why this story
extract() was introduced to replace the agent that builds the visit record: the agent has no guaranteed record shape, captures no must-capture fields, and its scores move between identical runs. AIML-3152 made extract()'s evidence exact (sentence numbers, copied by code) and put the business's first answers into its prompt. Three things could not be finished there: the business's answers to the last quote and brand questions are still pending; the answer key can only be corrected once they arrive; and the comparison that shows extract() is better than the agent has not been put together. This story finishes all three, so the next story only wires extract() into the live flow.

What is done
1. Business answers. The product manager's answers to question 5 (the customer asks for a quote on the campaign's products), question 6 (the rep offers a quote nobody asked for) and question 7 ("ownership wants a different brand": code 5 or 7) go into extract()'s prompt. Answer 3 (another brand or vendor preferred = code 5) is stated in extract()'s prompt as well. While the agent is still live, its quote rule follows answers 5 and 6.
2. Answer key, inside v1.5. HL-005 follows answer 5; IS-010 becomes not discussed (answer 1: a topic is discussed only if someone at the customer was spoken to about it); MH-002 follows answer 7. Done with a fix script and its test, then uploaded to gs://sellntell-eval-np/golden_v1.5/. No new key version.
3. A focused experiment on notes that only say "Revisit <topic>", so IS-010's corrected label comes out the same in every repeat; the prompt wording changes only if the experiment shows it is needed.
4. The cause of every remaining miss is written down, starting with IN-013 (over-claimed in 2 of 3 repeats of the last run).
5. Re-runs on the corrected key: one extract() golden run (3 repeats) against development, five full agent runs, the agent baseline re-exported, and the README figures updated.
6. One comparison report, extract() against the agent: the same 90 golden notes, the same key, the same scorer, paired item by item with a significance test, for disposition, topic status, over-claimed, event type, faithfulness, must-capture fields, and cost and time per note. The agent is shown both with and without the topics it loses to the test harness's scripted "I didn't get to that" reply. The report is posted for the architect's approval.

Out of scope
- Wiring extract() into the live flow (AIML-3011/3116/3117).
- Any change to make the agent better: it is being replaced.
- Labelling new golden notes: this story only says how many would be needed (acceptance criterion 7).
```

**Acceptance criteria**

```text
1. Questions 5, 6 and 7 are answered by the product manager, and each answer is in extract()'s prompt with a unit test, plus a control case the rule must not change (a quote for other products; the rep asking for an order).
2. Answer 3 is stated in extract()'s prompt, with a unit test.
3. HL-005, IS-010 and MH-002 match the business's answers in golden_v1.5 in the bucket; the fix script's test passes; the dataset checksum in the README and the baseline is the new one.
4. The "Revisit <topic>" experiment gives IS-010 its corrected label in 5 of 5 repeats, or the report says why not.
5. Every topic extract() gets wrong in the final golden run has a written cause.
6. The final extract() golden run is reported against development on every score, disposition by topic with a paired sign test, and any score where extract() is lower has a written cause.
7. The comparison report shows, for every score, extract() and the agent side by side with a paired significance test, and states plainly any score where extract() is not better or cannot be compared (the dialogue with the rep). If disposition does not reach significance on the golden topics, it states how many more labelled topics are needed.
8. The agent baseline is re-exported from five full runs on the corrected key and committed; the full test suite passes.
9. The architect has reviewed the report and approved extract() to replace the agent in the live flow.
```

## Step 8 -- after Suresh's "verified": resolve and merge AIML-3152

1. Read each whole thread, then resolve the ones Suresh has verified.
2. Merge with **Squash**, as the earlier PRs; message:
   `AIML-3152: evidence by sentence number, the business rules in extract(), key v1.5`
3. Move AIML-3152 to Done in Jira.

Send a screenshot after the merge.
