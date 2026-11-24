# How execution moves through the code

Which file calls which, in the order it happens. Four paths are covered: the
app starting, one dictation from microphone to saved record, the agent eval
harness, and the `extract()` eval (AIML-2929). Reasons for the design choices
are in `decisions.md`; entries are cited as D-nn.

Paths are relative to `sell-n-tell/`.

## The files

| File | Role |
|---|---|
| `app/main.py` | FastAPI app: routes, the WebSocket, the bridge between the browser and ADK's live runner, the session service, the watchdog nudges |
| `app/voice_notes_agent/agent.py` | Builds the ADK `Agent`: Live model, tools, and the system instruction assembled per request |
| `app/voice_notes_agent/tools.py` | The two tools the model can call: `stage_visit_notes`, `commit_visit_notes` |
| `app/voice_notes_agent/notes_workflow.py` | Business rules: validation, staging, the coverage check, confirmation text, the commit gates, the in-memory record store |
| `app/voice_notes_agent/turn_guard.py` | Counts real rep turns and readbacks; the tools ask it whether a save is allowed |
| `app/voice_notes_agent/schemas.py` | Pydantic types: `DiscussionTopic` (a tool argument), `TopicOutcome`, `CommitResult` |
| `app/voice_notes_agent/live_credentials.py` | Pre-warmed, background-refreshed credentials for the Live connection |
| `app/voice_notes_agent/rate_limit.py` | One retry after an HTTP 429, for the session writer |
| `app/voice_notes_agent/prompt_blocks.py` | The planned-topics block of the system instruction (import-safe, so tests read the exact text) |
| `app/voice_notes_agent/resources/behavioral_rules.yaml` | The agent's fixed instructions |
| `app/voice_notes_agent/resources/dispositions.yaml` | The disposition registry (codes 1–10, 99) |
| `app/static/js/app.js` | Browser client: topic picker, session creation, WebSocket, mic and playback, record card |
| `app/static/js/audio-recorder.js`, `audio-player.js`, `pcm-*-processor.js` | Audio worklets: 16 kHz PCM up, 24 kHz PCM down |
| `evals/agent_eval/` | The agent eval harness (the gate) |
| `evals/adk_eval/` | The same cases through ADK's own eval service |
| `app/extraction/`, `evals/extract_eval/` | `extract()` and its eval (on the AIML-2929 branch) |

---

## 1. The app starts

```
uvicorn app.main:app
  main.py (module import)
    ├─ import voice_notes_agent.agent
    │    ├─ notes_workflow (import) ── loads resources/dispositions.yaml
    │    ├─ tools (import) ─────────── binds notes_workflow + turn_guard
    │    ├─ live_credentials.build_prewarmed_live_client()   ← one blocking token fetch, here only (D-26)
    │    ├─ loads resources/behavioral_rules.yaml
    │    ├─ notes_workflow.get_agent_config()               ← event types + registry, fixed for every call
    │    └─ Agent(model=Gemini(live model, client=live_client),
    │             instruction=voice_notes_instruction,
    │             tools=[stage_visit_notes, commit_visit_notes])
    ├─ session_service = NonBlockingVertexAiSessionService(...)   (D-23, D-24)
    ├─ analytics plugin only if BQ_ANALYTICS_ENABLED (off by default, D-27)
    ├─ runner = Runner(agent, session_service, plugins)
    └─ Gemini.connect wrapped to log connection timing
  lifespan()
    ├─ live_credentials.start_background_refresh(live_client)   ← keeps the token valid
    └─ _periodic_staged_notes_prune()  → notes_workflow.prune_stale_staged_notes() every 5 min
```

`agent.py` must build the Live client itself: `main.py` imports it, and the
agent is fully constructed, before any code in `main.py` runs.

---

## 2. One dictation, end to end

### 2.1 Before speaking: create the session

