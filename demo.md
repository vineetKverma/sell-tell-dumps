# AIML-3338 -- the full story (replace the description and the acceptance criteria)

Title (unchanged): extract(): the business's last answers, the answer-key
corrections, and the proof that it replaces the agent

## Description

The product manager's answers to the last questions decide how extract()
codes quotes, brand preference and related products, and several labels in
the answer key depend on them or on the event-type rule already given.
AIML-3346 added field formats and part-by-part field scoring and left a
few field questions and key fixes. This story applies the answers, makes
one more key version with every correction, and re-measures, so extract()
goes into the live flow with the business's rules.

1. Prompt: the answers to questions 5 (the customer asks for a quote on the
   campaign's products), 6 (the rep offers a quote nobody asked for), 7
   ("ownership wants a different brand": code 5 or 7) and 8 (other
   dispensers under a janitorial essentials campaign: discussed or not) go
   into extract()'s prompt; answer 3 (another brand or vendor preferred =
   code 5) is stated as well.
2. Answer key v1.7, made from golden_v1.6 (AIML-3346's), with one fix
   script and its test, uploaded to gs://sellntell-eval-np/golden_v1.7/:
   - topics and event types: HL-005 (answer 5); MH-002 (answer 7);
     IN-013's topic (answer 8); the event type of IS-010, IS-011, IS-014
     and MH-013 to Meeting, by the confirmed event-type rule (Meeting if
     the rep mentions interacting with anyone, named or not: each note
     records what the customer said or asked). IS-005 and TR-004 stay
     On-site visit (an order placed, a quote given, no interaction
     mentioned).
   - fields, from AIML-3346: IS-014's U-06 spelling; IN-011's and
     MH-002's left-out objections (U-06); TR-001's relative date (U-09);
     IN-001's U-07 key, a list written with commas, to "; "; orders
     placed before the visit keyed one way (HL-009, HS-012 and HS-014
     against IN-008), per the business's answer in item 6.
3. The four summaries the faithfulness judge flags in every repeat (HL-008,
   IS-007, MH-014, and TR-007, which development does not get flagged) are
   read and their cause written down; a prompt fix only where the cause is
   extract()'s.
4. Re-measure: one extract() golden run (3 repeats) against development;
   the agent baseline re-exported on the corrected key (five full runs),
   since a key change makes every agent run against the old baseline
   INVALID. Then a paired extract()-against-agent report for the
   architect on every score, with how many more labelled topics
   disposition needs to be significant (today 27 against 24 of 28 by
   majority, p = 0.25).
5. Answers 7 and 8 are in. 7: "ownership decided on a different brand" is
   another brand or vendor preferred, code 5 (not 7). 8: other dispensers
   talked about because the current ones are unavailable count as
   discussing the janitorial essentials campaign.

   Key changes for item 2: MH-002's first topic 7 -> 5; IN-013's topic ->
   discussed, code 99 (interest in other options has no code of its own,
   as the code list already says); U-03 follows both.

   Prompt for item 1: answer 7 with a control (a real brand or property
   guideline stays 7); answer 8 with a control (a different product range
   stays not discussed).

   Still open: answers 5 and 6 (quotes). The fix script runs once, after
   them.
6. Field questions for the product manager, from AIML-3346 (one message):
   - U-01: the main contact only, or every contact the note names ("; ")?
     Then the prompt change, a new golden run, the scorer to match.
   - U-04: keep outcomes outside its four categories, or drop them (today
     dropped, a README known limit)? With TR-001's "order placed" for a
     stated start of ordering.
   - U-04: the field sheet's description ends "or none" while the prompt
     asks for a category or null; the sheet's wording to fix (a test reads
     the sheet and fails when it changes).
   - An order placed before the visit: a U-04 value or not (the key has it
     both ways today, item 2).
7. U-04 prompt rule: a quote already given or awaiting approval keeps its
   category when the customer asks for changes (IS-009). In AIML-3346 it
   was tried together with an earlier-orders rule that added 12 invented
   values, so it is measured on its own here.
8. A baseline from runs that fill fields, with value_accuracy gated. The
   agent's baseline fills no fields, so its re-score is no evidence for
   the field scorer.
9. Move the field-value rules out of score.py into
   evals/agent_eval/field_values.py, `field_value_agrees` re-exported, its
   tests in their own file.
10. When the agent stages through extract(): its blank values ("None.")
    become null as extract()'s do (today the scorer reads them as blank,
    the agent's record keeps them); give the shared rule a public name
    (is_not_stated) in extract.py for the scorer to import.

## Acceptance Criteria

1. Answers 3 and 5-8 are in extract()'s prompt, each with a unit test and a
   control case that must not change (a quote for other products; the rep
   asking for an order).
2. golden_v1.7 is in the bucket with a manifest listing every edit in
   item 2; each edit matches the answers and the event-type rule; the fix
   script's test passes.
3. HL-008, IS-007, MH-014 and TR-007 each have a written cause for the
   flagged summary.
4. The final extract() run is reported against development on every score;
   every topic, event type and field value it gets wrong has a written
   cause.
5. The agent baseline is re-exported from five full runs on v1.7 and
   committed; the README figures match; the full test suite passes.
6. The paired extract()-against-agent report is shared with the architect,
   with the number of labelled topics disposition needs to be significant.
7. Each item-6 question has a recorded answer; the prompt, key and scorer
   follow it, each with a test; the U-01 change has its golden run.
8. The IS-009 rule has a unit test and a control; the golden run shows no
   new invented U-04 value.
9. value_accuracy is gated in the baseline: a run with a drop beyond its
   spread fails.
10. field_values.py holds the field-value rules; score.py re-exports
    `field_value_agrees`; a re-score of the last golden run moves no value.
11. `is_not_stated` is public in extract.py and the scorer imports it; the
    agent's path nulls blanks once it stages through extract() (until
    then this stays listed).
