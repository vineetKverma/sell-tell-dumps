# Decisions

Every meaningful decision made while changing this code: what was decided,
why, and what was given up for it. Read this before changing something that
looks odd. Most odd-looking things here are deliberate, and the entry says
what broke when it was done the obvious way.

**Adding an entry.** Add one whenever a change picks a library or version,
accepts a trade-off, chooses between two designs, or reverses an earlier
decision. Append it to the right section with the next free number; never
renumber. When a decision is reversed, leave the old entry, set its status to
**Superseded by D-nn**, and write the new one. Keep each entry to the five
fields below.

| Field | Meaning |
|---|---|
| When | Date and/or ticket |
| Decision | What was chosen |
| Why | The evidence or reason |
| Trade-off | What was accepted in return, and what would make us revisit it |
| Where | Files that carry it |

The lesson behind many of these: **a prompt rule cannot beat a structure
pointing the other way.** Six behaviour fixes in this project were structural
(a schema field, a code, a gate) and worked. The prompt-only attempts were
measured and failed, or cost other scores.

---

## A. Product scope and conversation design

### D-01 · One flow: implicit. Guided is retired
- **When:** 2026-08-18 (Jeremy: the FAR research group chose implicit) · AIML-2751
- **Decision:** Keep only the implicit flow (the rep dictates freely, the agent
  extracts everything in one tool call). Delete `tools_guided.py` and
  `agent_guided.py`.
- **Why:** The research group chose implicit. Guided also implemented every
  rule a second time, and about half of PR #5's review findings came from the
  two copies disagreeing.
- **Trade-off:** The guided code survives only in the tag `archive/guided-flow`
  (`9433908`). Its lessons were copied into `change-log.md` so they are not
  lost with it.
- **Where:** `app/voice_notes_agent/`, `app/static/js/app.js`

### D-02 · The whole CRM record is the arguments of one tool call
- **When:** Implicit flow design
- **Decision:** The agent calls `stage_visit_notes(event_type,
  executive_summary, raw_transcript_backup, topics)` once with the full record.
  A correction is another full call.
- **Why:** One call is one record to validate, read back and commit, and the
  eval can score it by comparing tool arguments with the answer key.
- **Trade-off:** Arguments arrive malformed at times, so `_normalize_topics`
  repairs them. Adding 20 must-capture fields to this call would make that
  worse, which is why extraction is moving to a text call (D-50).
- **Where:** `tools.py`, `notes_workflow.py`

### D-03 · Staging, coverage and commit run in-process; no REST API
- **When:** Contract-simplification pass, after PR #5
- **Decision:** The tools call `notes_workflow` directly. There is no REST
  stage/commit endpoint and no HTTP loopback into the same process.
- **Why:** The loopback added timeouts and retries for no benefit, and each
  rule lived in two or three places. `notes_workflow` is now the one place.
- **Trade-off:** Nothing outside the process can stage or commit. Tests call
  `notes_workflow` directly instead of over HTTP.
- **Where:** `tools.py`, `notes_workflow.py`, `main.py` (module docstring)

### D-04 · One universal disposition registry; `campaign_type` is inert
- **When:** Contract-simplification pass
- **Decision:** One registry (codes 1–10 and 99) for every call. `campaign_type`
  is accepted and stored in session state but nothing reads it.
- **Why:** Per-campaign subsets withheld codes that real conversations need
  (`renewals` lacked 1 and 4, measured live). In the source data the campaign
  is carried by the topic names anyway.
- **Trade-off:** No per-campaign rules. The value still flows end to end, so
  per-campaign rules can be added later without a contract change.
- **Where:** `resources/dispositions.yaml`, `notes_workflow.py`, `main.py`

### D-05 · Prompt text and the registry live in YAML, not Python strings
- **When:** Contract-simplification pass
- **Decision:** The agent's rules are in `resources/behavioral_rules.yaml`, the
  registry in `resources/dispositions.yaml`, both loaded once at import.
- **Why:** Reviewable as text, and editable without touching code paths.
- **Trade-off:** A YAML change is still a behaviour change and has to be
  measured like code (D-31).
- **Where:** `resources/`, `agent.py`, `notes_workflow.py`

### D-06 · Code 99 "Outcome not covered" is a real, selectable code
- **When:** AIML-2698 (change-log Batch 6)
- **Decision:** Add code 99 to the registry and present it as a normal choice.
  `stage_notes` sets `needs_manual_review` itself whenever it sees 99.
- **Why:** Filling a field is an argmax over the allowed values. A prompt asking
  the model to flag "none fits" failed in 6 of 6 runs. Putting the escape hatch
  inside the set fixed it: 99 when nothing fits, never when a real code does.
- **Trade-off:** 99 records need a human. The flag is set on the server so
  every caller agrees.
- **Where:** `dispositions.yaml`, `notes_workflow.stage_notes`

### D-07 · A skipped topic counts as covered only after the rep was asked
- **When:** AIML-2698 (change-log Batch 4)
- **Decision:** A `discussed=false` row counts as coverage only on a re-stage
  (`allow_skips = previous is not None`). The rule is stored on the record so
  the commit gate applies the same rule.
- **Why:** On the first call the model marked topics skipped on the rep's behalf
  and bypassed the coverage reminder. A re-stage proves the rep was asked.
- **Trade-off:** Any flow that stages only once deadlocks on a skip. Guided did
  (observed live), so it had an exemption; the exemption left with guided.
  A new flow must prove the rep was asked before getting one.
- **Where:** `notes_workflow.stage_notes`, `compute_missing_topics`, `commit_notes`

### D-08 · A summary is optional; never invent a skip reason
- **When:** AIML-2698 (Batch 4)
- **Decision:** `executive_summary` is optional on a topic. If the rep gives no
  reason for a skip, the summary stays empty.
- **Why:** A required summary on a skipped topic produced "due to time
  constraints", which the rep never said. A required field is a place to
  invent.
- **Trade-off:** Some records carry empty summaries.
- **Where:** `schemas.py`, `behavioral_rules.yaml`

### D-09 · A correction re-stages under a new id; the old record is superseded
- **When:** AIML-2703
- **Decision:** Each correction stages a new record and marks the previous one
  `superseded_by`, instead of editing or deleting it.
- **Why:** A commit against the old record can then say what happened and
  point at the replacement, rather than failing as if it never existed. The
  readback reports only what changed.
- **Trade-off:** More records in memory per session, removed by the prune task
  (D-12).
- **Where:** `notes_workflow.stage_notes`, `commit_notes`, `build_change_confirmation`

### D-10 · Commit is idempotent and the committed record is kept
- **When:** PR #5 / AIML-2703
- **Decision:** A second commit for the same session returns the first result.
  The committed record stays in `_STAGED_NOTES` so it can answer that retry.
- **Why:** The Live model sometimes re-invokes a tool. Without the guard, one
  visit produced two records.
- **Trade-off:** One record per committed visit stays in memory until the TTL
  prune removes it.
- **Where:** `notes_workflow.commit_notes`, `prune_stale_staged_notes`

### D-11 · Two gates before a save: the readback was spoken, and the rep replied
- **When:** AIML-2698 onwards
- **Decision:** `commit_visit_notes` refuses unless (a) the agent spoke the real
  `confirmation_text` after staging and (b) a new finished rep turn arrived
  after that.
- **Why:** The native-audio model sometimes answers its own "does that sound
  right?" and saves. That is decoding non-determinism, and wording did not
  stop it. A count of real turns does.
- **Trade-off:** Extra state per session (D-13). A blocked commit costs one
  more exchange.
- **Where:** `tools.commit_visit_notes`, `turn_guard.py`, `main.py` (downstream loop)

### D-12 · In-memory records are pruned on a timer and on disconnect
- **When:** AIML-2807 / AIML-2743
- **Decision:** A background task evicts stale staged and committed records
  every 5 minutes (TTLs from env), and disconnect cleans the session's
  entries. The staged record is also written to session state so a restart
  can rehydrate it.
- **Why:** The dicts only ever grew. Nothing survived a restart.
- **Trade-off:** The in-memory copy is still the working copy. Session state is
  the backup.
- **Where:** `main.py` (`lifespan`, `_periodic_staged_notes_prune`), `notes_workflow.py`, `tools.py`

### D-13 · `turn_guard` uses a process-local dict, not ADK session state
- **When:** AIML-2698
- **Decision:** Turn counts live in plain dicts keyed by session id, written by
  `main.py` and read by the tools.
- **Why:** In live mode, `ToolContext.state` does not see changes made to the
  `Session` from `main.py`'s event loop. Every commit read a stale baseline
  and was blocked forever.
- **Trade-off:** Correct only on one instance, and the dicts need explicit
  cleanup. Moving to Vertex sessions does not fix this, because it is not ADK
  state.
- **Where:** `turn_guard.py`

### D-14 · Watchdog nudges when the model goes silent
- **When:** AIML-2698 / demo hardening
- **Decision:** If the model owes a readback or a closing line and stays silent
  for 2.5 s, `main.py` injects a nudge. At most 4 per session.
- **Why:** The native-audio model sometimes closes its turn with no output right
  after a tool call, leaving dead air the rep cannot unstick.
- **Trade-off:** More session state and timing logic. The cap keeps a wedged
  session from being spammed.
- **Where:** `main.py` (`downstream_task`), `turn_guard.needs_readback_nudge`

### D-15 · List only the planned topics the rep discussed
- **When:** AIML-2928
- **Decision:** The prompt says to add a topics entry only for a campaign whose
  offer or products the rep talked about, and leave the rest out so the tool
  reminds the rep. An empty list is accepted when topics were planned.
- **Why:** The old wording ("extract a disposition for EACH planned topic")
  made the agent mark 65% of never-mentioned campaigns as discussed. With the
  other AIML-2928 changes, topic status went from 48.7% to 75.4%.
- **Trade-off:** Coverage of undiscussed topics now depends entirely on the
  reminder, which made the coverage matcher load-bearing (D-17).
- **Where:** `behavioral_rules.yaml`, `agent.py`, `tools.py`, `schemas.py`

### D-16 · An empty record is refused when nothing was planned
- **When:** AIML-2928 (review rounds 1 and 2)
- **Decision:** `topics=[]` is accepted only when the session has at least one
  non-blank planned topic.
- **Why:** With no plan, nothing is missing, so an empty record would save. A
  blank label (`""`) must not count as a plan either, because the coverage
  check skips it.
- **Trade-off:** None found.
- **Where:** `tools.stage_visit_notes`

### D-17 · A planned topic is covered only by a row with its own label
- **When:** AIML-2928 (review round 5)
- **Decision:** Coverage matching ignores case and spacing only. The old
  two-way substring fallback is gone. The harness mirrors the same rule.
- **Why:** Under D-15 the agent adds off-plan subjects as their own rows. An
  off-plan "Plumbing leak" would have covered the planned "Plumbing", so the
  rep would never be asked and the topic would save with no outcome.
- **Trade-off:** If the model paraphrases a planned label, the rep gets an extra
  reminder about a topic they already covered. The prompt asks for the exact
  label; the next measured run must check reminder counts.
- **Where:** `notes_workflow.compute_missing_topics`, `evals/agent_eval/drive.py`

### D-18 · The agent keeps the earlier event-type rule
- **When:** AIML-2928, 2026-10-14 to 2026-10-16
- **Decision:** The agent's prompt says a person "met or spoken with, by name or
  by role" makes a Meeting. The business rule (a business conversation with a
  customer contact is a Meeting; front desk only is an On-site visit) lives in
  the answer key (v1.4) and in `extract()`.
- **Why:** Every wording of the business rule tried in the agent's prompt
  lowered topic status and faithfulness over three full runs; one made the
  agent over-claim campaigns.
- **Trade-off:** About 8 golden cases count against the agent by design: 7
  unnamed interactions and 1 front-desk-only visit. Stated in `evals/README.md`.
- **Where:** `behavioral_rules.yaml`, `tools.py`, `evals/README.md`

### D-19 · Drop the "after a reminder" clause from the topics rule
- **When:** AIML-2928 (`adeec4c`)
- **Decision:** No extra wording about what to add after a reminder in the
  topics rule. The BRANCH section of the prompt already covers it.
- **Why:** Measured over three full runs: the clause made the agent file
  off-plan talk under planned campaign labels, and disposition and
  faithfulness fell in every run.