```
app.js  ensureSession()
  └─ POST /api/sessions {user_id, planned_topics: [...], campaign_type}
       main.py create_session_endpoint()
         └─ session_service.create_session(state={planned_topics, campaign_type})
              → Vertex AI Agent Engine mints the session id
       ← {status: "ok", session_id}
app.js  connectWebsocket()  →  WS /ws/{user_id}/{session_id}
```

The planned topics travel only in the POST. The WebSocket's `planned_topics`
query value is logged and ignored (D-29).

### 2.2 The WebSocket attaches

```
main.py websocket_endpoint()
  ├─ ids must match ^[a-zA-Z0-9_-]{1,64}$            else close 1008
  ├─ _acquire_session_slot(session_id)                already live → close 4409 "session_busy" (D-28)
  └─ _run_dictation_session()
       ├─ session_service.get_session()                unknown id → close 4404
       ├─ LiveRequestQueue()
       ├─ downstream_task  (started first; it opens runner.run_live)
       ├─ upstream_task
       └─ sends {"type": "live_ready"} once the Live connection is up
```

### 2.3 Audio and text go up

```
browser mic → audio-recorder.js worklet → 16 kHz PCM, 20 ms chunks → WS (binary)
main.py upstream_task
  ├─ binary frame → live_request_queue.send_realtime(Blob audio/pcm;rate=16000)
  └─ {"type": "text"} frame (typed turns; the eval uses these)
        ├─ turn_guard.record_user_turn(session_id)    ← a typed turn is a real rep turn
        └─ live_request_queue.send_content(...)
```

### 2.4 Events come down, and the model calls a tool

ADK sends each request to Gemini Live with the instruction built by
`agent.voice_notes_instruction(ctx)`:

```
behavioral_rules.yaml
+ prompt_blocks.format_planned_topics_block(ctx.state[STATE_PLANNED_TOPICS])
+ _format_config_block(get_agent_config())   (event types, disposition registry)
```

`main.py downstream_task` iterates `runner.run_live(...)`. For every event it:

- logs it (`_log_event`);
- on a finished, non-empty rep transcription, calls
  `turn_guard.record_user_turn` and cancels pending nudges;
- on a `stage_visit_notes` response, calls `turn_guard.mark_awaiting_readback`;
- on the agent's finished speech, calls `turn_guard.record_agent_speech`, which
  is how the guard knows the readback was actually spoken;
- forwards the event to the browser as JSON;
- arms a watchdog nudge if the model owes a readback or a closing line and stays
  silent (D-14).

Every event ADK appends also goes through the session service (§2.7).

### 2.5 Staging: `stage_visit_notes`

ADK calls the tool in-process when the model emits the function call.

```
tools.stage_visit_notes(event_type, executive_summary, raw_transcript_backup, topics, tool_context)
  ├─ _normalize_topics()                       repair malformed topic objects
  ├─ empty topics and no non-blank planned topic → {status: "incomplete"} (D-16)
  ├─ notes_workflow.validate_payload()          event type and codes allowed? else {status: "rejected"}
  ├─ notes_workflow.stage_notes(payload, previous_session_id, planned_topics, session_id)
  │    ├─ code 99 → needs_manual_review = True                       (D-06)
  │    ├─ previous record? → this is a correction; mark it superseded (D-09)
  │    ├─ allow_skips = previous is not None                         (D-07)
  │    ├─ build_confirmation_text()  or  build_change_confirmation()
  │    ├─ compute_missing_topics()   exact label, ignoring case/spacing (D-17)
  │    └─ _STAGED_NOTES[session_id] = record
  ├─ tool_context.state: staged session id, staged_record (for rehydration), commit flags cleared
  ├─ turn_guard.snapshot()                     the next save needs a reply after this point
  └─ returns {status: "staged", confirmation_text, missing_topics, instruction_for_model}
```

