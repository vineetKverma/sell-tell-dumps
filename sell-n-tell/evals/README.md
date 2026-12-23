# Agent eval: regression scores for the voice agent

Runs the real app on the golden set (90 real FAR notes with expected answers)
and scores what the agent saves. Run it before merging a change to the agent's
prompt, tools or rules.

## Run it

```powershell
uv run python -m evals.agent_eval.run quick    # 18 cases (3 per vertical), about 20 minutes
uv run python -m evals.agent_eval.run full     # all 90 cases, about 1.5 hours
```

The app starts automatically if nothing is running on port 8000, and stops
afterwards. It needs the app's normal setup (`app/.env`,
`gcloud auth application-default login`) in both modes: the summary judge
calls Vertex. And it needs the golden data, which is not in the repo (see
[The golden data](#the-golden-data)). The app also reads the reference bucket
at startup, so `app/.env` needs `SELLNTELL_REFERENCE_BUCKET` and your account
read access to it; without them "The app did not start" -- `app.log` names
the cause. The same holds for running the app locally.

The harness follows the app's contract: `POST /api/sessions` seeds
`planned_topics` and `campaign_type`, and the WebSocket takes only the ids
in the path (`/ws/{user_id}/{session_id}`, no query parameters).

Every run ends with a verdict and writes `evals/runs/<mode>-<time>/`:

| File | What it is |
|---|---|
| `final_scores.json` | the verdict, the scores, the comparison with the baseline, and what was run (app commit, models, dataset checksum) |
| `scorecard.md` | the same, plus every miss as expected vs actual |

| Verdict | Meaning | Exit code |
|---|---|---|
| **PASS** | no score is worse than the baseline beyond the noise limit | 0 |
| **REGRESSION** | at least one score dropped beyond it; the scorecard says which | 1 |
| **INVALID** | the run can't be trusted: too many connection errors, no baseline, or the golden set changed | 2 |

## What is scored

| Score | Meaning |
|---|---|
| event_type | Meeting / On-site visit / Phone Call: a call is a Phone Call; a business conversation with a customer contact (the decision maker or another contact such as a manager) is a Meeting; otherwise On-site visit, including front desk or gatekeeper only |
| topic_status | each planned campaign correctly marked discussed or not |
| disposition | the right code for each discussed topic |
| faithfulness | the summaries say only what the rep said (checked by a judge model) |
| field_recall_* / field_invented_rate | must-capture fields captured when stated, and filled in when not (0% until the agent captures fields) |

Event type is scored against the business's rule (the answer key, v1.4 on);
a visit where the rep met a contact in person is a Meeting even when the
decision maker was phoned during it.
Topic status follows the business's answers from key v1.5: a campaign is
discussed only if the rep talked with someone at the customer about it, the
customer's reaction included (preferring another brand or vendor is
discussed, code 5); material or a voicemail left with no one spoken to is not
discussed. A quote for that topic's products is code 1, whether the rep gave
it, the customer asked for it or the rep will send it; a quote for other
products, or asking for an order, is not. `extract()` states the topic rule
and the quote rule. From AIML-3338 it also states the business's answers on
a preferred vendor (another brand or vendor the customer or its owners prefer
or chose is code 5; code 7 only for a stated brand or property guideline) and
on substitute models (other models of the campaign's own kind, talked about
because the usual ones are unavailable, are discussed; a different product
range is not).
The agent's prompt states none of the three (code 5's cues are about
vendors): on the golden set it gives HL-010 code 5 in 2 of 5 runs,
`extract()` (before these answers) in every repeat.
The agent's prompt states only the quote rule, and in another form:
`extract()`'s says a quote is code 1 *only when* it is for the topic's
products (a condition for code 1); the agent's says a quote for the topic's
products *is* code 1 (enough on its own). Which code wins when the call also
states another outcome is the business's answer, stated in `extract()` only
(AIML-3338): a refusal's reason wins over a quote (too expensive is 8; under
contract with another supplier is 4; buying elsewhere with no contract is 5;
no reason that fits is 3); an order placed during the visit is 2 and wins over
1; one placed before it is 10; a program or rebate sign-up is 3. Interest
alone is 99, as `dispositions.yaml` says in its comment on code 1. The four
examples in the prompt (looking at a product, liking it, asking about it,
taking it to someone else to decide) are our reading, not an answer from the
business; the last one follows how HS-009 is keyed. Stating instead that code
1 needs a "positive response" made the model give 1 to interest (IS-001). Of
the 18 golden notes that mention a quote, every discussed topic is keyed 1 or
99 and none mentions a contract, so the golden set measures only the order
rules (IN-008). Neither prompt covers a quote with no products named (IS-009: the
agent code 1 in 1 of 2 runs with the shipped rule, `extract()` right in 3 of
3).
The quote notes, per agent run:

