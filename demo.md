# AIML-3195 -- your steps

Branch on dev: `feature/AIML-3195-reference-data`, from the latest
development (ce3cb31). Do the steps in order; each ends with what to send back.

AIML-3338 is parked on its own branch (fa395ef, not pushed). Jeremy has now
answered most of its questions (see Step 32); its steps come back after
AIML-3195.

Round 2 fixes are on the branch as 59af7f3 (924 passed, 1 xfailed on dev),
and all round 2 replies are posted. The bucket's other environments and the
upload role are in AIML-3559 (backlog, 3 points).

## Step 31 -- Teams: edit the message to Sainitheesh

Edit the AIML-3559 message you sent him to:

> Hi Sainitheesh, sorry to add one more thing to your plate. Suresh's review of the sell-n-tell PR turned up some infra work for the reference-data bucket, so I've put it in AIML-3559: each environment sell-n-tell is promoted to would need its own bucket, read access for the run account and SELLNTELL_REFERENCE_BUCKET before its first deploy, plus an upload role that can't overwrite version files. It doesn't block the PR. Whenever you have a moment, could you take a look and let me know if you'd be able to pick it up, or who the right person would be? Happy to change anything in the ticket. Thanks!

## Step 32 -- Teams: reply to Suresh about Jeremy's answers

Suresh asked whether Jeremy's answers were in another chat, before pinging
Jeremy on the group thread. Reply to his message (quoted):

> Yes, that was my personal chat with Jeremy, and he answered there yesterday, so no need to ping him on the group thread. His answers: Contact lists everyone the note names; a field stays blank when nothing applies (the CRM won't take "None"); an order placed before the visit is Recently Purchased; and on one topic Order Placed beats Create Opportunity, which beats a quote. Two points are still open, and I'll ask him in the same chat: a quote plus a negative outcome on one topic (pricing concerns, or under contract elsewhere), since his order covers positive outcomes only; and the Commercial outcome field, which he read as the topic feedback. If you'd rather ping him yourself, those are the two.

## Step 33 -- Teams: follow-up to Jeremy (personal chat)

> Thanks Jeremy, this unblocks most of it. Two small follow-ups:
> 1. Commercial outcome is a separate field from the topic feedback: a short note of what was ordered or quoted, starting with one of Order placed, Quote created, Quote pending approval or Return/credit. From your answers, I'd fill it like this: an order placed during the visit is Order placed; an order placed before the visit leaves it blank (the topic gets Recently Purchased); ordering in the future leaves it blank (the topic gets Create Opportunity). Is that right?
> 2. A quote plus a negative outcome on the same topic, for example "Gave her a quote; she said it's too pricey" or "She asked for a quote, but they're under contract with another supplier": should the topic get the negative one (Pricing concerns, or Contracted to buy from competitor), or Create Opportunity because of the quote?
>
> Something like "1: yes, 2: the negative one" works perfectly. Thanks!

Send a screenshot of the three messages, and Jeremy's reply when it comes.

## Step 34 -- Jira: comment on AIML-3338 and AIML-3403 (both stay Blocked)

AIML-3338:

> Jeremy answered: Contact lists everyone the note names; a field stays blank when nothing applies; an order placed before the visit is Recently Purchased; on one topic, Order Placed beats Create Opportunity, which beats a quote.
> Next: two follow-ups are with him (a quote plus a negative outcome, and the Commercial outcome field); the story stays blocked until he answers, then resumes after AIML-3195.

AIML-3403:

> Jeremy answered U-01 (every contact the note names) and that a blank field is right when nothing applies (the CRM won't take "None").
> Next: waiting on his U-04 answer and on AIML-3338's key v1.7; the story stays blocked until both are in.

## Next

Left: Suresh verifies rounds 1 and 2 on the PR. Resolve each thread only
after he says it is verified. AIML-3116 steps come here after that.
