# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed); its steps come
back after AIML-3195.

Round 2 fixes are on the branch as 59af7f3 (924 passed, 1 xfailed on dev),
and all round 2 replies are posted. The bucket's other environments and the
upload role are in AIML-3559 (backlog, 3 points); Sainitheesh has the message.
Suresh has his answer about Jeremy's chat.

## Step 33 -- Teams: follow-up to Jeremy (replaces the draft in the box)

This covers every question still open. U-01 and blank-not-"None" are
answered. His earlier "I don't understand" was about "None", which his last
reply answered. His other question, "Do you mean the Pre-call Plan Topic
Feedback?", is answered in point 1, with an example for each case:

> Thanks Jeremy, this unblocks most of it. Two small follow-ups, with examples:
>
> 1. Commercial outcome. To your question: no, this is a different field from the Pre-call Plan Topic Feedback. It is one value per visit, saying what was ordered or quoted, and it can only start with Order placed, Quote created, Quote pending approval or Return/credit. From your answers, I'd fill it like this:
>    - "She ordered 4 microwaves today" → Order placed: 4 microwaves
>    - "Checked on the order she placed last week" → blank (the topic gets Recently Purchased)
>    - "They'll start ordering from us next month" → blank (the topic gets Create Opportunity)
>    - "They signed up for the rebate program" → blank: the note is read after the visit, so there's no one to prompt
>
>    Is that right?
> 2. A quote plus a negative outcome on one topic. Your order covers the positive outcomes; for these, which wins?
>    - "Gave her a quote; she said it's too pricey" → Pricing concerns, or Create Opportunity?
>    - "She asked for a quote, but they're under contract with another supplier" → Contracted to buy from competitor, or Create Opportunity?
>
> Something like "1: yes, 2: the negative one" works perfectly. Thanks!

Send a screenshot, and Jeremy's reply when it comes.

## Step 34 -- Jira: unblock AIML-3338 and AIML-3403, with a comment each

Unblocking is right now: most answers are in, and the work can start (after
AIML-3195). The two open answers are needed only for AIML-3338's key fix
script and AIML-3403's U-04 rule, both late in each story.

AIML-3338:

> Unblocked: Jeremy answered Contact (everyone the note names), blank when nothing applies, an order before the visit (Recently Purchased) and the priority of positive outcomes on one topic.
> Next: starts after AIML-3195; two follow-ups with him (a quote plus a negative outcome, the Commercial outcome field) are needed before the key fix script runs.

AIML-3403:

> Unblocked: Jeremy answered U-01 (every contact the note names) and that a blank field is right when nothing applies.
> Next: runs after AIML-3338's key v1.7; his Commercial outcome answer is needed before the U-04 rule.

## Next

Left: Suresh verifies rounds 1 and 2 on the PR. Resolve each thread only
after he says it is verified. AIML-3116 steps come here after that.