| Agent prompt | Runs | Code 1 where the key is not 1 | Key-1 topics right (of 2) |
|---|---|---|---|
| `development` (no quote cue, no rule) | 1 | 0 | 0 |
| Cues "gave a quote" and "quoted", no rule | 3 | 1, 5, 5 | 2, 2, 2 |
| A quote given only (the baseline) | 5 | 0, 1, 1, 0, 1 | 1 in each |
| The business's rule (shipped) | 2 | 2, 3 | 2, 2 |

With the business's rule the agent gets both key-1 topics right but also
gives code 1 to 2-3 quotes for other products a run; `extract()` gets all of
these right. The committed baseline was taken with the narrower rule; both
runs with the business's rule were PASS against it. On the other rules the key scores the agent against rules it was not
given.
For event type the agent's prompt keeps its earlier rule -- "a person they met or spoke
with, by name or by role" is a Meeting -- because every wording of the
business rule tried in the prompt cost topic status and faithfulness. So
about 11 golden cases count against the agent by design: 10 where the rep
interacted with someone not named (the key says Meeting), and one where the
rep spoke only to the front desk (the key says On-site visit). `extract()`
(`app/extraction`) follows the business rule.

## Why the numbers can be trusted

- **The answers are checked.** Each golden case was labelled by two models
  independently with roles swapped (96.5% agreement); answers they disagreed on
  are marked contested and never scored. The set was sent to the architect
  for review.
- **The scorer is tested.** Unit tests feed it hand-built records with known
  right and wrong answers, and a perfect record scores 100% on all 90 cases.
- **Noise is measured, not guessed.** The baseline was run 3 times. A change
  only counts when it is bigger than 3 times that score's run-to-run spread,
  and never less than 5 points.
- **Like is compared with like.** Every result records the app commit, the
  agent and judge models and the dataset checksum. The comparison is refused
  if the golden set differs from the baseline's.
- **Broken runs are not scored.** Cases that hit connection errors are
  retried once and then left out; if more than 10% fail, or the run stopped
  before every case ran, the run is INVALID.
- **A score leaves the verdict only on purpose.** A score whose noise limit
  is above 20 points can't catch anything, but it is never dropped silently:
  `baseline export` refuses it unless it is named with `--allow-noisy`, the
  baseline records it, and every run lists it under "not in the verdict" (in
  `final_scores.json`, the scorecard header and the console). A score named
  with `--allow-noisy` is left out even when the runs happened to agree, so a
  coarse score is not gated on a lucky streak; a name that is not a score of
  the baseline is refused. Every limit is also at least one item's worth, so
  a single flipped item is never a regression on its own.