The model then speaks `confirmation_text`. If topics are missing it is a
reminder, the rep answers, and the model calls `stage_visit_notes` again with
the full record. That is the correction path: the new record supersedes the
old, and `discussed=false` rows now count as coverage.

### 2.6 Saving: `commit_visit_notes`

```
rep: "save it"  → finished transcription → turn_guard.record_user_turn
model calls commit_visit_notes(tool_context)
  tools.commit_visit_notes
    ├─ nothing staged → {error: "no_staged_notes"}
    ├─ record missing from memory but in session state → notes_workflow.rehydrate_staged()
    ├─ turn_guard.confirmation_was_read()   else {error: "confirmation_not_read"} + the text to say   (D-11)
    ├─ turn_guard.has_new_reply()           else {error: "no_confirmation_heard"}
    └─ notes_workflow.commit_notes(session_id, confirmed=True)
         ├─ already committed → return the same CommitResult            (D-10)
         ├─ superseded → SupersededRecordError
         ├─ compute_missing_topics() not empty → IncompleteCoverageError   (coverage gate)
         └─ committed = True; CommitResult (Output2) + closing_statement
  ← {status: "success", ..., closing_statement}
model speaks the closing line
main.py: commit response seen → closing-line nudge armed if the model stays silent
app.js handleFunctionResponse(): renders the record card; startAutoCloseCountdown()
```

Each error comes back as `instruction_for_model`: what the model must say next.
The tools never raise, because an exception would kill the live stream.

### 2.7 Every event is persisted in the background

```
ADK → session_service.append_event(session, event)
  NonBlockingVertexAiSessionService
    ├─ BaseSessionService.append_event()      in-memory session updated at once
    └─ asyncio task, chained after this session's previous one (keeps order)
         _persist_cloud_event()
           ├─ builds config (content, actions, custom metadata as _compaction / _usage_metadata)
           ├─ _drop_unsupported_part_fields()   (part_metadata rejected by the API)
           ├─ once_more_on_429(events.append)   rate_limit.py
           └─ pydantic error → retry without raw_event; any other error → logged, dropped
```

### 2.8 Disconnect

```
websocket_endpoint finally:
  ├─ _release_session_slot()
  ├─ turn_guard.cleanup_session()
  ├─ notes_workflow.cleanup_session()
  └─ session_service.flush(timeout=5.0)
```

Known issue: `flush` waits on every session's pending writes, and the 5 s timeout
cancels them all, including other live sessions' (D-24).

---

## 3. The agent eval harness

```
uv run python -m evals.agent_eval.run quick|full
evals/agent_eval/run.py main()
  ├─ cases.load_cases(EVALSET)                  refuses anything but the full 90-case golden set
  ├─ cases.quick_subset()                       quick: 3 per vertical (18)
  ├─ app_running()                              starts uvicorn app.main:app if it isn't up
  ├─ _drive()  → drive.run_case(case) for each case
  │    ├─ _create_session()   POST /api/sessions {planned_topics}   (retried; a broken endpoint stops the run)
  │    ├─ websockets.connect(/ws/golden-eval/{session_id})
  │    ├─ _say(note)                            the dictation as a text turn
  │    ├─ while missing_topics(...): _say("I didn't get to that…")   up to 2 rounds; mirrors the app's rule
  │    ├─ _say("Yes, that's right. Save it.")
  │    └─ Transcript.take(event) per event: every stage call, the last = the record; commit seen; tool errors
  │    each result appended to run1.jsonl as it finishes; connection errors retried once
  ├─ _score_run()
  │    ├─ score.score_case(case, last stage args)   event type, topic status, disposition, fields
  │    └─ judge.Judge.check(note, record)           faithfulness (a Gemini call)
  ├─ score.aggregate()  → rollup
  ├─ final_scores()  → baseline.compare(rollup, baselines/golden_v1.json, mode)
  │    INVALID (exit 2): >10% failed, key checksum differs, cases missing, nothing scored
  │    REGRESSION (exit 1): a gated metric dropped beyond its noise limit
  └─ writes evals/runs/<mode>-<time>/: run1.jsonl, scores.json, final_scores.json, scorecard.md
```

