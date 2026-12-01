# AIML-3346 -- follow-ups for AIML-3338, and one reply in the wrong thread

## 1. A reply in the wrong thread

Suresh's U-01 `_SEVERAL` thread (score.py, the `_SEVERAL = frozenset(...)`
line) shows the module-size reply: "Agreed; a follow-up so these threads
keep their line numbers -- listed in AIML-3338". That reply belongs to his
module-size thread (score.py, "score.py was 307 lines before this PR and is
785 now").

- In the `_SEVERAL` thread, edit that reply to:

  > Added `extra_items` (rollup per field, scorecard column). Saved runs:
  > U-01 has a second contact 2/192 here (HL-004, MH-014 r3), 7/173 on
  > development; U-09 23/86 here, where the prompt asks for every next step.
  > One contact or all is a CRM question for Jeremy; the prompt change and
  > its golden run follow his answer (AIML-3338).

- Open the module-size thread. If it has no reply, post:

  > Agreed; a follow-up so these threads keep their line numbers -- listed
  > in AIML-3338.

  If it already shows the `extra_items` reply, the two were swapped: edit
  it to the line above.

## 2. AIML-3338 -- check each line is in the story

Open AIML-3338 and compare its description with this list. Add what is
missing. Lines marked (reply) are promised in a posted PR reply, so they
must be there.

From AIML-3152 (put in the story when it was opened; check they are still
there):

1. The product manager's answers in the prompts: answers 5-7, answer 3
   stated in extract()'s prompt; answer 7 (a brand chosen by the customer
   or its ownership is code 5, a real brand guideline stays 7); answer 8
   (substitutes in the campaign's product range count as discussed).
2. Key corrections, in one fix script so the key changes once: HL-005,
   IS-010, MH-002 (7 -> 5), IN-013 (discussed, code 99); event type
   Meeting for IS-010, IS-011, IS-014, MH-013.
3. IN-013's cause; the summaries flagged unfaithful in every repeat
   (HL-008, IS-007, MH-014, TR-007) read.
4. Re-run extract() and the agent baseline on the new key; a paired
   extract()-against-agent report for Suresh, with how many more labelled
   topics disposition needs to be significant.

From AIML-3346 (this PR):

5. Key fixes for the next key version: IS-014's U-06 spelling; IN-011 and
   MH-002's left-out objections; TR-001's relative date; IN-001's U-07 key
   written with commas, to "; "; orders placed before the visit keyed both
   ways (HL-009, HS-012, HS-014 against IN-008).
6. (reply) Business: should U-04 keep outcomes outside its four
   categories; with TR-001's "order placed".
7. (reply) Business: the field sheet's U-04 description ends "or none";
   the sheet fix (a test fails when it changes).
8. (reply) Business: U-01 one contact or all of them ("; ") -- Jeremy's
   answer; then the prompt change, a new golden run, the scorer to match.
9. Prompt: a quote already given or awaiting approval keeps its category
   when the customer asks for changes (IS-009); tried in this story with
   an earlier-orders rule that added invented values, so measured alone.
10. (reply) An agent baseline from runs with fields filled, with
    value_accuracy gated.
11. (reply) Move the field-value rules out of score.py into
    evals/agent_eval/field_values.py, `field_value_agrees` re-exported,
    its tests in their own file.
12. When the agent stages through extract(): its blank values ("None.")
    become null as extract()'s do; a public `is_not_stated` in extract.py
    for the scorer to import.

Send a screenshot of the story's description once done; this list is then
the record of what AIML-3338 carries.