- **The committed baseline** is five full runs of the AIML-3152 branch on key
  v1.5, after the review fixes, re-scored on key v1.7 (the business's
  answers: 3 topics, 4 event types, 20 field values). The agent was not given
  those answers, so some of its scores are lower than on key v1.6: event type
  82.8% (was 85.1), disposition 79.3% (was 83.6). The agent saves no field
  values (field recall and invented fields are 0 in every run), so the
  baseline is no evidence for the field-value scorer, which only its unit
  tests and the `extract()` golden runs exercise, and `value_accuracy` is not
  gated. A baseline from runs with fields filled, with `value_accuracy`
  gated, is AIML-3403. Quick-mode disposition is left out of the
  quick verdict: 9 topics, so one topic moves it 11 points, and it ranged
  44.4-77.8 over the five runs. Full disposition is 79.3% (20 to 24 of 29
  topics; stdev 6.0), so its limit is 17.9 points: a run at 17 of 29 or
  below is a REGRESSION, 18 is not. Three runs got 24, one 23 and one 20: in
  that last run the agent's first save left out all three topics of one case, the
  scripted rep's coverage reply ("I didn't get to that") then saved them as
  not discussed. Three runs alone had shown no spread and a 5-point limit,
  under which that run read as a REGRESSION.

Limits to keep in mind: the golden notes are written text sent as text turns,
not speech; quick mode (18 cases) only catches large drops, and leaves out
of its verdict whatever the baseline records there (today
disposition; field scores are compared, at 0% until the agent captures
fields); per-vertical
numbers rest on 15 cases each; faithfulness is judged by a model whose
agreement with a human reviewer has not been measured yet.

## The same eval on ADK's framework (`adk eval`)

`evals/adk_eval/` runs the golden set through ADK's own evaluation service
instead of the app's WebSocket. Our scores are registered as ADK custom
metrics, and ADK's built-in judge (`rubric_based_tool_use_quality_v1`) checks
the summaries against rubrics. It needs ADK's live evaluation, which the
pinned version (2.10.0, with `[eval]` in the dev group) has:

```powershell
uv run python -m evals.adk_eval.run quick
```

It loads the agent in-process (no app needed) and writes
`evals/runs/adk-<mode>-<time>/summary.json`. This is where audio-based testing
will go later; the WebSocket run above stays the regression gate.

## Scoring `extract()` directly (AIML-2929)

`evals/extract_eval/` sends each note straight to `extract()` (the text
extraction with a fixed schema, `app/extraction/`) -- no app, no live
conversation, so a run takes minutes. The record is scored with the same
scorer and judge as above and compared with the committed baseline.

```powershell
uv run python -m evals.extract_eval.run --model <model>                                   # golden set, 3 runs
uv run python -m evals.extract_eval.run --model <model> --set golden topup synthetic
uv run python -m evals.extract_eval.run --model <model> --repeats 1 --limit 10       # a first look
```

- Two models labelled the golden set (gemini-3.8-flash,
  gemini-3.1-pro-preview), so their scores may flatter them. The run refuses
  them unless `--allow-labelling-model` is passed, and the scorecard then says
  so.