- **Trade-off:** One hard rule ("A not-discussed planned topic must be marked
  discussed=false") still reads against "leave it out" on the first record.
  Left as is, because changing it needs another measured run.
- **Where:** `behavioral_rules.yaml`

### D-20 · Code 1's cue words "interested" and "send a quote" are removed
- **When:** AIML-2928
- **Decision:** Code 1 (Create Opportunity) is cued only by clear buying intent.
- **Why:** Those cues pulled interest-only calls to code 1 against the "use 99"
  guidance: 17 of 47 disposition misses in the AIML-2702 baseline.
- **Trade-off:** A genuine opportunity described only as "interested" may now
  get 99 and a human review.
- **Where:** `resources/dispositions.yaml`

---

### D-59 · A near-match coverage hit is logged once, at INFO, as an upper bound
- **When:** AIML-2928 (PR #11 review)
- **Decision:** When a staged row nearly matches a planned topic that still
  counts as missing (one label contains the other), log it at INFO, once per
  pair per visit. The pairs logged are kept on the staged record.
- **Why:** Exact-label coverage (D-17) makes a paraphrased label ("MF Pools"
  for "MF Pools 26") count as missing, and production should show how often.
  A WARNING on every save overcounted and was noisy.
- **Trade-off:** A real off-plan row ("Plumbing leak" beside a planned
  "Plumbing") looks the same, so the count is an upper bound on paraphrases.
  Each hit is also a reminder the rep may not have needed. A spoken fallback
  waits until the log shows it matters.
- **Note:** The pairs are stored as a sorted list of [planned, staged] lists, not
  a set: the record is persisted to session state as JSON and rehydrated
  after a restart, so it must be JSON-safe (tested by a round trip).
- **Where:** `notes_workflow.near_matches`, `log_near_matches`, `stage_notes`

### D-60 · A correction is read back as what the rep said
- **When:** AIML-2928 (PR #11 review)
- **Decision:** After a reminder, a skipped planned topic reads "noted that you
  didn't get to X"; a correction from skipped to discussed reads "added an
  outcome for X: …"; the opposite correction reads "noted that you didn't get
  to X" with no separate summary clause. A planned topic is never called "a
  new topic".
- **Why:** The old text said "added a new topic, X, as no outcome yet", which is
  wrong on both counts and, under D-15, is heard on most visits.
- **Trade-off:** It is spoken text the model also reads back. The harness never
  makes these corrections, so no eval run covers them.
- **Where:** `notes_workflow.build_change_confirmation`

## B. Runtime, platform and libraries

### D-21 · Gemini Live native audio for the conversation
- **When:** Project start
- **Decision:** `gemini-live-2.5-flash-native-audio` through ADK's live runner
  (`VOICE_NOTES_AGENT_MODEL` overrides it).
- **Why:** Hands-free voice with transcripts both ways, server-side turn
  detection and session resumption come with the API.
- **Trade-off:** The model cannot answer a plain text request, so it cannot be
  evaluated with ordinary tools (D-41). It also needs `turn_guard` and the
  watchdogs (D-11, D-14), and temperature 0.1 / top_p 0.8 to keep its tool
  calls steady.
- **Where:** `agent.py`, `main.py` (`run_config`)

### D-22 · ADK 2.10.0, pinned exactly; `requirements.txt` removed
- **When:** AIML-2928
- **Status:** The `[gcp]` extra is replaced by D-57.
- **Decision:** `google-adk[gcp]==2.10.0` in `pyproject.toml`, `[eval]` in the dev
  group, `uv.lock` as the lockfile. `pyproject.toml` and `uv.lock` change only
  through uv, never by hand.
- **Why:** 2.10 has live evaluation (ADK's eval can run the agent); 2.1.0 has
  none. `[gcp]` brings `google-cloud-aiplatform`, which the Agent Engine
  session service needs at startup. One pin keeps every branch on one
  version.
- **Trade-off:** The Dockerfile still runs `pip install .`, so the image does not
  use the lockfile and transitive dependencies can float. Handed to the team.
- **Where:** `pyproject.toml`, `uv.lock`, `Dockerfile`

### D-23 · Sessions in Vertex AI Agent Engine; the server mints session ids
- **When:** AIML-2743
- **Decision:** `VertexAiSessionService` replaces `InMemorySessionService`.
  `POST /api/sessions` creates the session, seeds the planned topics into its
  state and returns the id.
- **Why:** In-memory sessions vanished on every restart. The Vertex service
  rejects client-supplied ids, so the server has to create the session first.
- **Trade-off:** A round trip before every dictation. The Agent Engine is
  borrowed until the project has its own.
- **Where:** `main.py` (`create_session_endpoint`, session service setup)

### D-24 · Session events are written in the background, in order
- **When:** AIML-2743 onwards
- **Decision:** `NonBlockingVertexAiSessionService` updates the in-memory session
  at once and writes each event to Vertex in a background task, chained per
  session so events arrive in order.
- **Why:** ADK awaits each write inline. At 7–10 s per round trip that stalled
  the audio loop by up to 1.5 minutes and overflowed the Live buffer ("1011
  data sent too fast").
- **Trade-off:** It is a hand copy of ADK's write path, so it must follow ADK by
  hand: the metadata keys (D-25), stripping `part_metadata`, and ADK 2.10's
  single retry on a 429 (logged as a warning: the 1 s wait delays every event
  behind it in the session's chain, so a visit's last events could miss the
  disconnect flush under sustained 429s; cut the wait on disconnect if the log
  shows it happening). Known gap: disconnect flushes every session's pending
  writes with a 5 s timeout, which can cancel other sessions' writes (ticket to
  raise).
- **Where:** `main.py` (`NonBlockingVertexAiSessionService`), `voice_notes_agent/rate_limit.py`

### D-25 · Session metadata keys match ADK's private names
- **When:** AIML-2928
- **Decision:** Use `_compaction` and `_usage_metadata`, copied from ADK (they are
  private, so not imported), with a test that they still match.
- **Why:** With the old names (`adk_compaction`, …) the data was stored but never
  restored when a session was reloaded.
- **Trade-off:** Breaks silently if ADK renames them; the test catches it.
- **Where:** `main.py`, `tests/test_session_metadata_keys.py`

### D-26 · Gemini Live credentials are pre-warmed at import
- **When:** Live-latency work
- **Decision:** `agent.py` builds the Live client with already-refreshed
  credentials at import, and `live_credentials.start_background_refresh` keeps
  them fresh.
- **Why:** `google-genai`'s live `connect()` fetches and refreshes credentials
  synchronously inside async code, freezing the whole event loop for 5–11 s per
  connection. A valid credential skips both calls.
- **Trade-off:** One blocking fetch at startup. It must happen in `agent.py`,
  because `main.py` imports the agent before any of its own code runs.
- **Where:** `voice_notes_agent/live_credentials.py`, `agent.py`, `main.py` (`lifespan`)

### D-27 · The BigQuery analytics plugin is off by default
- **When:** Contract-simplification pass
- **Decision:** ADK's `BigQueryAgentAnalyticsPlugin` replaces the hand-written
  BigQuery writer, but `BQ_ANALYTICS_ENABLED` defaults to `false`.
- **Why:** Its first-use setup runs synchronously when a live run starts and
  added about 40 s to every connection (0.2 s without it).
- **Trade-off:** No durable audit trail until a replacement lands. The proposal
  is managed log sinks to BigQuery (architecture proposal, change 10).
- **Where:** `main.py`

### D-28 · One WebSocket per session id, enforced by an in-process lock
- **When:** AIML-2806
- **Decision:** A second connection for a session id that is already live is
  refused at once (`session_busy`, close code 4409).
- **Why:** Two connections driving one Live session fail upstream with an opaque
  `APIError 1000`.
- **Trade-off:** The lock is in process memory, so it is correct only while Cloud
  Run runs one instance (`max-instances=1`). Scaling out needs a shared lock
  (Redis `SET NX` or a Firestore transaction).
- **Where:** `main.py` (`_acquire_session_slot`, `websocket_endpoint`)

### D-29 · Planned topics come from `POST /api/sessions`, not the WebSocket
- **When:** PR #10 review round 3
- **Decision:** The session's state, seeded by the POST, is the only source of
  planned topics. The WebSocket's `planned_topics` query value is only logged.
- **Why:** Two sources could disagree, and a list with commas does not survive a
  comma-separated query string (34 real titles contain commas).
- **Trade-off:** The query parameter is still in the signature for the current
  browser client. AIML-2962 removes it.
- **Where:** `main.py`, `app/static/js/app.js`, `evals/agent_eval/drive.py`

### D-30 · Static files are versioned in the URL and served `no-store`
- **When:** Demo hardening
- **Decision:** `index.html` loads `app.js?v=N`, which imports its modules with
  their own versions. `main.py` sends `Cache-Control: no-store` for `/static`.
- **Why:** Browsers kept running old code after a change, even when the file on
  disk was right.
- **Trade-off:** Bump the version of every file you change.
- **Where:** `app/static/`, `main.py` (`_no_store_static`)

---

### D-57 · `google-adk` without the `[gcp]` extra
- **When:** AIML-2928 (PR #11 review)
- **Decision:** `google-adk==2.10.0` plus `google-cloud-aiplatform[agent-engines]`
  (what the Agent Engine session service needs), instead of `google-adk[gcp]`.
- **Why:** `[gcp]` pulled 19 packages the app never imports (Bigtable, Spanner,
  Pub/Sub, Speech, Model Armor, Discovery Engine and others). Two full runs of
  the same code, with and without the change, behaved the same (disposition
  one topic apart, reminders 71 vs 75, no silent cases).
- **Trade-off:** A feature that needs one of those services adds that package
  explicitly. The Dockerfile's `pip install .` still ignores `uv.lock` (D-22).
- **Where:** `pyproject.toml`, `uv.lock`

### D-61 · The planned-topics prompt block lives in its own module
- **When:** AIML-2928 (PR #11 review)
- **Decision:** `prompt_blocks.format_planned_topics_block` holds the block;
  `agent.py` imports it and the prompt tests import it directly.
- **Why:** The test had to extract the function from `agent.py` with
  `exec(compile(...))`, because importing `agent.py` builds the live client.
  Org guardrails ban `exec`. The rendered text is byte-identical to the
  measured version (checked).
- **Trade-off:** None.
- **Where:** `app/voice_notes_agent/prompt_blocks.py`, `agent.py`,
  `tests/test_prompt_rules.py`

## C. Evaluation

### D-31 · Every prompt or behaviour change is measured before it is kept
- **When:** AIML-2702 onwards
- **Decision:** A change to the prompt, the tool schema text or a gate is kept
  only after full runs on the golden set (3 runs) show it beats the baseline
  beyond run-to-run noise without lowering another score.
- **Why:** Several plausible wordings made things worse (D-18, D-19). Only
  measurement told them apart.
- **Trade-off:** About 1.5 hours per 90-case run.
- **Where:** `evals/agent_eval/`, `evals/baselines/golden_v1.json`

### D-32 · A new golden set, labelled by models and cross-checked
- **When:** AIML-2898
- **Decision:** 90 real FAR notes, 15 per vertical, stratified by outcome.
  Labelled by two independent builds with the models' roles swapped, and a
  judge model settles disagreements. Items the builds disagree on are marked
  contested and not scored. No human review step.
- **Why:** No ground truth fitted the new requirements (topic registry,
  verticals, must-capture fields). Two swapped builds catch one model's quirks
  without months of hand labelling.
- **Trade-off:** The key reflects gemini-3.8-flash and gemini-3.1-pro-preview,
  which flatters those models when they are measured. Measuring a model that
  did not label is required (D-52).
- **Where:** `evals/dataset/`, `gs://sellntell-eval-np/`

### D-33 · The key says "not stated" explicitly
- **When:** AIML-2898
- **Decision:** Every must-capture field in the key is a value or an explicit
  "not stated".
- **Why:** That is what lets the eval count a filled-in field the rep never said
  as invented, rather than as a missing label.
- **Trade-off:** Larger labels.
- **Where:** golden set, `evals/agent_eval/score.py`

### D-34 · Customer data never enters the repo
- **When:** PR #10 review (blocking)
- **Decision:** The golden set lives in `gs://sellntell-eval-np` (versioned,
  uniform access, public access prevented). `evals/v1/` is git-ignored. The
  branch was squashed so no commit holds the data.
- **Why:** The notes contain customer and contact names.
- **Trade-off:** Data-dependent tests skip where the data is not fetched,
  including CI (AIML-2957).
- **Where:** `.gitignore`, `evals/README.md`

### D-35 · The harness drives the running app over its own contract
- **When:** AIML-2702
- **Decision:** `POST /api/sessions`, then the WebSocket with text turns. A
  scripted rep sends the note, answers each reminder with "I didn't get to
  that", then says "Save it". The last `stage_visit_notes` call is scored.
- **Why:** The live-audio model cannot answer a plain request, and ADK 2.1.0 had
  no live evaluation. This tests the real agent, guards and session service
  with no dependency change.
- **Trade-off:** Text turns, not speech, so mishearing is not tested. An audio
  tier is planned once recordings exist.
- **Where:** `evals/agent_eval/run.py`, `drive.py`

### D-36 · Custom scoring functions, not ADK's trajectory match
- **When:** AIML-2702
- **Decision:** Plain Python scorers written with ADK's custom-metric signature.
- **Why:** Trajectory match compares every argument character by character,
  including free-text summaries, so it can never pass. The same scorers now
  register in ADK's own eval unchanged.
- **Trade-off:** We own the scoring rules and their tests.
- **Where:** `evals/agent_eval/score.py`, `evals/adk_eval/metrics.py`

### D-37 · Noise is measured, and only changes beyond it count
- **When:** AIML-2702 (and PR #10 review)
- **Decision:** The baseline is 3 full runs. A metric is gated only by a change
  beyond its measured noise. A metric whose noise is above 20 points in a mode
  is left out of that mode's verdict, but only if the baseline records it
  (`--allow-noisy`). Today that is faithfulness in quick mode (disposition
  since D-58).
- **Why:** On 18 quick cases one topic moves disposition 11 points, so a gate
  there could never fail. Requiring the baseline to record it stops a metric
  being dropped silently.
- **Trade-off:** Quick mode only catches large drops.
- **Where:** `evals/agent_eval/baseline.py`

### D-38 · Runs that cannot measure anything are INVALID, not scored
- **When:** AIML-2702, PR #10 review, AIML-2929
- **Decision:** A run is INVALID (exit 2) if more than 10% of calls failed, if
  the golden set's checksum differs from the baseline's, if cases are missing,
  or if no case was scored.
- **Why:** A 100%-failed run once looked like a regression. Infrastructure
  failures say nothing about the model.
- **Trade-off:** A flaky environment produces no number at all, by design.
- **Where:** `evals/agent_eval/run.py`, `evals/extract_eval/run.py`

### D-39 · The dataset checksum ignores line endings
- **When:** PR #10 review (blocking)
- **Decision:** `cases.dataset_sha256` hashes the file with `\r\n` turned into
  `\n`.
- **Why:** A Windows checkout and a Linux checkout gave different hashes, so
  every Linux run was INVALID.
- **Trade-off:** None.
- **Where:** `evals/agent_eval/cases.py`

### D-40 · Runs are written as they go; a re-score never overwrites a run
- **When:** PR #10 review rounds 1–2
- **Decision:** Each case is appended to `run1.jsonl` when it finishes. A
  re-score writes to `<run>/rescore-<mode>/`.
- **Why:** A crash lost a 90-minute run. A `quick --rescore` of a full run once
  cut its file from 90 cases to 18.
- **Trade-off:** One more folder per re-score; `baseline export` takes it.
- **Where:** `evals/agent_eval/run.py`

### D-41 · ADK's own eval is kept as a second runner
- **When:** AIML-2928
- **Decision:** `evals/adk_eval` runs the same golden cases through ADK's
  `LocalEvalService` in-process, with our scorers registered as custom metrics
  and ADK's rubric judge on top. One live session at a time.
- **Why:** ADK 2.10 can drive the live agent without the app. Running four at
  once timed out on the opening handshake.
- **Trade-off:** Two runners to keep in step. The WebSocket harness stays the
  gate because it tests the app as deployed.
- **Where:** `evals/adk_eval/`

### D-42 · Faithfulness is judged by a model, and self-judging is marked
- **When:** AIML-2702, AIML-2929
- **Decision:** An LLM judge checks that summaries say only what the rep said. A
  run where the judge is also the model under test is marked as such.
- **Why:** No rule-based check can tell a faithful paraphrase from an invention.
- **Trade-off:** The judge's agreement with a human reviewer has not been
  measured.
- **Where:** `evals/agent_eval/judge.py`

### D-43 · Answer-key fixes are scripted, versioned and re-score only
- **When:** AIML-2929
- **Decision:** Each correction to the key is a script that refuses a key it was
  not written for, writes a new version with a manifest of changed ids, and is
  applied by re-scoring saved runs, not re-running them.
  - v1.2: event types by the approved rule (17 cases)
  - v1.3: U-02 "spoke with contact" (21 cases)
  - v1.4: front desk only is an On-site visit (HS-007); HL-011 contested
- **Why:** A blank event type had been read by the scorer as "no person", which
  was wrong for half the misses. Keys must change traceably, and old runs must
  stay comparable.
- **Trade-off:** Several key versions in the bucket; the README names the one
  the baseline uses.
- **Where:** `evals/dataset/fix_*.py`, `gs://sellntell-eval-np/golden_v1.*`

### D-44 · A field is filled when the note clearly shows it
- **When:** AIML-2929
- **Decision:** The rule for must-capture fields: filled when the note clearly
  shows it, blank when filling it would be a guess. U-02 becomes "spoke with
  contact" where the rep clearly spoke with someone, and the scorer accepts
  target or alternate against it.
- **Why:** U-02 is Priority 1 ("capture on every call"), but reps never write
  "I spoke with the target"; they write "Rachel said…". The earlier
  verbatim-quote rule was our own labelling instruction, not a business
  requirement.
- **Trade-off:** Target vs alternate usually cannot be scored. The business can
  overrule it; that is a re-score.
- **Where:** `evals/dataset/fix_contact_outcome.py`, `evals/agent_eval/score.py`

### D-45 · "Discussed" means the rep talked about the campaign's offer or products
- **When:** AIML-2898 labelling; Suresh's steer
- **Decision:** A planned campaign is discussed only when the rep talks about
  its offer or products, not merely the visit or the customer.
- **Why:** If any visit counted, topic status would be meaningless. It is how
  the golden set is labelled.
- **Trade-off:** Needs the campaign's description to judge; most real titles are
  not in the registry (D-55).
- **Where:** golden set, `behavioral_rules.yaml`, `app/extraction/extract.py`

### D-46 · Failed calls are left out of scores; bad replies are misses
- **When:** AIML-2929 review rounds 1, 3 and 4
- **Decision:** In the `extract()` eval, a failed call (network, quota, a bad
  setting) and an internal error after a valid reply are left out of the scores
  and count towards INVALID. A reply that does not parse into the schema is
  the model's miss and is scored like an agent that never staged.
- **Why:** Failures outside the model must not move the means, but a model that
  answers badly must not hide behind "error".
- **Trade-off:** Three error kinds to keep apart in the runner.
- **Where:** `app/extraction/extract.py` (`ExtractResult.error_kind`), `evals/extract_eval/run.py`

### D-47 · Re-run the code review after each batch of fixes
- **When:** AIML-2928 / AIML-2929, five review rounds
- **Decision:** After fixing a round of review findings, review the branch
  again before raising the PR.
- **Why:** Every round found real issues, and several were introduced by the
  previous round's fixes (the round-3 error split, the round-3 top-up loader,
  the coverage matcher made load-bearing by D-15).
- **Trade-off:** Review time per round.
- **Where:** `docs/AIML-2929-review-findings.md`

---

### D-58 · A metric's limit is never finer than one item
- **When:** AIML-2928 (PR #11 review)
- **Decision:** The baseline records how many items each rate is computed over,
  and a run's limit is at least one item's worth (100 / items, plus a hair).
  "Too noisy to gate" is still judged from the run-to-run spread alone.
- **Why:** Three identical quick-mode runs gave disposition a stdev of 0, so its
  limit fell to the 5-point floor while one topic is ~11 points: any single
  flipped topic read as a regression.
- **Trade-off:** Quick-mode disposition is gated at ±11.1, so it catches only a
  two-topic drop. The baseline was then re-exported from three full runs of
  the code as merged with AIML-2910 (PR #11 review): its disposition spread
  (63.3-73.3) now sets a realistic limit, and the baseline describes the
  prompt that ships.
- **Where:** `evals/agent_eval/baseline.py`

## D. Extraction (AIML-2929, on `feature/AIML-2929-text-extraction`)

### D-50 · Extraction moves to a text Gemini call with a fixed JSON schema
- **When:** Architecture proposal (Suresh); go/no-go in AIML-2929
- **Decision:** `extract(note, planned, vertical, fields)` makes one text call
  with a response schema. Gemini Live keeps the voice.
- **Why:** The schema guarantees the record's shape, so the repair code goes.
  Must-capture fields become schema fields, not prompt text. It can be scored
  on the golden set in minutes without a live conversation. Every score beat
  the live agent by far more than noise.
- **Trade-off:** A second model call per dictation (median 3.8 s, tail up to
  about 20 s). Not wired into the live flow yet.
- **Where:** `app/extraction/extract.py`

### D-51 · Planned topic labels are an enum in the schema
- **When:** AIML-2929
- **Decision:** A topic's label can only be one of the planned titles.
- **Why:** Labels came back as "Title: description" in 47 of 90 cases and were
  silently dropped.
- **Trade-off:** An off-plan subject cannot be recorded as a topic.
- **Where:** `extract.record_model`

### D-52 · gemini-3.8-flash, low thinking, on the global endpoint
- **When:** AIML-2929 (endpoint approved; model per Suresh's preference)
- **Decision:** Use gemini-3.8-flash with thinking level `low`, on the global
  endpoint. gemini-2.5-flash stays on record as the regional option.
- **Why:** At low thinking, 3.8-flash and 3.7-flash are equal on quality, speed
  and cost. Low thinking is about 3× faster and a third to half the cost of the
  default. `minimal` is rejected by the API. All 3.x models are served only on
  the global endpoint in this project. 3.7-flash, which did not label the key,
  is the independent measurement.
- **Trade-off:** Data is processed on the global endpoint (approved). The 3.8
  price doubles on 1 Jan 2027. 3.8-flash helped label the key, so its own
  scores may be slightly flattering.
- **Where:** `evals/extract_eval/run.py`, `docs/AIML-2929-model-comparison.md`

### D-53 · A "discussed" topic needs the rep's own words, checked in code
- **When:** AIML-2929 (Suresh: "reconfirm when unsure"); tightened in review rounds 1 and 3
- **Decision:** A discussed topic must carry an evidence quote found in the
  note: whole words, at least 4 letters or digits per fragment, fragments in
  note order, and a quote found whole passes first. Otherwise the topic
  becomes `unconfirmed`, which the live flow would ask the rep about.
- **Why:** It is a code check on over-claiming instead of trusting the model.
  The first version passed loose fragments like "a ... e ... i".
- **Trade-off:** A quote the model reshapes slightly is downgraded to
  `unconfirmed`, costing the rep one question (about 0.3 per 90 notes measured).
- **Where:** `extract.quote_in`, `extract.postprocess`

### D-54 · Every must-capture field is optional; a count needs a number
- **When:** AIML-2929
- **Decision:** All fields are optional in the schema. U-10 (a count) is dropped
  unless it holds a number, in digits or words.
- **Why:** Required fields invite invention (D-08). Values such as "turns" are
  not counts.
- **Trade-off:** None measured.
- **Where:** `extract.record_model`, `extract.postprocess`

### D-55 · The campaign registry is repaired and shortened in one place
- **When:** AIML-2929 (one source after review round 2)
- **Decision:** `campaigns.py` repairs the Campaign Topics export (Replace-All
  damage, Windows-1252), keeps descriptions to about 300 characters, and lets
  the visit's vertical win for duplicate titles. The curation tools import it.
- **Why:** The model needs to know what a campaign is about. A damaged copy had
  made registry coverage look like 26% when it is 66%.
- **Trade-off:** Most real topic titles still have no description.
- **Where:** `app/extraction/campaigns.py`, `evals/dataset/text.py`

### D-56 · Cost is measured from tokens actually used
- **When:** AIML-2929
- **Decision:** Cost per note comes from each call's `usage_metadata` times the
  published price in `prices.json`; thinking tokens count as output. Per-note
  figures cover only calls the model answered.
- **Why:** Thinking tokens vary from call to call and dominate the bill
  (output was 47–88% of cost), so only measured usage gives a real figure.
- **Trade-off:** Prices are the Gemini API's published rates; confirm on the
  Vertex AI pricing page before quoting externally.
- **Where:** `evals/extract_eval/run.py`, `evals/extract_eval/prices.json`

### D-62 · Option B (parallel extraction) is measured, not assumed
- **When:** AIML-3003
- **Decision:** `extract_parallel()` asks four calls at once (core: event
  type, summary, topics; contact and next step; commercial outcome, blockers
  and objections; the vertical's fields), merges them and settles the record
  with Option A's own code. The eval runs either option with `--mode`.
- **Why:** The proposal leaves one call versus several to the eval. Sharing
  the prompt, the rules and `postprocess` means the two options differ only in
  how the record is asked for, so the comparison is fair.
- **Trade-off:** Each call repeats the note and the rules, so input tokens are
  about four times Option A's. A record now also needs four calls to succeed.
- **Where:** `app/extraction/parallel.py`, `evals/extract_eval/run.py` (`--mode`)
- **Outcome (2026-10-26):** Option A kept. Key v1.4, 3 runs each, gemini-3.8-flash
  low (`extract-20261026-153145` single, `extract-20261026-153949` parallel):
  P1 field recall 92.9 vs 84.9, all-field 93.6 vs 86.3, topic status 96.1 vs
  93.1; event type, over-claim (0), faithfulness and invented values the same;
  USD 3.02 vs 4.76 per 1,000 notes; B is about 1 s faster. Option B is not
  merged; its branch is kept unpushed as the record.

### D-63 · `extract()` gives each discussed topic a disposition code, with the rep's words
- **When:** AIML-3004
- **Decision:** With `dispositions`, each discussed topic in `extract()`'s
  record also carries a code from the agent's own registry
  (`dispositions.yaml`, codes 1–10 and 99, with the same cues) and the rep's
  words for it. A code other than 99 stays only if those words are in the
  note (the same `quote_in` check as a topic's evidence); otherwise it becomes
  99. A discussed topic with no code is 99; a topic not discussed (or
  unconfirmed) has none. The eval scores codes with `--dispositions`.
- **Why:** The business needs a code per discussed topic, not per
  must-capture field (Suresh, 2026-10-26). Working the code out from the
  fields afterwards cannot reach the agent's 67.8%: at best 63.3% on key v1.4.
  Codes travel as text ("1"…"99") because the schema's enums are strings.
- **Trade-off:** The prompt grows by the code list. When the rep's words are
  missing, a right code also falls back to 99; the scorecard counts these
  fallbacks per run. Off by default, so the measured AIML-2929 record, prompt
  and schema are unchanged (checked byte for byte).
- **Where:** `app/extraction/extract.py`, `app/extraction/dispositions.py`,
  `evals/extract_eval/run.py` (`--dispositions`), `evals/extract_eval/compare.py`
- **Outcome (2026-10-26):** Key v1.4, 3 runs, gemini-3.8-flash low
  (`extract-20261026-192428` against `extract-20261026-153145` without codes):
  disposition 85.6% (83.3–86.7) against the agent's 67.8%; expected 99 45/51,
  expected a real code 32/39. Of the 13 misses, 8 are topics not marked
  discussed and 5 are a real code answered as 99; no wrong real code was
  given. No code fell back to 99 for want of the rep's words. Other metrics
  within 2 points; cost USD 3.02 → 3.60 per 1,000 notes (the code list);
  p95 latency 9.6 → 19.6 s on this run.

### D-64 · Topic evidence needs at least two words; an unconfirmed topic keeps no summary
- **When:** AIML-2929, PR #13 review
- **Decision:** A discussed topic's evidence must be the rep's words in the
  note (`quote_in`) and at least two different words that are not filler
  ("the pools", "no pools" and "about it" are one word; `evidence_ok`). An
  unconfirmed topic's summary is dropped with its evidence.
- **Why:** One word passed: "pools" from "Nothing on pools" kept "MF Pools 26"
  discussed. The unconfirmed summary was as unchecked as the evidence, and it
  reached the faithfulness judge.
- **Trade-off:** The check proves the words are the rep's, not that they are
  about the campaign: "Nothing on pools" still passes (pinned by a test);
  that judgement stays the model's and the eval measures it (over-claimed).
  Measured first: three words plus refusing label-only evidence
  (`extract-20261027-151522`) took topic status from 96.1 to 93.6. Applied to
  `extract-20261026-153145`, it rejected 11 quotes, all right calls (9 were
  the rep naming the campaign by its label's words). Two words reject one.
  Known limits, kept with the code frozen (pinned as strict xfail tests): the
  floor counts over the whole quote ("Frank ... pools" passes) and an
  apostrophe splits a word ("pool's" is two). A per-part floor on `[\w']+`
  would only reject more, but it changes settling and needs a fresh run.
- **Reversed (reviewer's request):** an unconfirmed topic keeps its summary
  and drops only its evidence. The live flow asks the rep about it, and the
  summary is what the model heard, so the question is built from it; with it
  dropped the rep gets a bare label. The `unconfirmed` status marks it
  unverified. Trade-off: unverified text is in the record again, which is
  safe only if the rep confirms before commit (stated in the docstring), and
  the faithfulness judge sees these summaries, so the results need a fresh
  golden run. Fresh run `extract-20261104-235607`: no topic was unconfirmed,
  so the change touched nothing there; faithfulness 92.2 (was 90.3) and
  event type 95.7 (was 90.7) moved with no prompt, schema or key change
  (model-side variation).
- **Outcome (2026-10-27):** `extract-20261027-161300` (all PR #13 fixes)
  against `extract-20261026-153145`: topic status 95.6 vs 96.1, event type
  92.6 vs 94.1, faithfulness 91.8 vs 91.4, P1 recall 92.2 vs 92.9, over-claim
  0 both; unconfirmed 0.7 vs 0.3 per run; USD 3.03 vs 3.02 per 1,000 notes.
- **Where:** `app/extraction/extract.py`

### D-65 · The note cannot close its block; a note over 10,000 characters is refused
- **When:** AIML-2929, PR #13 review
- **Decision:** "<<<" or ">>>" in a note is spaced out before it goes into the
  prompt. A note over 10,000 characters (five times the longest in the eval
  sets) is refused before the call.
- **Why:** A note holding ">>>" closed the dictation block, so text after it
  read as instructions. Cheap now, before the live path calls `extract()`.
- **Trade-off:** Model Armor (S-09) is still the screen for prompt injection;
  this only keeps the block intact.
- **Where:** `app/extraction/extract.py`

### D-66 · "Spoke with the front desk" never counts as spoke with the contact
- **When:** AIML-2929, PR #13 review
- **Decision:** In the scorer's U-02 rule, an answer naming a gatekeeper
  anywhere ("Maria at reception", "the lady at the front desk"; not "desk"
  alone, a place such as "in the lobby", or a title such as "security
  director", "head of security") is its own class: it matches only another gatekeeper answer,
  never a "spoke with contact" key. "No contact", "spoke with no one" and "left a
  voicemail" are the same answer. Text containment in `value_agrees` is on word edges
  ("12 units" is not in "112 units").
- **Why:** It contradicted the event-type rule (front desk only is an On-site
  visit with no conversation with the contact).
- **Trade-off:** The agent fills no must-capture fields, so its baseline
  cannot move. Key v1.4 has 21 "spoke with contact" values (a first count
  that found none was on a v1.1 copy). Re-scoring `extract-20261027-161300`
  with these rules changed no score (P1 recall 92.2, all-field 93.0).
- **Known limit:** a mixed answer is read by its first part ("left a
  voicemail, then spoke with the target" reads as no contact); U-02 answers
  are normally one phrase. A title worded around the term ("VP of security",
  "head of the security team") still reads as a gatekeeper.
- **Later:** a role word after "to", "to the", "of" or "of the" is not the
  contact ("the assistant to the manager at reception" is the gatekeeper, like
  "the manager's assistant"); "director of operations" still is. "Office
  manager" and "assistant manager" at the desk count as the contact on
  purpose: reps name decision-makers by those titles. Re-scoring
  `extract-20261102-172210` gave the same figures (value accuracy P1 80.2).
  The role is looked for after the verb is taken off: the lookbehinds had
  read the verb's "to" ("spoke to the manager at reception") as "assistant
  to", so a plain conversation with the manager scored as a gatekeeper.
- **Where:** `evals/agent_eval/score.py`

### D-67 · A dictation over the limit is its own error kind
- **When:** AIML-2929, PR #13 review
- **Decision:** A note over `MAX_NOTE_CHARS` returns `error_kind="input"`,
  not `"call"`. "No-one" is a vague count like "no one" (U-10 dropped).
- **Why:** `"call"` means a transient failure, so a caller would retry a
  refusal that can never succeed.
- **Trade-off:** The eval runner still counts it with failed calls toward the
  10% INVALID limit (the case was not measured); no eval note is near the
  limit (longest 1,804). What the live flow does with an over-long note
  (keep it, ask the rep to split it) is left to the live-flow story.
- **Where:** `app/extraction/extract.py`

### D-68 · The eval harness starts the app with BigQuery audit logging off
- **When:** AIML-2929, PR #13 review (after AIML-2823 merged)
- **Decision:** `app_running` starts uvicorn with
  `BQ_ANALYTICS_ENABLED=false` in its environment; a test pins it.
- **Why:** `.env.example` now ships it `true`, and the golden notes are real
  customer notes; the plugin would write every LLM and tool event of a run
  into the audit table. `load_dotenv` keeps variables already set, so the
  process environment wins over `app/.env`.
- **Trade-off:** An app that is already running when the harness starts
  (it then uses that app) keeps its own setting; the harness prints a
  warning then (round 8), it does not refuse.
- **Where:** `evals/agent_eval/run.py`

### D-69 · "No one" in any spelling, in both rules
- **When:** AIML-2929, deep review round 8
- **Decision:** The U-10 count check and the scorer's U-02 "no contact" rule
  both read "no one", "no-one", "noone" and any dash between ("no–one") as
  no one.
- **Why:** U-02 scored a correct "no-one available" as a miss; the two rules
  must agree.
- **Trade-off:** None in the key; it only changes how a model's answer is
  read. `extract(None, …)` and a bad setting still come back as `"call"`:
  the live flow must not treat every `"call"` as retryable (follow-up).
- **Where:** `app/extraction/extract.py`, `evals/agent_eval/score.py`
- **Round 9:** the U-10 lookbehind needs a word edge (`\bno`): "casino one
  location" and "Reno one property" are counts.

### D-70 · One default agent model, read by the app and the harness
- **When:** AIML-2929, PR #13 review (after #16 changed the default)
- **Decision:** `voice_notes_agent/model.py` holds `DEFAULT_AGENT_MODEL`;
  `agent.py` uses it, and the agent harness loads that file on its own to
  record the model a run used when none is set.
- **Why:** The harness repeated the old name, so with no
  `VOICE_NOTES_AGENT_MODEL` a run recorded gemini-live-2.5 while the app ran
  gemini-3.8-live.
- **Trade-off:** The harness loads the file by path, not by import: importing
  the package builds the agent and logs in to Google. A test pins that
  `agent.py` uses the constant and has no copy of the name.
- **Where:** `app/voice_notes_agent/model.py`, `agent.py`, `evals/agent_eval/run.py`

### D-71 · Prompt markers, U-02 wording and amounts: what was fixed, what stays a known limit
- **Fixed:** titles and campaign descriptions get the same `<<<`/`>>>`
  spacing as the note; "a one off order" (spaced) is vague like "one-off";
  U-02 reads "met with" / "talked to", a named target beats a front-desk
  mention, "contact not available" is no contact; `value_agrees` no longer
  matches "$100" with "$100.50"; the harness closes the app log;
  `summary.json` and `compare` carry value accuracy and the columns that
  decide whether two runs compare (limit, descriptions, labelling model,
  judge, summaries not judged).
- **Why:** each was a wrong answer or a missing fact in a report; all small.
- **Known limits kept:** the U-10 check is lenient ("one of the managers",
  "Q3", "123 Main St" count as numbers -- it only drops values with no number
  at all); one quote can confirm two campaigns; "--" in the note vs "—" in a
  quote fails the evidence check; "front desk only" against a "no contact"
  key is a miss; the model test reads `agent.py`'s source (importing it
  builds the agent); no test for the reuse warning.
- **Not this PR:** the README's model text, `.env.example`, `adk_eval` and
  `live_credentials.py` are outside this PR's files (the default-model
  change came with development).
- **Where:** `app/extraction/extract.py`, `evals/agent_eval/score.py`,
  `evals/agent_eval/run.py`, `evals/extract_eval/run.py`, `compare.py`

### D-72 · The harness refuses an app with BigQuery logging on
- **Decision:** before driving cases, the harness asks the app's `/healthz`;
  an "analytics" key (logging on), or no answer, stops the run. Replaces the
  warning in D-68. Scorer: thousands separators are removed before matching
  ("$100" is not "$100,000"); "met with no one" / "talked to nobody" are no
  contact; a role at the desk ("the property manager at reception") is the
  contact, a bare name there ("Maria at reception") stays a gatekeeper.
- **Why:** a warning still sent golden notes to the audit table.
- **Trade-off:** a bare name at reception is still read as the gatekeeper;
  the role list is short and fixed.
- **Where:** `evals/agent_eval/run.py`, `evals/agent_eval/score.py`
- **Narrowed:** the role-at-the-desk list is decision-maker roles only
  (manager, owner, director, GM, supervisor, president, CEO): an
  administrator, coordinator or engineer at reception stays a gatekeeper.
  Zero decimals are the same number ("$1,200.00" = "$1,200", "12.0" = "12").
- **Then:** the buyer (named as a customer contact in extract()'s rules),
  CFO, COO and VP added back as decision-makers; a possessive ("the general
  manager's assistant") is not the role; trailing zeros and ".0" in
  dimensions are one number ("5.50" = "5.5", "2.0x4" = "2x4"). Left out:
  superintendent and "chief engineer" -- site roles, as likely the desk.

### D-73 · A disposition code needs the same evidence as a topic
- **When:** AIML-3004
- **Decision:** a code other than 99 stays only if its `outcome_evidence`
  passes `evidence_ok` (in the note, two different non-filler words), the
  rule topic evidence uses since D-64. Before, the outcome words only had to
  be in the note.
- **Why:** one rule for both checks. A single word ("pricing") is in most
  notes and would keep a code the rep never stated.
- **Trade-off:** a one-word outcome falls back to 99 (manual review), and the
  two evidence limits (ellipsis, apostrophe) apply here too. D-63's figures
  predate this and the AIML-2929 review fixes, so a fresh golden run with
  `--dispositions` replaces them; the scorecard's codes-to-99 count shows
  what the stricter check costs.
- **Where:** `app/extraction/extract.py` (`postprocess`), `tests/test_extraction.py`
- **Outcome (2026-11-09):** fresh run on the final AIML-2929 code with this
  rule, key v1.4, 3 runs, gemini-3.8-flash low (`extract-20261109-170621`,
  against `extract-20261104-235607` without codes): disposition 82.2%
  (76.7–86.7, stdev 5.1) against the agent's 67.8%; codes set to 99 for want
  of the rep's words 0.3 per run, so the stricter rule costs about one code in
  three runs and the 3.4-point gap to D-63's 85.6% is within run-to-run
  spread. Topic status 96.9 (94.9), event type 92.2 (95.7), faithfulness 90.4
  (92.2), P1/all recall 90.3/91.2 (90.5/91.4), invented 1.4 (1.6), value
  accuracy 81.2/78.6 (80.9/78.5), errors 0, over-claimed 0. Unconfirmed 1.0
  per run (0.0). Cost USD 3.02 → 3.60 per 1,000 notes (7.20 standard); input
  2214 → 2836 tokens; p50/p95 4.19/7.77 s.

### D-74 · A run keeps the model's words for each failed check
- **When:** AIML-3004
- **Decision:** `postprocess` returns `rejected`: by topic, the evidence of an
  unconfirmed topic, or the code and outcome words of a code set to 99. The
  extract eval saves it in each run row. It never enters the record.
- **Why:** the first disposition miss review (`extract-20261109-170621`) could
  not say why MH-001, MH-015 and IS-010 failed: the record clears a failed
  quote and the run saved no raw reply.
- **Trade-off:** run rows grow a little; the rep's words in them are the
  golden notes' own, kept in the run folder like the records.
- **Where:** `app/extraction/extract.py`, `evals/extract_eval/run.py`
- **Final run for the PR (2026-11-10):** `extract-20261110-170821`, same
  behaviour as the run above plus D-74's `rejected`: disposition 85.6%
  (83.3–86.7), 77/90; topic status 97.4, event type 92.6, faithfulness 90.7,
  P1/all recall 89.8/90.8, invented 1.5, value accuracy 79.3/77.1, errors 0,
  over-claimed 0, unconfirmed 0.3 per run, codes to 99 0.0 per run; USD
  3.61/7.21 per 1,000 notes, p50/p95 4.16/8.84 s, 2836 input tokens. The 13
  misses: 9 not discussed (HL-007, HS-013 left material; HL-010 a brand
  refusal), 3 model 99 (MH-006 "quoted", no cue on code 1), 1 unconfirmed
  (MH-015: the quote joined two bullet lines of the note). No wrong real code
  in either run. The 3.4-point gap between the two runs is run-to-run spread.

### D-75 · Quick test: the key's "discussed" rule, a quote cue, evidence by sentence number
- **When:** AIML-3004 (not merged; in-memory switches, `tools/try_extract_ideas.py`)
- **Decision:** none yet. Three ideas were measured on key v1.4, 3 runs each,
  against the PR run `extract-20261110-170821` (disposition 85.6%, over-claimed 0.0%):
  - A, `extract-20261110-175618`: the topic rule widened to the key's
    (presented, the customer's reaction incl. a brand refusal, material left)
    and "gave a quote; quoted" on code 1: disposition 96.7% (87/90), topic
    status 98.5%, over-claimed 1.0% (3/300), unconfirmed 1.0 per run.
  - B, `extract-20261110-180230`: A plus evidence as sentence numbers:
    disposition 100% (90/90), topic status 99.0%, over-claimed 1.3% (4/300),
    unconfirmed 0.0, no number leaked into a record, cost USD 3.85 (3.61).
    Field recall, invented values and errors unchanged in both.
- **Why it matters:** the four campaigns missed in every repeat (HL-007,
  HS-013, HL-010, MH-006) flip with the two definitions; the unconfirmed
  misses (MH-001 quoted one word, MH-015 joined two bullet lines) go with
  sentence numbers.
- **Trade-off:** over-claimed is no longer 0. IN-005 ("Deliver essential
  material at the front door. Residential home. No answer.") is marked
  discussed in every repeat of A and B; the key says not discussed, while it
  says discussed for HS-013 ("leave pool guide for him") and HL-007 ("Left
  info on ..."). The key is not consistent on material left, so the business
  answer decides both the 6 misses and this over-claim. IN-013 was marked
  discussed once in B only (dispensers; the campaign is Priority Essentials).
- **Next:** the two questions go to the business; the follow-up story carries
  sentence numbers and whatever the answers allow.
- **Each idea alone (same key, 3 runs):**
  - the customer's reaction counts, material left not named (`--refusal`,
    `extract-20261110-183150`): disposition 92.2% (83/90), topic status 99.0%,
    over-claimed 0/300, unconfirmed 0.0. HL-010 right 3/3; HL-007 ("Left
    info on ...") right 2/3 although the clause is absent, so the wording is
    not neutral on material left; HS-013 and MH-006 still missed 3/3.
  - sentence numbers (`--cite`, `extract-20261110-183853`): disposition 90.0%
    (81/90), topic status 98.0%, over-claimed 1/300 (IN-013, 1 of 3, as in
    B), unconfirmed 0.0, cost USD 3.81. HL-007 and HS-013 still missed 3/3.
- **Attribution:** the reaction clause fixes HL-010; the material-left clause
  fixes HS-013 and the rest of HL-007 and over-claims IN-005; the cue fixes
  MH-006; sentence numbers remove the unconfirmed misses and mark IN-013
  (dispensers, Priority Essentials: janitorial essentials) once in three.
- **The key on "left, nobody spoken to"** (scan of the 90 notes, 13 mention
  leaving or delivering): HL-007 and HS-013 discussed; IN-005 and IS-007 (a
  voicemail that "referenced campaigns") not discussed. Split two and two;
  the business answer corrects 2 or 3 entries either way.

### D-76 · The code check reads the words, not their meaning; code labels are spaced like the note
- **When:** AIML-3004 (from the local deep review of the branch)
- **Decision:** the limit is stated where the rule is (the `extract.py`
  docstring, the README, the PR text) and pinned by a test: a negated outcome
  ("did not place an order" quoted as "place an order"), another topic's
  outcome, or the topic's own evidence quoted again all keep the code. Code
  labels and cues now pass through `_unmark` like every other text in the
  prompt. `rejected` is marked as the rep's words, not to be logged by the
  live flow.
- **Why:** in the final run the check fired 0.0 times per run, so every right
  code rests on the model; "no wrong real code in two runs" is a measured
  result, not something the check guarantees.
- **Trade-off:** none in behaviour: the registry's labels hold no markers, so
  the measured prompt is unchanged (checked) and no new run is needed.
- **Where:** `app/extraction/extract.py`, `tests/test_extraction.py`, `evals/README.md`

### D-77 · PR #17 review: the code list is enforced, the words come first, the score is broken down
- **When:** AIML-3004 (Suresh's review)
- **Decision:**
  - `postprocess` sets a code that is not in the list to 99, and refuses a
    list without 99; `extract()` refuses such a list before any call
    (`error_kind="call"`, a bad setting).
  - `outcome_evidence` comes before `disposition_code` in the schema, so the
    model quotes the rep first and chooses the code from the quote. To be
    measured by a fresh golden run; reverted if it scores worse.
  - one helper, `_code_of`, reads a topic's code.
  - `dispositions.py` says why it reads the YAML itself (importing the agent
    package builds the live agent and logs in); a test holds it and
    `notes_workflow` to the same codes, labels and cues.
  - the scorecard and `compare` give disposition where the key says 99 and
    where it says a real code, the always-99 score, and how many kept codes
    rest on the topic's evidence quoted again (`disposition_detail`).
  - test fixtures use the registry's own cue for code 1 ("wants to buy"),
    not a quote: the registry's header puts a quote under 99 (AIML-2928).
- **Why:** each point is a review comment. The breakdown matters because 99
  is the fallback, and because the 90 codes are 30 topics repeated three
  times at temperature 0.
- **Trade-off:** the field order changes what the model sees, so the PR's
  figures need a fresh run. The registry's header also means the key's code 1
  for "Quoted appliance suites" (MH-006) disagrees with the registry; the
  model's 99 follows the registry. The business question on quotes stands,
  but our suggested answer should not be read as today's rule.
- **Where:** `app/extraction/extract.py`, `app/extraction/dispositions.py`,
  `evals/extract_eval/run.py`, `evals/extract_eval/compare.py`,
  `evals/README.md`, `tests/test_extraction.py`, `tests/test_extract_eval_runner.py`
- **Outcome (2026-11-10, runs on the final code):**
  - quote before code, `extract-20261110-230607`: disposition 85.6%
    (83.3–90.0), the same mean as code first (`extract-20261110-170821`);
    45/51 where the key says 99 (88.2%), 32/39 where it says a real code
    (82.1%), always-99 56.7%; 32 real codes kept, 14 on the topic's evidence
    again, 3 more on topics the key does not score; no wrong real code,
    over-claimed 0/300; topic status 97.4, event type 93.0, faithfulness
    89.6, recall 90.8/91.7, invented 1.8, unconfirmed 0.7. The order is kept.
  - gemini-3.7-flash, which labelled nothing (`extract-20261110-231427`):
    disposition 86.5% (88.2% / 84.2%), 2 call errors.
  - against the committed agent baseline (`full-20261020-212704`,
    `full-20261021-004113`, `full-20261022-134511/rescore-full`; 61/90 =
    67.8%, 62.7% where the key says 99, 74.4% where it says a real code):
    topics right in most repeats 25/30 against 20/30; paired, both right 17,
    only extract() 8, only the agent 3, neither 2; exact two-sided sign test
    p = 0.227. The agent differs between repeats on 7 topics, extract() on 2.
    So the gap is not established at 30 topics; what is measured is that
    extract() is steadier, better where nothing fits, and gave no wrong code.
    The three only the agent got right are HL-007, HL-010 and MH-015.

### D-78 · Evidence is given by sentence number, and code copies the words
- **When:** AIML-3152 (the part that does not wait for the business answers)
- **Decision:** the prompt shows the dictation as numbered sentences
  (`sentences`: each line, split where a sentence ends). The model returns
  `evidence_lines` and `outcome_lines` (numbers); `postprocess` copies those
  sentences into the record (`evidence`, `outcome_evidence`, with the numbers
  next to them). The schema has no text field for evidence. A number that is
  not a sentence of the note is ignored and saved by a run as
  `ignored_lines`. The two-word rule stays (a one-word sentence is not
  evidence). `quote_in` and `evidence_ok` are removed: nothing is quoted any
  more. `rejected` now holds numbers and codes only, none of the rep's words.
- **Why:** the misses the quote check caused were the model's copying, not
  its judgement (MH-001 quoted one word, MH-015 joined two bullet lines). In
  the quick test (D-75, `extract-20261110-183853`) sentence numbers alone
  gave disposition 90.0% against 85.6%, unconfirmed 0.0, and no number in a
  record. Evidence is now the rep's words by construction.
- **Trade-off:**
  - evidence is no finer than a sentence. 30 of the 90 golden notes are one
    unit (27 of them under 20 words; the longest 136); 6 of 312 units are
    over 40 words. Citing a one-unit note cites the whole note, so for those
    the check says only "the model marked it discussed".
  - the quick test marked IN-013 discussed once in three (1/300 over-claimed
    against 0); to be watched in the fresh run.
  - the quick test kept the old text field as a fallback; the final code has
    none, and the rule's wording differs slightly, so the figures need a
    fresh golden run before the PR.
  - an abbreviation splits a sentence ("approx. 40 units" is two units);
    harmless, the model cites both.
- **Still open (wait for the business):** material left with no conversation
  (discussed or not), a quote given (99 or code 1), another brand preferred
  (discussed with code 5). The wording for each is in
  `tools/try_extract_ideas.py` (`--discussed`, `--refusal`, `--quote-cue`),
  which runs on top of this code; the key entries to correct follow from the
  same answers (HL-007, HS-013, IN-005, IS-007; MH-006; HL-010).
- **Where:** `app/extraction/extract.py`, `app/extraction/__init__.py`,
  `evals/extract_eval/run.py`, `evals/README.md`, `tests/test_extraction.py`
- **Outcome (runs on the final code, key v1.4, 3 repeats):**
  - `extract-20261112-151039` against the merged 3004 run
    (`extract-20261110-230607`): disposition 90.0% (86.7–93.3) from 85.6%;
    46/51 where the key says 99 (90.2%), 35/39 where it says a real code
    (89.7%), always-99 56.7%; topic status 98.2 from 97.4; faithfulness 91.5
    from 89.6; unconfirmed 0.0 from 0.7; call errors 0 from 1; recall
    91.3/92.1 from 90.8/91.7; invented 1.5 from 1.8; cost USD 3.64 from 3.60
    (68 more input tokens a note); p95 7.8 s from 8.8 s.
  - sentence numbers behaved: no cited number outside the note, no marker in
    a summary or field, no topic citing every sentence of a longer note; a
    discussed topic cites a third of its note (median).
  - 35 real codes kept, 23 on the same sentences as the topic's evidence
    (14 with quotes): at sentence grain one sentence often states both.
  - the misses left: HL-007 (3/3) and HS-013 (2/3), material left; MH-006
    (2/3), a quote; HL-010 (1/3), another brand; IN-008 (1/3), 99 for an
    order. Four of the five are the open business questions.
- **What got worse, and why it is kept:**
  - over-claimed 1/300 (IN-013 once in three, code 1), as the quick test
    showed.
  - event type 237/258 from 240/258. IS-003 flips from Meeting to Phone Call
    in all three repeats ("we spoke on the phone" is now a line of its own);
    IN-009 and TR-007 drop, IN-015 goes from 0/3 to 3/3. Three cases lost
    and one gained by majority: not established (p about 0.63).
  - value accuracy 77.9/75.0 from 79.7/77.3 (481/641 from 493/638). U-09 is
    a net 10 of the 12. Read case by case (17 changed U-09 values): the same
    action and owner each time, reworded ("let rep know" for "let me know",
    "reach out to reno team" for "reach out to our reno team"). The scorer
    wants the key's wording or a value containing it, so rewording scores as
    a miss. No next step was lost. The other fields that dropped were read
    too (U-07, IS-04, IS-08, IN-09, HS-01, TR-08, U-01) and are the same:
    "mispicks" for "miss picks" (IN-001 U-07), "Budget running out soon"
    for "budget is running out soon" (IS-003 IS-04), "8 doors including
    bi-fold door" without "the" (IS-001 IS-08), "4 hours of training" for
    "training for 4 hours" (TR-001 TR-08). "GM covering several" against a
    key of "GM" (HS-001, HS-015) is the scorer's limit: a key under three
    characters is matched only when equal. No field lost its content.
    Seen in both runs, not new: U-01 sometimes adds an ordering role the
    key calls unknown (MH-013 "Ashley, orders"; TR-013 before).
  - tried and rejected: adding "give the value in the rep's own words, not
    reworded" to the field rule (`--own-words`, `extract-20261112-154118`):
    value accuracy 64.5/63.6, recall 86.3/87.6, disposition 88.9,
    over-claimed 0.7. Much worse, so the rule stays as it was.
- **From the review of the branch:** `postprocess` no longer raises when a
  direct caller passes numbers that are not a list (the schema already
  refuses that); the prompt and schema are unchanged by it, so the run above
  stands. Open for the design, not this change: a spoken transcript with no
  sentence ends is one unit, so its evidence would be the whole note; not
  measured (the golden notes are typed).
- **IS-003, cause shown** (`tools/event_probe.py`, the one case, three calls
  per layout of the same words): every sentence on its own numbered line
  gives Phone Call 3/3; the same numbered sentences run together on one line
  give Meeting 3/3; "Met with ..." and "... we spoke on the phone" under one
  number give Meeting 2/3. So the line layout moves it: the phone sentence
  standing alone outweighs the in-person contact. The rule does not say
  which wins when a visit has both; that goes to the business as a question
  (on site with one contact, the business conversation by phone with the
  decision maker: Meeting or Phone Call?). The layout is kept: it is one
  case, and IN-015 went the other way (0/3 to 3/3).
- **Text with no sentence ends, tried** (the golden notes with line breaks
  and end-of-word punctuation removed, so each is one sentence; typed notes
  made to look like raw speech, not real transcripts):
  - `extract-20261112-161215`: disposition 91.1, topic status 98.2,
    over-claimed 0/300, unconfirmed 0.0, value accuracy 78.8/75.1, event
    type 90.7. Recall 88.9/89.9 (from 91.3/92.1) and faithfulness 88.5
    (83.3–94.4, from 91.5) are lower; p95 11.2 s from 7.8 s.
  - with a fallback that splits a sentence over 25 words into pieces
    (`extract-20261112-161805`): disposition 88.9, topic status 97.7, recall
    89.2/90.2, faithfulness 90.0, value accuracy 77.7/74.3. No better.
  - so sentence numbers hold when the whole note is one sentence, and the
    fallback is not added. What unpunctuated text costs is about 2 points of
    recall and some faithfulness; whether that comes from the missing
    punctuation itself was not separated (the earlier code was not run on
    these notes). Evidence for such a note is still the whole note.

### D-79 · Side experiments: which suspected gaps are real
- **When:** AIML-3152, before building anything more (local tools only:
  `tools/gap_experiments.py`, `tools/value_recount.py`,
  `tools/try_extract_ideas.py`; nothing in the repo changed)
- **Cases with answers known by how they are built** (`gaps-20261112-171607`):
  - an unrelated campaign added to each golden note's plan: marked discussed
    0/90 as it is, 0/90 with a sentence saying it was not raised, 90/90 with
    one saying it was; the note's own topics still match the key 128/130.
  - a second, narrow call on every topic marked discussed: removes 0 of 1
    wrong ones and 4 of 119 right ones (HL-007, HL-010, IS-002, IS-010).
    Not built.
  - written notes for each code 1–10, two wordings each: 40/40. Traps (an
    order not placed, an order that depends on something, an old order,
    another topic's order): all avoided. "She asked me to send a quote" gets
    code 1 both times though the registry puts it under 99, while "Quoted
    appliance suites" (MH-006) gets 99: quotes are handled inconsistently.
  - written notes the event rule decides: 28/28 in both layouts. Not decided
    by the rule: a note naming no person ("Filters ordered. ...") and an
    email exchange both come out On-site visit.
- **Field values recounted** (`extract-20261112-151039`): 481/641 right by
  the scorer; of the 160 counted wrong, 106 reworded, 34 partial, 20
  different; 587/641 = 91.6% counting reworded as right. The "different"
  ones are mostly U-04 and U-07, where the business sheet lists categories
  (order placed, quote created ...; backorder, mispick, missing item ...)
  and the key holds the category word while the model writes a description
  ("Wrong keypad sent" for "mispick"). TR-008 U-09 is a real difference: the
  note has two next steps and the key takes the other.
- **Repeats that disagree:** event type on 6 of 86 cases (IN-009, IS-005,
  IS-010, IS-011, IS-012, TR-007); topic status on HL-010, HS-013, IN-013,
  two of which are the open business questions.
- **Sentences on one line** (`--paragraph`, `extract-20261112-171748`):
  event type 245/258 (237 with one per line, 240 merged); IS-003 back to
  Meeting 3/3; over-claimed 0/300; disposition 88.9 (90.0; real codes 34/39
  against 35/39); topic status 98.0; faithfulness 90.0; recall 90.8/91.7;
  value accuracy 77.8/75.2. Against the merged run it is no worse on any
  headline figure; against one-per-line it trades one code for eight event
  types and the one over-claim.
- **Not testable this way:** a related product planned as a campaign (the
  IN-013 kind): whether it counts is itself a judgement, so no answer is
  known by construction.

### D-80 · Sentences run together as one text; outcome and issue start with their category
- **When:** AIML-3152, from the side experiments (D-79)
- **Decision:**
  - the numbered sentences are shown as one text (`[1] ... [2] ...`), not one
    per line. The numbers, and what code copies for them, are unchanged.
  - U-04 (commercial outcome) and U-07 (service issue) start with the
    business sheet's category ("order placed", "quote created", "quote
    pending approval", "return/credit"; "backorder", "mispick", "damage",
    "missing item", "ETA request", "warranty"), then the detail after a
    colon; no category fits, no category.
- **Why:** run `extract-20261112-173113` (both, the prompt checked identical
  to the code's) against `extract-20261112-151039` (one per line, committed):
  event type 94.2 from 91.9 (IS-003 back to Meeting); disposition 90.0 both;
  value accuracy 78.0/77.1 from 77.9/75.0; field values really different
  (`value_recount.py`) 10 from 20; counting reworded as right 93.4% from
  91.6%. Against the merged 3004 run no headline figure is worse except
  recall (below).
- **Trade-off:**
  - over-claimed 3/300 from 1/300: IN-013 2/3 (dispensers on Priority
    Essentials, flickers in every layout) and IS-015 1/3 ("Reviewed V71,
    Janitorial" on Everyday Essentials, arguably right). Both are the
    related-product kind, not caused by these rules (the category rule
    touches two fields only).
  - topic status 97.4 from 98.2; recall 90.0/91.0 from 91.3/92.1;
    faithfulness 89.6 from 91.5 (86.7–92.2).
  - p95 latency 11.6 s from 7.8 s (the one-line layout alone gave 10.6 s);
    input tokens 3,018 from 2,904 a note; cost USD 3.73 from 3.64.
  - event type differs between repeats on 9 cases (6 with one per line).
  - measured once (3 repeats); the final run after the business answers
    carries the PR's figures.
- **Where:** `app/extraction/extract.py`, `tests/test_extraction.py`,
  `evals/README.md`

### D-81 · The business's four answers: rules, the quote cue, answer key v1.5
- **When:** AIML-3152 (Jeremy's answers, 2026-11-13)
- **The answers:** (1) material, a flyer or a voicemail left with no one
  spoken to: not discussed; (2) a quote the rep gives: Create Opportunity
  (code 1) "for now", until the outcome list gets its own option; (3) another
  brand or vendor preferred: discussed, code 5; (4) met one contact on site,
  the decision maker phoned and the business done on that call: a Meeting.
- **Decision:**
  - `extract()` topic rule: discussed only if the rep talked with someone at
    the customer about the campaign's offer, products or brand, the
    customer's reaction included; material or a voicemail left with no one
    spoken to does not count; a related but different product still does not.
  - event rule: a visit where the rep met a contact in person is a Meeting
    even when someone else was phoned during it.
  - registry (`dispositions.yaml`, read by the agent and by `extract()`):
    code 1 gains the cues "gave a quote" and "quoted". "send a quote" and
    "interested" stay out: those pulled the agent to 1 (AIML-2928).
  - answer key v1.5 (`evals/dataset/fix_left_material.py`): HL-007 and HS-013
    go from "discussed, 99" to not discussed. IN-005, IS-007 (already not
    discussed), MH-006 (quote, code 1), HL-010 (code 5) and IS-003 (Meeting)
    already agree with the answers and are only checked. Scored codes go
    from 30 topics to 28.
- **Why:** the key was split two and two on material left; the other three
  answers confirm the key, so only the rules and the cue move.
- **Trade-off:**
  - the cue changes the live agent's prompt too, so its baseline is
    re-measured (also needed for the new key, and it was last measured
    before the agent moved to gemini-3.8-live).
  - a quote only asked for is not covered by the answer. The key has one
    (HL-005, "will send ... to quote") as code 1, `extract()` gives code 1
    for "asked me to send a quote" (D-79), and the agent's worked example
    still says 99 for "interested and asked for a quote". Left as it is.
  - the rule wording as a whole is new; the golden run on key v1.5 measures
    it.
- **Where:** `app/extraction/extract.py`,
  `app/voice_notes_agent/resources/dispositions.yaml`,
  `tests/test_extraction.py`, `evals/README.md`; local only:
  `evals/dataset/fix_left_material.py`, `tests/test_dataset_fix_left_material.py`,
  `tools/case_report.py`

### D-82 · Final golden runs on key v1.5: the merged code against this branch
- **When:** AIML-3152, after the business answers (on the new dev clone)
- **Runs** (key v1.5, `a0baafdd`; 3 repeats each): before = the merged
  code on development (`extract-20261116-230453`); after = this branch
  (`extract-20261116-231424`).
- **Results (before -> after):** disposition 95.2 -> 97.6 (82/84; where the
  key says 99 100.0 -> 97.8, a real code 89.7 -> 97.4); topic status 99.5 ->
  99.2; over-claimed 0.0 -> 0.3 (IN-013 once in three, related product);
  event type 91.1 -> 91.9; faithfulness 90.7 -> 88.2; recall 91.1/92.0 ->
  90.6/91.5; invented 1.6 -> 1.1; value accuracy 80.7/78.3 -> 79.2/77.1
  (94.3% counting reworded); unconfirmed 0.3 -> 0.0; cost USD 3.60 -> 3.82;
  p95 8.9 s -> 10.7 s; input tokens 2,836 -> 3,119.
- **The answers, case by case (after, 3/3 each):** MH-006 code 1 (before 1/3);
  HL-010 code 5 (2/3); IS-003 Meeting (2/3); IS-007 Phone Call (0/3); HL-007,
  HS-013, IN-005 not discussed (already 3/3 before on the new key). The two
  misses left (IS-002, IS-010) are once in three, not discussed.
- **Faithfulness:** 25 -> 32 summaries flagged over 270; cases flagged in most
  repeats, after only 6 (HL-003, HL-010, HS-001, IS-005, IS-013, MH-011),
  before only 3 (HL-012, MH-012, MH-013): sign test p = 0.51, not established.
  The judge sees the summaries only, not the fields, so the category rule
  cannot move it directly. HS-001 (3/3 after, 0/3 before) is being read.
- **Sentence numbers:** no cited number outside the note, no marker in a
  summary or field, no topic citing every sentence of a longer note.
- **Topic by topic** (`tools/disposition_paired.py`, the same two runs):
  topics right in most repeats 27/28 before, 28/28 after; paired, both right
  27, only after MH-006 (the quote), only before none; sign test p = 1.0 on
  the one that differs. Topics that differ between repeats: 3 before, 2
  after. So the gain is one topic, the one the quote answer was about; the
  rest was already right on the corrected key.
- **Review fixes (no prompt change):** comments no longer point at this
  document; the README says 28 scored topics and states the four rules, and
  that the agent's prompt does not carry them.

### D-83 · The agent's quote cue limited to a quote given for that topic

Three full agent runs on key v1.5 (same code, same notes) scored disposition
26, 21 and 22 of 28; the baseline export refused it (limit 28.3 points, above
20). Topic by topic (tools/agent_flips.py): 18 items right in every run, 10
differ. Four of the five-item gap are one cause: run 2 and run 3 gave code 1
where the key says 99 on HS-002 (one note, three topics: "measured for
lampshades will email quote") and HL-014 ("asked for fridge order"); run 1 gave
99. The quote cue added in D-81 ("gave a quote", "quoted") reaches the agent as
keywords only; extract() gets the same keywords at temperature 0 and is steady.
The same cue gave code 1 to a quote for other products on a not-discussed
topic (TR-008, run 3). The other flips are single-run: the coverage loop
(HL-002, HL-008: the topic left out, the scripted rep says "didn't get to
that"), IS-010 (99 once), MH-007 (3 once), IS-001 (1 once), MH-002 (5/6/7 for
"ownership wants a different brand").

Decision: the agent's prompt (behavioral_rules.yaml) says code 1 is a quote
already given for that topic's products; a quote to be sent, a quote for other
products, or asking for an order is not. The registry keywords stay as they
are, so extract()'s prompt and its runs are unchanged.

Trade-off: three more full agent runs. Expected, if this is the cause: about
26 of 28 in each run, inside the limit. Not changed: the coverage loop and the
brand wording; they cost one item in a run, which the limit absorbs.

Result: three full agent runs with the rule (full-20261117-175125, -203642,
-234544): disposition 85.2, 84.6, 79.2 on the items each run scored; the
exported baseline gives 80.0-85.2 and a full-mode limit of +-9 points (was
28.3). HS-002 and HL-014 are 99 in every run. Left: one-item wobbles (HL-002
2 vs 10, IS-001 1 vs 99, MH-007 3 vs 99, HL-008 coverage loop) and two
steady misses (HL-005: the key's 1 for a quote request, against the prompt's
own worked example; MH-002: 99 for "ownership wants a different brand", key
7). Quick-mode disposition (9 topics) is left out of the quick verdict by
design. Connection drops rose to 1, 4 and 3 cases per run (0 before), under
the 10% limit.

### D-84 · extract() gets the quote rule; sentence numbers are removed from its text

Review of the branch found two gaps. (1) extract()'s prompt had the code-1 cue
words ("gave a quote", "quoted") but not the rule, so "will email quote" could
pull to 1; the README said extract() stated the rule. D-83 put the rule in the
agent's prompt only: the shared cue reaches both, and only the consumer that
was unsteady was fixed. Decision: CODES_RULE states the same rule. (2) The
prompt forbids sentence numbers in summaries and fields, but nothing removed
them; D-75 measured no leak, which is the model behaving, not a guard.
Decision: postprocess removes "[n]", "[n, m]", "[n-m]" from the summaries and
the field values; a value left empty is null. Trade-off: the prompt changed, so
the extract() runs are redone; expected cost one item, HL-005 (the key's 1 for
a quote request) moving to 99 as in the agent. The agent is unchanged. Not
changed: code 5 for another brand (stated in neither prompt; right on the
golden set; MH-002's key 7 for "ownership wants a different brand" would pull
the other way); sentence splitting after abbreviations (documented).

Result (extract-20261118-132816, 3 repeats, key v1.5): disposition 80/84 =
95.2% (was 82/84); the one topic that changed is HL-005, now 99 in every
repeat, as in the agent. Topic status 99.2%, event type 93.4%, faithfulness
90.0%, over-claimed 0.7%, invented fields 1.3%, cost $3.85 per 1,000 notes,
p95 6.7 s. Against the merged code (extract-20261116-230453): both 27 of 28
topics by majority; the branch gets MH-006 (a quote given) right, the merged
code gets HL-005.

### D-85 · PR review: narrower number strip, abbreviations, the bare "quoted" cue dropped

The PR review raised five points on extract() and the cue; each was checked on
the golden notes before deciding.
(1) The strip from D-84 removed any bracketed digits ("PO [1234567]" lost its
number). Decision: remove a bracket only when all its numbers are sentences of
that note and it is not glued to a word. Trade-off: "Suite [2]" in a note of
2+ sentences is still lost (spoken input has no brackets).
(2) Two one-word sentences far apart passed the two-word check together.
Decision: the words must sit within one run of neighbouring sentences
(`grounded`), for the topic's evidence and the code's sentences. "Pools.
Interested." still passes. Measured first: 1 golden note (MH-015) has two
short sentences far apart, both list headings, so it changes a result only if
the model cites the two headings alone; replayed on the saved runs' sentence
numbers (tools/grounded_check.py) before committing. The strict xfail D-78 had
dropped is now a passing test.
(3a) Abbreviations split sentences. Decision: no split after Mr, Mrs, Ms, Dr,
e.g., i.e., vs., approx. ("etc.", "a.m.", "p.m." end sentences too often).
Measured: the 90 golden notes split exactly as before (only one "etc.").
(3b) 30 of 90 notes are one unit. Not changed: ";" or " - " would split 1 of
the 30; commas would cut lists into one-word pieces that fail the check; 24 of
the 30 discuss no planned topic. Documented; over_claimed is checked by unit
count after the re-run.
(4) The bare cue "quoted" (D-83) also fits a vendor's quote and a quote for
other products: 2 of the 3 golden notes with it are those, the key says not
discussed. Decision: dropped; "gave a quote" stays. Trade-off: both prompts
change, so extract() and the agent are run again; MH-006 ("Quoted appliance
suites", key 1) now rests on the rule alone.
(5) The review asked what the agent change does in production. Decision: one
full run of development and one of the branch on key v1.5 after the sync (not
three each: the committed baseline already holds three branch runs, and a
pair of runs answers "did anything move"). Measured: development
`full-20261119-182215` and branch `full-20261119-234138` both 24/28 on
disposition; 3 topics only right on each side (sign test p = 1.0). MH-006 (a
quote given, key 1) is right only on the branch, the quote rule's case; the
three only right on development are a code-5/7 vs 99 wobble (HL-010, MH-002)
and one topic dropped after the coverage reply (HL-002), none quote-related.
The branch run is PASS against the baseline, every score within noise;
faithfulness moved most (-5.3, limit 9.6).
Measured after the fixes, extract(): `extract-20261119-175710` disposition
77/84 (95.2% before dropping "quoted"); by topic 27/28 as before; MH-006
right in all 3 repeats; HL-005 now 99 in all 3 (the business rule, key's 1 is
the known dispute); IS-005 and IS-010 each lost one repeat to "not
discussed" (topic-status wobble, 0 unconfirmed, development shows the same).
Over-claimed 1 of 306 (was 2), in a 6-unit note.
Not changed: the agent's field scores are 0.0 by design -- its
stage_visit_notes has no must_capture argument yet (the run report says "Not
captured"; README).

### D-86 · PR review, second round: glued citations, pool and order abbreviations, the agent baseline after the cue

(1) The D-85 strip skipped the usual citation shape, glued to a word
("Pricing shared[1].") and an out-of-range one ("Quote asked [7]."), so both
reached the record. Decision (the reviewer's): split by kind of text. In a
summary and executive_summary (the model's prose) every bracketed number is
removed (`_no_refs`); in a must-capture field (the rep's values) the D-85 rule
stays (`_no_line_refs`), so "PO [1234567]", "Qty [10-12] units" and "Model
X[2]" keep their numbers there. Trade-off: a bracketed number the model copies
into a summary ("Model X[2]", "PO [1234567]") loses it; spoken notes have no
brackets, so one in a summary is the model's. The leak test now has the glued
and out-of-range cases; both fail on the D-85 code.
(2) "2,000 sq. ft." and "PO no. 4567" split mid-fact. Decision: no split after
"sq." or "ft."; after "no." only when a number does not follow (a bare "No."
answer stays a sentence). "Inc." and "St." left as they are. Trade-off: a
sentence that ends in "ft." merges with the next, and "No. 5 more next week"
is one unit; coarser evidence, never a fact cut in two. Measured with
tools/split_check.py before committing: 1 of the 90 golden notes splits
differently (HL-001, 4 units to 3); 0 of the 355 saved summaries of
extract-20261119-175710 held a bracketed number, so (1) guards a shape the
reviewer produced, not one the golden runs showed.
Measured after (1) and (2), extract-20261120-113412: disposition 79/84 (key 99
45/45, real code 34/39), 26/28 by topic, over-claimed 1 of 306, 0
unconfirmed. Misses: HL-005 99 in all 3 (the disputed key) and IS-010
[None, None, 3] -- marked not discussed in 2 repeats, its prompt unchanged by
(2) (only HL-001 splits differently), so run-to-run wobble; development
(27/28) shows the same kind on HL-010 and IS-005. Against development p = 1.0.
(3) The reviewer asked for the agent baseline to be re-taken after dropping
"quoted" (D-85), not only one branch run next to development. Decision: two
more full runs of the branch, and the baseline re-exported from those and
full-20261119-234138. (1) and (2) change only extract(), which the agent does
not call, so that run counts. Then the PR description's results are
replaced with figures measured after the review fixes.
Measured: full-20261120-113919 and full-20261120-141514 (PASS against the old
baseline), exported with full-20261119-234138. Full: event type 84.1, topic
status 92.0, over-claimed 8.5, disposition 85.7 in all three (24/28),
faithfulness 77.2 (71.9-79.8). Quick disposition 77.8 in all three, so no
score is too noisy any more: --allow-noisy quick:disposition was passed but
nothing is left out of the verdict. Trade-off: with zero spread the full
disposition limit falls from +-9 to the 5-point floor (2 topics in 28), while
the earlier baseline moved 80.0-85.2 between runs; three equal runs may
understate the noise, so a disposition-only REGRESSION is confirmed with a
second full run (README) rather than adding runs now.
(4) HL-006 (a 2-word note) is NOT STAGED in all 9 agent runs: the agent asks
the rep a question and the harness answers only after something is staged.
Constant across runs, so it moves no comparison; a harness change is its own
ticket. Its unit test held the real note; replaced by a placeholder.

### D-87 · The two steady misses on key v1.5: causes measured, business questions before any change

The branch misses HL-005 (3 of 84) and IS-010 (2 of 84) where development does
not. Earlier notes called IS-010 run-to-run variation; that was wrong.
Experiment (tools/rule_probe.py, probe-20261120-182101; 5 repeats per case,
three prompts that differ from the branch in one rule each, wording swapped in
memory):
- HL-005 (the customer will send items to quote; key 1): branch 1 in 2/5,
  development's topic wording 1/5, "a quote the customer asked for on that
  topic's products is code 1" 5/5. Cause: the quote rule's "a quote to be sent
  later is not code 1". The new wording keeps every control right (MH-006
  quote given, HS-002 and TR-008 other products, HL-014 asking for an order,
  written "quote given", "other products", "interest only", "asks for the
  order": 5/5 each) and gives 1 to written "she asked me for a quote" and "she
  will send the items to quote" 5/5. It also gives 1 to "I will email her a
  quote" (the rep offering, no one asked) in 3 of 5, which the branch gives
  99 in 5/5.
- IS-010 ("Revisit <topic>" with no conversation stated; key discussed, 3):
  branch discussed 3 in 4/5 and 2/5 (two prompts with the same topic rule),
  development's topic wording 5/5; a written note of the same shape: branch
  not discussed 5/5, development's wording discussed 3 5/5. Cause: the topic
  rule ("talked with someone at the customer"), at a wording it does not
  settle. Both wordings get the clear cases right (customer said revisit:
  discussed 3; did not get to it: not discussed; flyer left: not discussed;
  5/5 each), and development's wording lost a material-left topic once
  (HS-013, 4/5), so going back to it is not free.
Decision: neither rule nor key changes until the business answers (a) whether
a quote the customer asked for on the campaign's products is Create
Opportunity, and whether a quote the rep offers to send is; (b) whether
"Revisit <topic>" alone means the topic was discussed (no current need) or not
discussed. Then the prompts, the key (inside v1.5) or both follow the answer,
with the golden runs and the agent baseline re-measured. Trade-off: the PR
waits for the answers; no case is left out knowingly.
Then: the question on "Revisit <topic>" is not asked. The business already
answered that a topic is discussed only when someone was spoken to about it
(material left), and IS-010 states no such conversation, so the key's
"discussed, 3" is the label to correct. Questions 5 and 6 (a quote the customer
asked for; a quote the rep offers to send) go to the product manager. Applying
the answers, correcting HL-005 / IS-010 inside v1.5, and re-running extract()
and the agent baseline go to a follow-up story, so the key and the baseline
change once; this PR merges with both listed under its limits.
The follow-up story is AIML-3338 (3 points, under AIML-2904), picked up once
the product manager answers questions 5 and 6.

### D-88 · PR review, third round: "ft." before a capital, a coarse score left out of the gate

(1) D-86 made "ft." never end a sentence, so "Pool is 40 ft. Wants heaters."
and "Deck is about 20 ft. Rep gave a quote for the cover." were one unit, and
citing it could pull in another topic's quote. Decision (the reviewer's): no
split after "ft." only when a lowercase letter follows ("sq. ft. and needs
heaters"); "sq." stays as it is (a unit always follows). The lowercase check
is scoped case-sensitive inside the IGNORECASE pattern, and the test's
capital-letter cases fail without it. Measured: HL-001 (the one golden note
with "ft.") goes back to 4 units, so the sq./ft./no. exceptions change the
split of none of the 90 golden notes (tools/split_check.py: 0 of 90).
development has no sentence split at all (sentences() is this branch's,
d57b8e7); an earlier reply draft said "as on development" and was corrected. Trade-off: "40 ft. Then ..."
style dictation with a capital after a mid-sentence "ft." now splits; never a
fact merged into the next sentence. HL-001's prompt changed, so extract() is
re-run for the PR's table.
(2) The new baseline had full and quick disposition at stdev 0 from three
equal runs, so quick disposition (9 topics, one topic = 11 points) was back in
the gate: --allow-noisy only permitted a noisy metric, it did not leave a
steady-looking one out. Decision (the reviewer's option a): a metric named
with --allow-noisy is left out of the verdict whether or not the runs varied;
a name that is not mode:metric of the baseline is refused so a typo drops
nothing; two more full runs so the full-mode spread rests on five runs.
Rejected: a disposition floor set by hand from the old spread (a second rule
for one metric). Trade-off: quick mode no longer judges disposition at all;
full mode does.
Measured: extract-20261122-210606 (final code): disposition 81/84, 27/28 by
topic (development 27/28; the branch gets MH-006, development HL-005;
p = 1.0), 0 of 28 topics differ between repeats, over-claimed 2 of 306 (IN-013
in 2 of 3 repeats, prompt unchanged, so run-to-run), faithfulness 91.8, cost
$3.85 per 1,000. IS-010 right in 3/3: within the 4/5 and 2/5 the experiment
measured for this rule, still for AIML-3338. Agent: full-20261122-211005
(21/28, REGRESSION against the 3-run baseline) and full-20261122-233919
(24/28, PASS). agent_flips over the five runs: the 21/28 run lost HS-002's
three topics (one case): its first stage call left them out, the scripted rep
answered the coverage reminder "I didn't get to that", and they were saved
not discussed. The other flips are wrong-code flips seen before (HL-010,
MH-007, IS-001, MH-002). Baseline from the five runs: full disposition 83.6
(75.0-85.7, stdev 4.79, limit 14.4: 19 of 28 or below is a REGRESSION);
quick disposition left out. The false REGRESSION on the 21/28 run is the
reviewer's predicted cost of the 3-run limit.

### D-89 · AIML-3152 closes; everything left goes to AIML-3338

extract() was introduced because the agent falls short, and it replaces the
agent in the live flow; the agent gets no further fixes (its gaps are the
reason for extract()). Decision: AIML-3152 closes with the third review round,
the replies and the description. AIML-3338 (5 points) takes all that is left:
the product manager's answers 5-7 in the prompts (and answer 3 stated in
extract()'s), the HL-005 / IS-010 / MH-002 corrections inside v1.5, a
"Revisit <topic>" experiment, IN-013's cause, the re-runs and the agent
baseline, and a paired extract()-against-agent report for the architect,
including how many more labelled topics disposition needs for significance
(today 27 against 24 of 28 by majority, p = 0.25). Then the live-flow wiring
(AIML-3011/3116/3117). Trade-off: the proof waits on the business's answers.

### D-90 · Gap report on the final run: three more business questions, a field story

tools/gap_check.py over extract-20261122-210606 against development's
extract-20261116-230453 (ids, labels, counts only). Event type: 14 of the
branch's 15 wrong repeats are notes that record the customer's answer with no
contact named (IS-005, IS-010, IS-011, IS-014, MH-013, TR-004): the key says
On-site visit, the model says Meeting; the key itself calls IS-011 and IS-005
discussed (a conversation) while the visit has none, so the question goes to
the business (Q8) rather than a guess; IS-010's planned correction follows Q8
too. IS-007 (key Phone Call, "left message") 1/3, development 3/3: model.
IN-013 over-claim: the campaign is janitorial essentials and the note is about
other dispensers (Q9). Faithfulness flagged in every repeat: HL-008, IS-007,
MH-014, TR-007 (TR-007 only on the branch): read in AIML-3338. Fields: U-09,
U-01, U-06, U-07, U-04 carry most wrong values on both sides: a new 3-point
story classifies each miss (model, key or scorer) before the live flow saves
fields. AIML-3338 goes to 5 points with ten key labels. Questions 7-9 go to
the product manager in one message.
Correction: question 8 is not asked. The event-type rule is already the
business's (Jeremy's, confirmed by Tobi in October; fix_event_types.py):
Meeting if the rep mentions interacting with anyone, named or not. The v1.2
review left IS-010, IS-011, IS-014 and MH-013 blank although each records what
the customer said or asked; AIML-3338 corrects them to Meeting. IS-005 ("order
placed") and TR-004 ("quoted 4 new parts") mention no interaction and stay On-site
visit (D-79 had noted "Filters ordered" as not decided by the rule; read the
same way). IS-010's topic is no longer corrected: its note shows the rep spoke
with the customer, so answer 1 does not apply, and the "Revisit" experiment is
dropped. The dispenser question becomes question 8.

### D-91 · The product manager's answers 7 and 8; 5 and 6 still open

Answer 7: "ownership decided on a different brand" is another brand or vendor
preferred, so code 5 (answer 3), not 7 (brand/property guidelines). Answer 8:
other dispensers talked about because the current ones are unavailable count
as discussing a janitorial essentials campaign. Decision, for AIML-3338:
MH-002's first topic 7 -> 5; IN-013's topic not discussed -> discussed with
code 99. The registry's rule decides 99: interest or a request for other
options has no code of its own, and no order, quote, refusal or vendor answer
is recorded; so it is not a new question. U-03 (the topic statuses as text)
follows both, as fix_left_material.py already does. Prompt: answer 7 states
that a different brand chosen by the customer or its ownership is 5, with a
control (a real brand or property guideline stays 7); answer 8 states that
substitutes within the campaign's product range count as discussed, with a
control (a different product range stays not discussed).
Expected effect, from the final run (extract-20261122-210606): MH-002 was 7 in
all 3 repeats (81/84, only HL-005 wrong), so it becomes a miss until the
prompt carries answer 7; IN-013's over-claim (2 of 3) becomes right on status,
and its code is scored for the first time. Trade-off: the key is not changed
now; one fix script covers every AIML-3338 label and runs once, after answers
5 and 6, so the key and the baselines change once.

### D-92 · PR review, fourth round: one development run against five; the false-positive side

The reviewer: (1) one `development` agent run cannot show a rate, so "the
agent's disposition is the same" is not supportable; "no detectable
difference" is. (2) The quote rule was written against code 1 given to "will
email quote" in some runs; the table shows only the positive case (MH-006).
Show the false-positive side per case, from existing runs. (3) The
description's quote rule leaves out "a quote to be sent later is not code 1",
which the shipped rule (extract(), behavioral_rules.yaml, README) says.
Decision: tools/quote_cases.py (codes only) prints, for the 18 golden notes
that mention a quote, every topic's key and what each run saved: development
(full-20261119-182215), the three runs with the cue but not the rule
(full-20261117-001317, -025305, -110639, D-83) and the five baseline runs;
per run, code 1 where the key is not 1. The description says "no detectable
difference" and states the rule as shipped. The README's "both got it right"
for code 5 was false for the agent (HL-010 in 2 of 5 runs) and is corrected.
Trade-off: no new development run (about 1.5 h); one development run cannot
give a rate, which the reply says.
Measured (quote_cases.py, 18 quote notes, 9 runs): code 1 where the key is
not 1 -- development 0 (1 run); cue without the rule 1, 5, 5 (11 in 3 runs,
every one a quote for other products: HS-002 lampshades x3 in 2 runs, MH-003
Moen parts in 3, IS-001 doors once, TR-008 once); branch 0, 1, 1, 0, 1 (3 in
5 runs: HL-001's full-size refrigerator under a compact-appliances topic
twice, IS-001 once). Key-1 topics right (MH-006, HL-005): development 0 of 2;
cue only 2 of 2 in every run; branch 1 of 2 in every run (MH-006 always,
HL-005 never: the "to be sent later" clause). HS-002 ("will email quote"):
development 99, cue only 1 in 2 of 3 runs, branch 99 in 4 runs (the fifth
lost to the coverage reply). So the false code 1s were the branch's own cue
(D-81), not development's; the rule's "other products" clause removed most of
them; its "to be sent later" clause only cost HL-005, which answer 5 says is
1.

### D-93 · Answers 5 and 6: a quote asked for, and a quote to be sent, are code 1

The product manager: 5. the customer asks for a quote on the campaign's
products ("she asked me for a quote on the microwaves", "he'll send me what he
orders so I can quote it"): Create Opportunity. 6. the rep offers to send a
quote nobody asked for ("I'll email her a quote"): Create Opportunity.
Consequence: the quote rule this branch ships says the opposite in five places
(extract()'s CODES_RULE, behavioral_rules.yaml, the dispositions.yaml comment
and its uncued "send a quote", the README, test_extraction's registry test):
"a quote to be sent later is not code 1". HL-005's key (1) is right by answer 5,
so it is no key correction: the branch's miss on it is the rule's. The agent's
YAML rule is live in production once merged, so as written it would turn a
code the business calls 1 into 99 there. "A quote for other products" and "the
rep asking for an order" are not touched by the answers and stay not code 1
(HS-002: lampshades, none of its three topics' products, stays 99).
Open: whether the rule is corrected in this PR or the agent's YAML change
leaves the PR (the reviewer's own option) -- the user's call.

### D-94 · The quote rule follows answers 5 and 6, in this PR

Decision (the user's): corrected here, since the agent's rule goes live with
the merge. Rule, in both prompts: a quote for that topic's products is code 1
-- given, asked for by the customer, or to be sent by the rep; a quote for
other products, or the rep asking for an order, is not. Every false code 1
measured (D-92) was a quote for other products, so that clause stays; the
"to be sent later" clause only cost HL-005. The agent's worked example
("interested and asked for a quote" -> 99) contradicted answer 5 and now
teaches 99 with interest alone (no quote, no order). The registry cues stay
as they are ("gave a quote" only): a cue word cannot carry "for that topic's
products". The README states the rule as it ships. Tests: the new wording in
both prompts, the old wording gone, the old worked example gone (each checked
against the committed files, which fail them).
Measure: tools/quote_probe.py (extract(), 8 golden cases and 8 written cases,
5 repeats; answer 6 has no golden note, so only written cases test it); one
extract() golden run against development; two agent full runs against the
five-run baseline, read with quote_cases.py next to the earlier runs.
Rejected: moving the agent's YAML change out of the PR -- the committed
baseline was taken with it, so it would need four more development runs.
Trade-off: about 3.5 hours of runs; AIML-3338 loses answers 5 and 6 and
HL-005.
Probe (probe-20261123-225611, 5 repeats): right in 80 of 80. HL-005 code 1
5/5; MH-006 code 1 5/5; HS-002 (lampshades), IS-001, HL-014 99 5/5; MH-003,
TR-008, HL-001 not discussed 5/5; written: quote given, asked for, items to
be sent to quote, rep will email a quote -- code 1 5/5 each; quote asked on
other products 99 x3 / 3 x2 (never 1; the note says no interest); rep will
email a quote for other products 99 5/5; interest only and asking for an
order 99 5/5. Full suite on dev: 425 passed, 1 xfailed.
extract() golden run (extract-20261123-225849, 3 repeats) against development
(extract-20261116-230453) and the previous branch run (extract-20261122-210606):
disposition 81/84 = 96.4 (95.2; 96.4), 27 of 28 by majority (27; 27), 0 topics
differ between repeats; paired with development 26 both right, MH-006 only
here, IN-008 only there, p = 1.0. HL-005 now right 3/3 (answer 5). New miss:
IN-008 ("Orders placed last week", key 2) 99 in 3/3 -- no quote in the note;
it was 99 once in three in an earlier run (D-79 era), so a borderline case;
whether the new wording tipped it is probed (tools/in008_probe.py). Event type
93.0 (91.1; 94.2; this run's repeats 91.9-94.2): the 3/3 misses are the
no-contact notes AIML-3338 corrects (IS-010, IS-011, MH-013), IS-005 and
IS-012 (Meeting -> On-site, 1/3 on development). Topic status 99.2 (99.5;
99.5): IN-013 over-claimed 3/3, right once AIML-3338 applies answer 8.
Faithfulness 88.5 (90.7; 91.8; repeats 84.4-91.1, the judge is the same
model): flagged 3/3 IS-005, IS-007, MH-005, MH-014. Fields: value accuracy
P1 80.2 (80.7; 79.6), invented 1.2 (1.6; 1.2). Cost $3.85 per 1,000.
IN-008 probe (10 repeats per arm): the rule before answers 5-6 gives code 2
in 9 of 9 (one call error); the rule now gives 99 x5, 2 x4, 10 x1. So the
new wording caused the miss, though the note has no quote. Likely: "A quote
for that topic's products is code 1: ..." reads wider than "A quote is code
1 only when ...", and the note also states future work ("install early
July"). Next: the same meaning in the old frame ("A quote is code 1 only when
it is for that topic's products: ..."), probed on IN-008 and every quote case
against the wording now (tools/rule_variant_probe.py). The agent's YAML
wording is not touched by this; its runs go on.

### D-95 · extract()'s quote rule in the old "only when" frame

Measure (tools/rule_variant_probe.py, the two wordings in one sitting, the
same meaning): IN-008 code 2 in 7 of 10 with "A quote is code 1 only when it
is for that topic's products: ...", 5 of 10 with the wording of D-94 (4 of 10
in the IN-008 probe; the rule before answers 5-6: 9 of 9). Every quote case
right in both arms (8 golden cases and 8 written, 5 repeats each); 122 of 125
against 120 of 125 overall, the gap all IN-008.
Decision: CODES_RULE takes the "only when" frame; the probe ran this exact
text. The meaning (answers 2, 5, 6) is unchanged; test_extraction asserts the
new sentence. The agent's YAML is not changed (its runs were under way).
Why: never worse on any case, better on IN-008, and the frame Suresh already
reviewed. The gain is not significant (7/10 against 9/20 across both probes),
so it is a tie-break, not a proof.
Known limit: IN-008 stays at about 7 in 10, below the 9 of 9 of the old rule.
Likely cause: the old rule held code 1 to a quote "already given"; the rule
the business asked for also counts what will happen (answer 6), and IN-008
states future work next to an order already placed. That cannot be removed
without dropping answer 6.
Re-measure: one extract() golden run with this text, against development and
extract-20261123-225849.
Trade-off: one more extract() run (under an hour).
Result (extract-20261124-010326, 3 repeats) against development
(extract-20261116-230453) and the D-94 run (extract-20261123-225849):
disposition 81/84 = 96.4 (95.2; 96.4), 28 of 28 by majority (27; 27), 3 of
28 topics differ between repeats; paired with development 27 both right,
MH-006 only here, none only there, p = 1.0. IN-008 2 of 3 right (one 10).
HL-005 and MH-006 right 3/3. The other two one-in-three misses are topic
status, not the quote rule (neither note has a quote): IS-002 (key discussed,
99; the note uses "everyday essentials" to sell blinds, a borderline mention)
and IS-010 (a two-line note, "Revisit severe weather", one of the no-contact
notes AIML-3338 corrects). Event type 95.3 mean (91.1; 93.0; repeats
93.0-96.5); 3/3 misses IS-011, MH-013 (AIML-3338's no-contact notes). Topic
status 98.7 (99.5; 99.2): IN-013 over-claimed 3/3 (answer 8 makes it right),
IS-002 and IS-010 1/3. Faithfulness 89.3 (90.7; 88.5; repeats 86.7-91.1),
flagged 3/3 IS-005, IS-007, MH-014, TR-007 (TR-007, a seven-word note, is new
3/3; its cause goes with the other flagged summaries to AIML-3338). Fields:
value accuracy P1 80.0 (80.7; 80.2), invented 1.4 (1.6; 1.2). Cost $3.86 per
1,000. Against the agent baseline: improved on all but disposition and
invented fields, both within noise.

### D-96 · The agent on the new quote rule: two full runs

Runs full-20261123-230355 and full-20261124-014538 (behavioral_rules.yaml
with answers 2, 5, 6; the agent's YAML not changed by D-95). Both PASS
against the five-run baseline, every metric within noise (disposition 85.7
and 89.3 against 83.6; the first run lost HS-005 and IS-012 to connection
drops, 2 of 90, under the 10% limit). Paired with development's one run
(full-20261119-182215): 24 of 28 by majority each side; new only HL-005,
HL-008, MH-006; development only HL-002 (the harness's coverage reply),
IS-001 (code 1, below) and MH-002 (key 7, AIML-3338 makes it 5); p = 1.0.
Quote notes (tools/agent_results.py): key-1 topics (HL-005, MH-006) right 2
of 2 in both runs (development 0 of 2; the earlier branch rule 1 of 2 in
every run). Code 1 where the key is not 1: 2 and 3 (IS-001 both runs, IS-013,
IS-009, MH-003), against 0, 1, 1, 0, 1 for the five runs on the rule before
answers 5-6 and 0 for development. All four are quotes for products the
campaign is not about (bifold doors; an updated quote with no campaign
named; appliances under an essentials and a severe-weather campaign; Moen
parts), i.e. the agent applies "a quote is code 1" without the "for that
topic's products" part once the rule counts quotes asked for or to be sent.
extract() on the same notes: IS-001 and MH-003 right 5/5 in both probes and
3/3 in both golden runs; no false code 1 in extract-20261124-010326.
Decision: no agent fix in this PR (the agent is being replaced by extract(),
and a prompt change would need a new five-run baseline); stated in the
description and the README; the agent's false code 1s go to AIML-3338's
comparison.
Trade-off: the live agent, once merged, gives about 2 more right code 1s and
2-3 more wrong ones per 90 notes than the branch's earlier rule; development
gives no code 1 on these notes at all.

### D-97 · Local review: the agent keeps the rule its baseline measured; stale text fixed

The reviewer: (1) on the live agent the business's rule gains one topic
(HL-005) and adds 2-3 false code 1s a run, and the five-run baseline was
taken on the earlier rule, so the shipped prompt had no baseline; (2) "Qty
[10-12] units stays in a field" is wrong in a note of 12 or more sentences
(3 of the 90 golden notes: IS-001, IS-003, MH-015, counted here with
sentences()); (3) dispositions.yaml's 99 comment still said a quote asked
for has no code; (4) its code-1 comment gave a reason that holds for "gave a
quote" too; (5) HANDOFF's baseline section described the three-run baseline;
(6) note wording ("will email quote", lampshades, doors) in the README and
the description; (7) the baseline figures need `baseline show` from dev.
Decision (the user's, on 1): behavioral_rules.yaml and test_prompt_rules.py
go back to exactly the version the five-run baseline measured (a quote
already given for that topic's products; "will email quote" stays as the
prompt's own example, unchanged, so the baseline still describes it). The
live agent misses a quote asked for or to be sent until extract() replaces
it; extract() keeps the business's rule. Why: fewer false Create
Opportunity codes in production (0-1 a run against 2-3) and a baseline that
measures the shipped prompt; the business's rule on the agent was tried (two
runs, D-96) and is reported as a trial. 2: docstring, README and description
state the limit; a test pins it on a 12-sentence note. 3, 4: comments
rewritten (no keyword changes). 5: HANDOFF updated. 6: the README and the
description describe cases without the notes' words; a test comment too.
7: `baseline show` added to the dev step.
Trade-off: the live agent contradicts answers 5 and 6 until the live-flow
stories swap it for extract(); disclosed in the description and README.

### D-98 · The agent's narrower quote rule needs the reviewer's and the PM's OK

The local review: with D-97, production saves a quote asked for or to be
sent as 99 (the worked example "interested and asked for a quote" -> 99, the
rule's "will email quote" not code 1), against answers 5 and 6, until
extract() replaces the agent. extract() and the agent share dispositions.yaml
but state different quote rules. Decision: said plainly in the description,
the README and the reply (which asks Suresh whether to ship it so), and a
Teams question to Jeremy; merge only with both OKs. If either says no: the
business's rule goes on the agent with a new five-run baseline (about 7
hours), accepting 2-3 false code 1s a run.

### D-99 · Both prompts carry the business's answers (D-97's agent revert dropped)

The user's call: the business answered, so its rule goes in both prompts and
AIML-3152 closes. The agent's prompt stays as committed on dev in 56ef13e
(answers 2, 5, 6); D-97's revert was never committed on dev and is dropped,
and D-98's questions are not needed. Kept from the local review: the field
bracket limit (docstring, README, description, test), the two
dispositions.yaml comments, the note wording out of the README, description
and a test comment. Disclosed: on the agent the rule gets HL-005 and MH-006
right and adds 2-3 false code 1s a run (0-1 with the narrower rule, 0 on
development); the committed baseline was taken with the narrower rule and
both runs with the shipped rule were PASS against it.