Other entry points:

- `run … --rescore <run>` reads a saved `run1.jsonl`, scores it against the
  current key without the app, and writes to `<run>/rescore-<mode>/` (D-40).
- `baseline export <run> <run> <run>` turns three scored full runs into
  `evals/baselines/golden_v1.json`, with noise limits and `not_gated`.
- `diagnose <run>` groups misses by pattern.

## 4. ADK's own eval

```
uv run python -m evals.adk_eval.run quick|full
evals/adk_eval/run.py
  ├─ build_eval_set() → cases.load_cases + quick_subset  (the same golden set)
  ├─ loads app.voice_notes_agent.agent in-process (no app, no WebSocket)
  ├─ ADK LocalEvalService, one live session at a time
  │    metrics.py: event_type_accuracy, topic_status_accuracy, … → score.score_case on the
  │    last stage_visit_notes call; ADK's rubric judge on top
  └─ evals/runs/adk-<mode>-<time>/summary.json
```

## 5. `extract()` and its eval (AIML-2929 branch)

```
uv run python -m evals.extract_eval.run --model gemini-3.8-flash --thinking low --allow-labelling-model [--dispositions]
evals/extract_eval/run.py main()
  ├─ catalog.load_catalog() / fields_for(vertical)   the 11 universal + 9 vertical fields
  ├─ campaigns.load_registry()                        campaign descriptions (repaired, ~300 chars)
  ├─ dispositions.load_dispositions()                 with --dispositions: codes 1–10, 99 + cues (D-63)
  ├─ set_cases(golden | topup | synthetic)
  ├─ run_once(): 8 calls in parallel, per case:
  │    extract.extract(note, planned, vertical, fields, client, model, descriptions, thinking, dispositions)
  │      ├─ note over 10,000 characters → error_kind "input", no call (D-65, D-67)
  │      ├─ record_model(fields, planned, codes)  JSON schema; topic labels = enum of planned titles (D-51);
  │      │                                       with codes, each topic: outcome_lines + disposition_code
  │      ├─ build_prompt()                    RULES (+ the code list) + planned topics with descriptions + the note as
  │      │                                       numbered sentences, sentences(note) (D-78; no split after Mr./e.g., D-85; sq./ft./"no. 45", D-86; ft. only before lowercase, D-88)
  │      ├─ client.models.generate_content(response_schema=…, thinking_config=…)
  │      ├─ usage_of()                        tokens and seconds
  │      ├─ schema.model_validate(reply)      fails → error_kind "reply" (the model's miss)
  │      └─ postprocess()
  │           ├─ cited(evidence_lines)        evidence copied from the note's sentences by number (D-78);
  │           │                               none, or one word → "unconfirmed", summary kept (D-53, D-64)
  │           ├─ _no_refs() / _no_line_refs()  any "[n]" out of summaries; "[n]" of this note's sentences out of fields (D-84, D-85, D-86)
  │           ├─ U-10 without a number → blank (D-54)
  │           └─ code ≠ 99 whose outcome_lines give under two words → 99; not discussed → no code (D-63, D-73)
  │    to_scorer_args() → score.score_case()  the agent's scorer, so the numbers compare
  │    judge.Judge.check()                    faithfulness
  ├─ aggregate → baseline.compare(...)        against the agent's baseline (golden set only)
  └─ evals/runs/extract-<time>/: raw_<set>_r<k>.jsonl, scores_<set>.json, scorecard_<set>.md, summary.json
uv run python -m evals.extract_eval.compare <run> <run> …   the report tables, from summary.json
```

`extract()` is not called from the live app yet. The plan (architecture
proposal) is for the dialogue code to call it on the final transcript, in
place of the model filling `stage_visit_notes` itself.