- Evidence is given by sentence number (AIML-3152): the prompt shows the
  dictation as numbered sentences (each line, split where a sentence ends,
  run together as one text: one per line made event type worse), the model
  lists the numbers, and code copies those sentences into the
  record. The model never types evidence, so it cannot misquote it; a number
  that is not a sentence of the note is ignored (a run saves those as
  `ignored_lines`); a sentence number the model writes into its own text is
  removed. In a summary (the model's prose) every bracketed number goes,
  glued to a word or not, in range or not ("shared[1]", "asked [7]"). In a
  field (the rep's values) only a bracket whose numbers are all sentences of
  that note and that is not glued to a word, so "PO [1234567]" and "Model
  X[2]" stay, while a value whose bracketed numbers are all within the note's
  sentence count is lost: "Suite [2]" in a note of 2 or more sentences, "Qty
  [10-12] units" (left as "Qty units") in one of 12 or more (3 of the 90
  golden notes). A full stop after Mr, Mrs, Ms, Dr, e.g., i.e., vs.,
  approx. or sq. does not end a sentence, nor after "ft." when a lowercase
  word follows ("2,000 sq. ft. and needs heaters"; "Pool is 40 ft. Wants
  heaters." is two), nor after "no." when a number follows ("PO no. 4567");
  after "etc.", "a.m." or "p.m." it does. None of the 90 golden notes splits
  differently because of the sq., ft. and no. exceptions. Evidence can be no finer
  than a sentence: a note with no sentence end is one unit (30 of the 90
  golden notes, 27 of them under 20 words; 24 of the 30 discuss no planned
  topic), so citing it counts for any topic and the rep's whole note is the
  evidence. Splitting those on ";" or " - " would change 1 of the 30.
- A topic is `discussed` only if the sentences cited for it hold at least two
  different non-filler words, checked in code. That proves the words are the
  rep's, not that they are about the campaign ("Nothing on pools." passes);
  that judgement stays the model's and `over_claimed` measures it. The two
  words must sit in neighbouring sentences: "Pools. Interested." passes,
  "Lee. ... Pools." (one word from each of two sentences far apart) does
  not. The same holds for a code's sentences. Otherwise
  the topic is `unconfirmed` (the live flow would ask
  the rep), drops its evidence but keeps its summary (the question to the rep
  is built from it; the status marks it unverified), and scores as not
  discussed. The faithfulness judge sees those summaries too. The scorecard
  reports how many such questions a run would add.
- `over_claimed` is the share of not-discussed campaigns marked discussed.
  Disposition is n/a: the record carries the facts behind it, not a code.
  With `--dispositions` (AIML-3004) each discussed topic also gets a code from
  the agent's registry, with the sentences that state it; a code other than
  99 whose sentences fail the topic evidence's check (sentences of the note,
  two different non-filler words) becomes 99. That proves the words are the
  rep's, not that they state that outcome; whether the code is right is what the
  disposition score measures. Disposition is then scored and compared.
  99 is the fallback, so the scorecard also gives disposition where the key
  says 99 and where it says a real code, what answering 99 every time would
  score, and how many kept codes rest on the same sentences as the topic's
  evidence (one sentence can state both). The golden set scores 29 topics
  (key v1.7); three repeats at temperature 0 are near-identical, so read
  disposition as about 29 results, not 84.
- Field values are compared by what each field holds, not as one string
  (`field_value_agrees` in `evals/agent_eval/score.py`). U-01 "name | role |
  authority", U-06 "competitor | objection" and U-09 "action | owner | date"
  are compared part by part: a part the key fills must be in the answer's
  part at the same place when the answer has the field's "|" count; an
  answer with no "|" is read as a whole, each key part anywhere in it. An
  answer with another count (a part left out at the end, "send samples |
  rep"; name and role together before one "|") agrees if either reading
  does: in parts, padded or cut to the field's count, or as a whole. A key
  with fewer parts is compared on the parts it has.
  U-01's authority by its word (an added one is not held against the
  answer; the key's name and role are not read as one), and the key's
  "unknown" fails an answer that says orders, approves or neither; "GM" is
  "general manager"; an authority is read by its stem ("ordering" =
  "orders"), and one after a negation in the same clause is not said ("does
  not order", "not the one who orders"; "neither orders nor approves" is
  "neither"). When the answer's "|" count is off and the key's authority is
  "unknown", neither reading may say one ("Alex | orders" is wrong).
- U-04 and U-07 start with a category, matched however its words are joined
  or as a plural ("return / credit", "return-credit", "Order-placed",
  "missing items"; "mispick" also as "miss pick" / "mis-pick"). An answer
  that starts with a category must start with
  the key's ("order placed" is not "return/credit: order placed in error"
  nor "quote created for an order placed"), and not answer it "no" ("order
  placed? no"); a shortened category is none ("quote: $400" is not "quote
  created: $400"); an answer with no category (free wording) must hold the
  key's category, not negated, its "-ed" / "-ing" forms too ("fridges on
  back order", "faucets backordered", "door damaged"; "no damage" is not
  "damage"); an inflected word that starts an answer describes, it is no
  category ("damaged door on backorder" holds "backorder"). The key's detail must be in the answer, with every number it
  holds ("6 units" is not "units"). A key with no category (a U-07 issue no
  category fits) is held to the whole answer. A key that lists categories
  with commas and no colon ("backorders, mis picks, late trucks") holds one
  item per piece, each to be found, as with "; ", or the whole list in one
  answer item, every word of it. Only the key is split: an answer's items
  are its "; " parts, as the prompt asks ("return/credit, order placed in
  error" is not "order placed"). A comma
  after a single category starts its detail ("order placed, 12 doors"). The scorer's
  categories are the prompt's words (a test holds them together).
- U-01, U-04, U-07 and U-09 hold every item the note states, "; " between
  them: each key item must be matched by one answer item, in any order, and
  an extra item is not held against the answer. For U-01 that means a
  second contact is read on its own: "Alex | | unknown; Jordan | buyer |
  orders" is right for "Alex | | unknown" (Jordan's authority is not
  Alex's). An answer with more items than the key is counted ("more items
  than key" in the scorecard's per-field table, `extra_items` in the
  scores), so hedging shows instead of passing silently.
- A next step's action and an objection agree when every word of the key is
  in the answer, or the answer is shorter, two words or more, all the key's
  ("send" is not "send samples"); filler words dropped, a word's regular
  forms the same ("scheduling" = "schedule", "bringing" = "bring", "boxes" =
  "box", "adding" = "add"; an ending stays when no vowel is left before it:
  "bring", "thing"), the rep however written ("let me know" = "let rep
  know"). A key word negated on one side only fails ("do not send quote",
  "will not be able to send quote", "unable to send quote", "never, ever
  send quote" are not "send quote"); a negation of other words does not
  ("send quote, no rush"; "price not competitive" holds "price"). A
  negation covers the next two words that are not filler (it reaches past
  "be able", "ever") and stops at punctuation, unless it covered nothing
  before it ("never, ever"). Once the negations agree, the negation words
  are not compared ("not interested" = "no interest").
- The owner is "rep" when the rep does it: as the owner part, the rep alone
  ("me", "rep", "sales rep Sam", "Sam (rep)"), not negated or beside another
  owner ("Dana, not me", "Dana, cc rep" are not the rep); in an answer
  without parts, a rep who acts ("I", "we", "rep": in "call us back" the
  customer acts). "Back order" is "backorder" everywhere ("compressor back
  order", "supplier put back order on hold"), and a full stop is not part of
  a word.
- Known limits of the field rules: an answer with no "|" at all cannot tell
  a role from an authority, so with no role in the key "order desk clerk"
  reads as "orders". The stem is light: a few unrelated words meet
  ("news"/"new", "evening"/"even", "units"/"united", "add"/"ad"), and
  "agreed" is not "agree" (an "-ed" after "ee" stays, as in "need"). A
  negation reaches two words and the words named above, so a longer
  wording ("not at all likely to send") can escape it; "unable" is the only
  negating adjective read. "Back order" after a verb that goes with "back"
  ("sent it back order again") is read as "backorder" too. The category
  spellings are a fixed list (joined words, "-s"/"-es"/"-ies" plurals,
  "-ed"/"-ing" in free wording); a category reworded ("placed an order",
  "created a quote") is not read -- none in either golden run. U-04 is one
  of its four categories or null: an order to start later or one placed
  before the visit is null (the business's answer, AIML-3338; its topic
  code says it), and so is a quote the customer refused. U-01 is every
  customer person the rep spoke with, one item each; a person named but not
  reached is not a contact, nor is the front desk; when that leaves nobody,
  it is the person the visit was for. Known limit: when the rep met only
  someone with no name and no role and the person the visit was for was
  out, the two rules meet; on a made-up note of that kind the model is right
  (no U-01, a Meeting) 7 times in 10. Saying "nobody at all, not even someone
  unnamed" settles it but makes Meetings of one-line notes that name
  nobody (event type right 6 of 12 instead of 11 on the two such golden
  cases); the wording stays until a version fixes both. The field sheet's
  U-04 description still ends "or none" while the prompt says null;
  postprocess turns "none" into null, and a test shows the conflict until the
  sheet changes (AIML-3403).
- A run saves each settled record, not the model's raw reply; next to it,
  `rejected` keeps the sentence numbers and code the model gave for each
  check that failed, so a miss can be traced. `--rescore`
  re-scores those records against a changed answer key; a change to how a
  record is settled (the evidence check, the U-10 number rule) needs a fresh
  run.
- Each planned topic gets its short description (about 300 characters) from
  the campaign registry (the Campaign Topics export, repaired in code: a
  Replace All damaged its names), looked up by the account's vertical.
  `--no-descriptions` runs on titles only.
- The registry, the field catalog, the event types and the disposition codes
  are the reference data the app reads (AIML-3195): `--reference
  gs://<bucket>` or a local folder laid out like it, by default the bucket in
  `SELLNTELL_REFERENCE_BUCKET`. Their version ids go in `summary.json`, on the
  scorecard and on every saved row. See "Reference data" below.

## Updating the baseline (when a change is accepted as the new normal)

Run `full` three times, then export the scores (numbers only) to
`evals/baselines/golden_v1.json` and commit it with the change:

```powershell
uv run python -m evals.agent_eval.baseline export evals/runs/full-A evals/runs/full-B evals/runs/full-C --allow-noisy quick:faithfulness
```

If the export names another score as too noisy, add more runs first; pass
`--allow-noisy mode:metric` for it only as a deliberate choice.

## The golden data

The golden set contains customer notes and contact names, so it is not in the
repo. It lives in the access-controlled bucket `gs://sellntell-eval-np`
(project `prj-hds-np-data`; versioned; access limited to the eval team and
CI). Fetch the folder, then either place it at `evals/v1/` (git-ignored) or
point `SELLNTELL_EVAL_DATA` at it:

```powershell
New-Item -ItemType Directory -Force evals/v1 | Out-Null   # gcloud needs the folder to exist
gcloud storage cp "gs://sellntell-eval-np/golden_v1.7/*" evals/v1/
```

`golden_v1.7` is the answer key the committed baseline is scored on; with any
other version a run ends INVALID ("the golden set differs from the one the
baseline was made on").

The folder holds `golden_v1.evalset.json`, `universal_fields.csv` and
`vertical_fields.csv`. The field top-up (65 more real notes) and synthetic
(5 written cases) sets are in the same bucket, fetched next to it for the
`extract()` eval:

```powershell
gcloud storage cp -r gs://sellntell-eval-np/topup gs://sellntell-eval-np/synthetic gs://sellntell-eval-np/reference evals/
```

`reference/campaign_topics.csv` is the Campaign Topics export, the source of
the campaign registry's first version in the reference bucket.

## Reference data (AIML-3195)

`extract()`'s campaign registry, field catalog, event types and disposition
codes live in their own bucket, apart from the golden data, so the app's run
account can read them without reading the notes. Each kind is kept as numbered
versions, and `manifest.json` names the one in use. The commands never
overwrite a version; a hand overwrite by an account with write access would
show as a changed sha256 in the startup log and the eval summary, and stopping
it outright is an IAM change in hds-agent-infra:

```text
manifest.json                       {"campaigns": "v2", "catalog": "v1", ...}
campaigns/v1/campaign_topics.csv
catalog/v1/universal_fields.csv, vertical_fields.csv
event_types/v1/event_types.yaml     the types and the prompt's rule for choosing one
dispositions/v1/dispositions.yaml
```

The app loads them at startup (`SELLNTELL_REFERENCE_BUCKET`); a missing or
malformed file stops startup, naming the file. A new version is checked, then
uploaded, and is used from the app's next start:

```powershell
uv run python -m app.extraction.reference upload --store gs://<bucket> --campaigns <export.csv>
uv run python -m app.extraction.reference check --store gs://<bucket>
```

An invalid file is not uploaded, nor one over 5 MB (every instance downloads
every file at startup; the campaign export is about 0.5 MB). The manifest moves
only when the whole set it would name loads. Two uploads at once cannot undo
each other: the second to finish is refused and says to run again. `check` and
`upload` also print `NOTE:` lines for what they accept but you may want to fix
(campaign rows tagged with no known vertical, a title listed twice for one
vertical, codes that differ from the agent's own file). An `extract_eval` run
with `--dispositions` does not go on with such codes: it stops INVALID (exit 2)
before any call, as the outcome-code rule in the prompt names codes by meaning
and a test holds that rule to the repo's file. Any difference stops it, a cue
word too: the cues are printed in the prompt. The app has no such check yet;
it needs one before `extract()` is on the live path (AIML-3116). The first
upload needs all four (`--campaigns`, `--catalog <folder>`, `--event-types
reference_seed/event_types.yaml`, `--dispositions
app/voice_notes_agent/resources/dispositions.yaml`).

Going back (or forward again) is `set-version`, never a hand edit of
`manifest.json`; it has the same checks as an upload:

```powershell
uv run python -m app.extraction.reference set-version --store gs://<bucket> --kind campaigns --version v1
```

The commands use your own Google login: with none, or an expired one, they say
to run `gcloud auth application-default login`; with no access (403) they say
which access the account needs. Uploads and `set-version` need write access, and
permission to overwrite `manifest.json` (`storage.objects.delete`);
the app's run account has read access only.

Rolling out. Each instance reads the manifest once, when it starts, and logs
`Reference data loaded: ...`; until every instance has restarted, some serve
the old versions (each record carries the versions it used). To put an upload
or a `set-version` in use everywhere, start a new revision right after it. The
service is managed by hds-agent-infra, so do not change it with `gcloud run
services update`: the next infra apply would undo that. Instead, the person who
ran the upload or `set-version` opens a pull request in hds-agent-infra that
changes `SELLNTELL_REFERENCE_ROLLOUT` in `apps/sell-n-tell/app.yaml`, under that
environment's `env`:

```yaml
    env:
      SELLNTELL_REFERENCE_ROLLOUT: campaigns-v2
```

Merging it applies the change, and the changed template starts a new revision
(a redeploy of the same image may not). Any new value works (the app does not
read it); naming what changed keeps the revision history readable. The old
revision serves until the new instances have started. Both commands print this reminder after a change.

Failing closed. An instance that cannot load the data (setting missing, no
read access, a file missing or malformed, the bucket unreachable for 20 s of
retries) does not start; there is no last-known-good copy. On purpose: an
instance serving other data than the rest, or none, is harder to see than one
that does not start. Instances already running are not affected, and a wrong
version that loads (both commands refuse one that does not) is undone with
another set-version before the next deploy. Every environment
the image deploys to needs its own bucket, the run account's read access and
`SELLNTELL_REFERENCE_BUCKET`; today only dev has them. Deploying this image to
another environment waits on AIML-3446 for that environment: without them the
new revision does not start and traffic stays on the old one.

Do not copy the golden data anywhere else. Without it, `run` stops with a
message saying where it looked, and the data-dependent unit tests skip.

## Unit tests

`uv run pytest tests/` runs the scoring tests with no model or network.

The tests that need the golden data -- including "a perfect record scores 100%
on all 90 cases", the 90- and 18-case checks and the field priorities -- run
only where the data has been fetched (above). Elsewhere, including CI today,
they skip; fetch the data before relying on a green run.

No example in the app (the extract() and agent prompts, Python and YAML),
the scorer, this README or a test may be a golden case's own words: an
example that is teaches the answer it is graded on. The check reads every
quoted string (either quote) against the key values, and every line
(comments, multi-line strings, YAML) for a key's contact, competitor or
next-step owner name (as written, in Title Case or capitals, with "'s"; a
name of two words or more in any case -- a one-word name in lower case is
not read, as several are also words, nor the voice agent's skip intent's
word as the first word of a Python comment outside `app/extraction/`) and
five words in a row from a note.
It prints file, line and case ids, never the line, the note or the value.
The eval runners (`evals.extract_eval.run`, `evals.agent_eval.run`), which
need the golden set anyway, run it before any model call and stop INVALID
(exit 2) on a hit, so a prompt change is checked without anyone
remembering. To run it alone (`tests/test_golden_wording.py` runs it too,
and skips without the data); `--require-data` exits 2 when the golden set
is missing, for use as a gate:

```powershell
uv run python -m evals.golden_wording
uv run python -m evals.golden_wording --require-data
```
