# AIML-2936: End-to-End Deployed Service Verification & Discrepancy Report

**Target Environment:** GCP Development (`sellntell-dev`)  
**Deployed Hostname:** `dev-sellntell.agents.hdsupply.com`  
**Static IP:** `35.201.127.235` (GCP External Global Load Balancer)  
**Branch / Worktree:** `feature/AIML-2936`  
**Date:** October 2026  

---

## 1. Executive Summary

As part of **AIML-2936**, the Sell 'n Tell voice notes backend service was deployed to Google Cloud Platform (GCP) utilizing:
- **Cloud Run** for containerized application execution
- **External Global HTTP(S) Load Balancer (GLB)** for TLS termination and WebSocket protocol upgrade
- **Cloud Armor** for perimeter defense and corporate network allow-listing
- **DigiCert Managed SSL Certificate** for `dev-sellntell.agents.hdsupply.com`
- **Vertex AI Gemini Live API** (deployed Cloud Run service explicitly configures `VOICE_NOTES_AGENT_MODEL=gemini-live-2.5-flash-native-audio`; `development` HEAD defaults to `gemini-3.8-live` post-PR #16) for bidirectional speech-to-speech interaction

This document details the end-to-end (E2E) testing performed directly against the deployed infrastructure, evaluates alignment with core business dictation flows, and reports observed discrepancies and architectural characteristics.

---

## 2. Architecture Under Test

```mermaid
flowchart LR
    Client["Client / Smoke Test<br/>(ws_smoke_test / ws_audio_smoke_test)"]
    DNS["DNS Override<br/>35.201.127.235"]
    Armor["Cloud Armor<br/>Perimeter Security Policy"]
    GLB["GCP Global Load Balancer<br/>Port 443 + DigiCert TLS"]
    CloudRun["Cloud Run<br/>sellntell-dev (us-central1)"]
    VertexAI["Vertex AI Gemini Live<br/>gemini-live-2.5-flash-native-audio*"]
    SessionSvc["Vertex AI Session Store<br/>(VertexAiSessionService) +<br/>In-Process Notes Workflow<br/>(_STAGED_NOTES & Locks)"]

    Client -->|SNI: dev-sellntell.agents.hdsupply.com| DNS
    DNS --> Armor
    Armor -->|Allow Corporate Traffic| GLB
    GLB -->|URL Map: /api/*, /ws/*, /healthz| CloudRun
    CloudRun <-->|Bidirectional Audio/Text WebSocket| VertexAI
    CloudRun -->|Stage / Commit Visit Notes| SessionSvc
```

*\*Note: Deployed revision `sellntell-dev-00002-hqt` explicitly configures `VOICE_NOTES_AGENT_MODEL=gemini-live-2.5-flash-native-audio`. `development` HEAD defaults to `gemini-3.8-live` (PR #16).*

### Key Ingress & Security Constraints:
1. **Network Routing**: Public DNS for `dev-sellntell.agents.hdsupply.com` is pending Cloudflare proxy cutover. Connections route directly to the GLB static IP `35.201.127.235` while preserving TLS Server Name Indication (SNI) for standard certificate validation.
2. **Perimeter Firewall**: Cloud Armor security policies restrict ingress to the corporate network / VPN. Calls originating outside the allow-list are rejected with HTTP 502 Bad Gateway.
3. **Identity & Access Management (IAM)**: Cloud Run ingress requires Google Cloud Identity authentication (Bearer Token) belonging to authorized invoker identities pending authorization of the public invoker exception.

---

## 3. Test Methodology & Tooling

Automated test tooling was developed on branch `feature/AIML-2936` to provide reproducible, non-interactive verification without hardcoding secrets:

### A. Protocol & Multi-Turn Logic Smoke Test (`scripts/ws_smoke_test.py`)
- Mints sessions via `POST /api/sessions`.
- Connects to `wss://dev-sellntell.agents.hdsupply.com/ws/smoke_tester/{session_id}`.
- Executes 8 business scenarios across single and multi-turn conversations:
  1. `clean_save`: Standard on-site dictation $\rightarrow$ staging $\rightarrow$ commit.
  2. `correction`: Dictates notes $\rightarrow$ corrects event type to phone call $\rightarrow$ commit.
  3. `correction_summary`: Dictates notes $\rightarrow$ updates summary details $\rightarrow$ commit.
  4. `correction_disposition`: Dictates notes $\rightarrow$ changes disposition to Price too high for budget (mapping to code 8, Pricing concerns) $\rightarrow$ commit.
  5. `correction_add_topic`: Single topic first $\rightarrow$ adds missing planned topic on second turn $\rightarrow$ commit.
  6. `missing_topic`: Planned topic omitted $\rightarrow$ rep supplies topic $\rightarrow$ commit.
  7. `multi_topic`: Dictates multi-topic notes in a single turn $\rightarrow$ commit.
  8. `silence_nudge`: 16s quiet period $\rightarrow$ dictation $\rightarrow$ commit.

### B. Native Audio Loop Smoke Test (`scripts/ws_audio_smoke_test.py`)
- Emulates the browser AudioWorklet by streaming real **16kHz 16-bit mono PCM audio** chunks (20ms / 640B) from pre-recorded WAV fixtures:
  - `dictation_pricing.wav` (9.46s spoken dictation)
  - `confirm_save.wav` (1.45s "Save it.")
  - `correct_meeting.wav` ("Actually change that to a meeting.")
- Queries `/api/config` dynamically for `vad_silence_ms` (plus safety margin) to trigger Server-Side VAD.
- Captures and validates return 24kHz native audio readback streamed by Gemini Live.
- Validates 10 distinct audio pipeline invariant gates.

### C. One-Click Automated Runner (`scripts/run_smoke_test.ps1`)
- Automatically discovers the workspace Python virtual environment.
- Automatically acquires the Google Cloud Identity Token via `gcloud auth print-identity-token`.
- Binds configuration from `.env` (`DEPLOYED_BASE_URL`, `DEPLOYED_STATIC_IP`).
- Supports `-Audio` switch to toggle between protocol and live audio streaming.
- Propagates process exit codes accurately for automated pipelines.

---

## 4. Test Execution Results

All numbers and metrics reported in this section were collected against deployed serving revision **`sellntell-dev-00002-hqt`** (container image digest `us-east4-docker.pkg.dev/prj-hds-np-data/agent-images/sell-n-tell@sha256:4d5ddee558ecfe3823022808839b868ef309aa29028a4cd1ca81b3c26b5d8ea4`) driven by smoke test tooling on branch **`feature/AIML-2936`**. Upstream audio packet counts and bytes are deterministic given identical 16kHz PCM WAV fixtures and client chunking (20ms / 640B).

> [!IMPORTANT]
> **Deployed Configuration & Image Divergence from `development` HEAD:**  
> As documented in §5 (Discrepancy 1), serving revision `sellntell-dev-00002-hqt` was built from base commit `f4f061aaa6b97171edf815a5877d50eaaa5423b9` (PR #10, dated 15 October 2026). Compared with `development` HEAD (which includes updates through late November 2026), this deployed configuration reflects the codebase as of mid-October 2026 and features:
> - **Deployed configuration sets older model:** The service environment explicitly configures `VOICE_NOTES_AGENT_MODEL=gemini-live-2.5-flash-native-audio`, whereas `development` HEAD defaults to `gemini-3.8-live` ([PR #16](https://bitbucket.org/fm_ebiz/sell-n-tell/pull-requests/16), 30 October 2026);
> - **Older prompt rules:** prior to the prompt and instruction updates in [PR #11](https://bitbucket.org/fm_ebiz/sell-n-tell/pull-requests/11) (26 October 2026);
> - **Absence of Silence Watchdog:** prior to the background watchdog implementation in [PR #9](https://bitbucket.org/fm_ebiz/sell-n-tell/pull-requests/9) (20 October 2026);
> - **Absence of Confirmation Intent Classifier:** prior to the structured classifier gate in [PR #18](https://bitbucket.org/fm_ebiz/sell-n-tell/pull-requests/18) (19 November 2026), which validates confirmation intents via `gemini-3.8-flash` on the global Vertex AI endpoint before committing notes.
>
> Consequently, every test metric, audio chunk count, latency measurement, and scenario outcome in §4 describes a build from 15 October 2026 running the explicitly configured 2.5 model. These results validate the deployment, load balancer, and pipeline mechanics of revision `sellntell-dev-00002-hqt`, but do not reflect the current runtime behavior of `development` HEAD today.

### 4.1 Live Audio Pipeline Verification (`ws_audio_smoke_test.py -Audio`)
**Target:** `wss://dev-sellntell.agents.hdsupply.com/ws`  
**Serving Revision:** `sellntell-dev-00002-hqt`  
**Execution Status:** **10/10 GATES PASSED (100% SUCCESS)**

| Gate | Verification Check | Actual Result | Status |
| :---: | :--- | :--- | :---: |
| 1 | WebSocket Handshake | Connected to `/ws/audio_smoke_tester/{session_id}` over TLS | **PASS** |
| 2 | Gemini Live Initialization | Received `live_ready` signal from Vertex AI within deadline | **PASS** |
| 3 | Upstream Audio Streaming | Streamed 787 PCM chunks (503,680 bytes) at 20ms pacing | **PASS** |
| 4 | Server-Side Speech-to-Text | Gemini transcribed rep voice verbatim (`inputTranscription`) | **PASS** |
| 5 | Tool Invocation (Staging) | Model invoked `stage_visit_notes` with valid arguments | **PASS** |
| 6 | Staging Gate Validation | Backend validated notes and returned `status: staged` | **PASS** |
| 7 | Native Audio Readback | Received 10 chunks (98,426 bytes) of 24kHz spoken audio | **PASS** |
| 8 | Tool Invocation (Commit) | Model recognized "Save it." and invoked `commit_visit_notes` | **PASS** |
| 9 | In-Process Dictation Workflow Commit Gate | All gates satisfied; visit committed with `status: committed` / `success` | **PASS** |
| 10 | Post-Commit Spoken Closing Delivery | Gemini delivered final verbal closing statement after commit | **PASS** |

### 4.2 Business Protocol & Correction Scenarios (`ws_smoke_test.py`)

| Scenario | Key Business Flow Tested | Model Tool Calls | Verification |
| :--- | :--- | :--- | :---: |
| `clean_save` | Single-turn dictation + immediate confirmation | `stage_visit_notes` $\rightarrow$ `commit_visit_notes` | **PASS** |
| `correction` | Event type modification (On-site visit $\rightarrow$ Meeting) | `stage_visit_notes` $\rightarrow$ `stage_visit_notes` $\rightarrow$ `commit_visit_notes` | **PASS** |
| `correction_summary` | Summary correction ("Actually met with finance team") | `stage_visit_notes` $\rightarrow$ `stage_visit_notes` $\rightarrow$ `commit_visit_notes` | **PASS** |
| `correction_disposition` | Disposition change ("Price too high for budget") | `stage_visit_notes` $\rightarrow$ `stage_visit_notes` $\rightarrow$ `commit_visit_notes` | **PASS** |
| `correction_add_topic` | Supplying omitted planned topic on follow-up turn | `stage_visit_notes` $\rightarrow$ `stage_visit_notes` $\rightarrow$ `commit_visit_notes` | **PASS** |
| `missing_topic` | Prompting rep for planned topic before allowing save | Readback identifies missing topic $\rightarrow$ covered $\rightarrow$ committed | **PASS** |
| `multi_topic` | Capturing multiple planned topics in single dictation | Stages multiple topic dispositions $\rightarrow$ committed | **PASS** |
| `silence_nudge` | Session survival through 16s dead air | Connection persisted across GLB $\rightarrow$ Turn 2 completed | **PASS (watchdog gap: verbal nudge inactive)** |

---

## 5. Identified Discrepancies & Gaps

### Discrepancy 1: Silence Watchdog Verbal Nudge Inactive on Serving Revision
- **Observation:** In `silence_nudge`, when the client remained silent for 16 seconds, the agent produced no verbal prompt/nudge (*"Are you still there?..."*).
- **Test Script Behavior:** The smoke test runner detects the absence of the verbal nudge and logs a discrepancy. In standard mode, it continues to Turn 2 to verify session survivability (exiting 0); in `--strict` mode, this discrepancy fails the run (exit code 1).
- **Serving Configuration Inspected:**
  - **Cloud Run Revision:** `sellntell-dev-00002-hqt` (deployed `2026-10-29T23:21:15Z`).
  - **Image Digest:** `us-east4-docker.pkg.dev/prj-hds-np-data/agent-images/sell-n-tell@sha256:4d5ddee558ecfe3823022808839b868ef309aa29028a4cd1ca81b3c26b5d8ea4`.
  - **Explicit Environment Variables:**
    - `VOICE_NOTES_AGENT_MODEL=gemini-live-2.5-flash-native-audio` (explicitly pins the 2.5 model; overrides the code default of `gemini-3.8-live` at `development` HEAD).
    - `VOICE_NOTES_VAD_SILENCE_MS=2000` (differs from the code default of `2500`).
    - `VOICE_NOTES_AUTO_CLOSE_DELAY_S=10` (equals the code default of `10`).
    - `VOICE_NOTES_RECONNECT_SAME_SESSION=false` (equals the code default of `False`).
    - `VOICE_NOTES_SILENCE_TIMEOUT_SECONDS` is omitted from the revision's container environment (falling back to the `config.py` default of 15.0s).
- **Root Cause & Log Evidence:**
  - Cloud Logging on revision `sellntell-dev-00002-hqt` confirms that no `SilenceWatchdog started` log entries appear anywhere across the revision's entire lifetime.
  - **Cloud Logging Query Filter (Negative Evidence over Full Revision History):**
    ```
    resource.type="cloud_run_revision" resource.labels.service_name="sellntell-dev" resource.labels.revision_name="sellntell-dev-00002-hqt" textPayload=~"SilenceWatchdog"
    ```
    *Result:* **0 log entries** across the revision's full history (including active smoke test session runs on Nov 3, 4, 5, 6, and 11).
  - **Cloud Logging Baseline Control (Proving Active Sessions on Revision):**  
    To verify that WebSocket sessions were actively executing and logging on this revision (disproving the possibility that 0 matches resulted from an idle service), the revision's full history was queried for upstream audio ingestion events:
    ```
    resource.type="cloud_run_revision" resource.labels.service_name="sellntell-dev" resource.labels.revision_name="sellntell-dev-00002-hqt" textPayload=~"Upstream audio"
    ```
    *Result:* **71 log entries** (56 on Nov 3, 15 on Nov 6) across test sessions, confirming active WebSocket connections and audio processing occurred on this revision. (Note: the 787 chunks reported in §4.1 reflect client-side telemetry tracked by the smoke test runner's internal chunk counter, whereas Cloud Run server logs emit periodic progress lines every 50 chunks).
  - **Codebase Provenance:** While revision `sellntell-dev-00002-hqt` was deployed on `2026-10-29T23:21:15Z`, the deployed Artifact Registry image digest (`sha256:4d5ddee558ecfe3823022808839b868ef309aa29028a4cd1ca81b3c26b5d8ea4`) pinned in Terraform was built from base commit `f4f061aaa6b97171edf815a5877d50eaaa5423b9` (PR #10, merged `2026-10-15T14:36:53Z` into `development`), which predated the merge of PR #9 (`feature/AIML-2910`, commit `3095257` merged `2026-10-20T08:47:15Z`). Because the image was built from code prior to PR #9, the silence watchdog background task logic (`SilenceWatchdog` class defined in `app/voice_notes_agent/silence_watchdog.py` and instantiated in `app/main.py`) was not present in the deployed container image. (Note: local verification of `silence_nudge` passing in strict mode was executed against commit `e1f787b` [the base of `feature/AIML-2936`, post-PR #16 / pre-PR #18]; note that [PR #18](https://bitbucket.org/fm_ebiz/sell-n-tell/pull-requests/18) has since updated the watchdog so staged notes receive a single reminder before auto-closing).
- **Remediation:** 
  1. Updated `scripts/ws_smoke_test.py` with explicit discrepancy detection and `--strict` mode.
  2. Update the Terraform configuration to:
     - Bump the pinned container image digest to a build artifact containing `development` HEAD (post-PR #9 / commit `3095257`, post-PR #16 / merge commit `b2266c4`, feature commit `f072ad5`, and post-PR #18 / merge commit `c5b76c3`).
     - Update the `VOICE_NOTES_AGENT_MODEL` environment variable in the Cloud Run service definition—either explicitly setting it to `gemini-3.8-live` or removing the environment variable entirely so the application's built-in default (`gemini-3.8-live` at `development` HEAD) applies. (Confirmed locally that `gemini-3.8-live` operates successfully with the dev service's project and location).
     - Configure and verify Confirmation Intent Classifier settings ([PR #18](https://bitbucket.org/fm_ebiz/sell-n-tell/pull-requests/18) / AIML-3012):
       - Ensure `CONFIRMATION_*` environment variables are verified in Terraform (`CONFIRMATION_INTENT_MODEL=gemini-3.8-flash`, `CONFIRMATION_LOCATION=global`, `CONFIRMATION_TIMEOUT_S=4.0`, `CONFIRMATION_MAX_ATTEMPTS=2`).
       - Ensure the Cloud Run service account has IAM permissions (`roles/aiplatform.user`) and network egress to reach Vertex AI's **global endpoint** (`CONFIRMATION_LOCATION=global`). This endpoint is distinct from the regional Live API endpoint. Any classifier connection failure or timeout degrades safely to `unclear_confirmation`, which blocks `commit_visit_notes` and causes all `EXPECT_COMMIT` scenarios (such as `clean_save`) to fail.
     - Apply the Terraform configuration and redeploy the Cloud Run service.
     - Before executing smoke tests, check the revision startup logs on the newly deployed revision to verify that the confirmation classifier startup probe succeeded:
       - **Positive verification (probe success):**
         ```
         resource.type="cloud_run_revision" resource.labels.service_name="sellntell-dev" resource.labels.revision_name="<new-revision>" textPayload=~"active startup probe SUCCEEDED"
         ```
         *Requirement:* At least **1 log entry per started container instance** confirming successful classification (`intent=confirm`) against the global endpoint.
       - **Negative verification (probe failures and timeouts):**
         ```
         resource.type="cloud_run_revision" resource.labels.service_name="sellntell-dev" resource.labels.revision_name="<new-revision>" textPayload=~"active startup probe (failed|timed out)"
         ```
         *Requirement:* Exactly **0 log entries**. Because the application configures plain-text logging via `logging.basicConfig` (`%(asctime)s - %(name)s - %(levelname)s - %(message)s`), Cloud Run ingests `logger.error(...)` lines with `DEFAULT` severity rather than `ERROR`, so filtering on `textPayload` is required to match all three probe error patterns (`failed: expected 'confirm', got ...`, `failed with error: ...`, and `timed out after ...`).
         *Note on cold-start probe budget:* The first-call startup probe enforces a 4.0s budget (`CONFIRMATION_TIMEOUT_S`), so a slow cold first call during container initialization can log a one-off timeout (`timed out after 4.0s`) that does not recur once warmed. If this occurs, redeploy or re-check rather than treating a single cold-start timeout as a permanent classifier failure.
       - *(Optional secondary check for unhandled lifespan exceptions / imports):*
         ```
         resource.type="cloud_run_revision" resource.labels.service_name="sellntell-dev" resource.labels.revision_name="<new-revision>" textPayload=~"Failed to pre-warm or probe confirmation client"
         ```
         *Requirement:* Exactly **0 log entries**.
     - Re-run the whole test suite (`ws_smoke_test.py` and `ws_audio_smoke_test.py -Audio`), as migrating to `gemini-3.8-live`, updated prompt rules ([PR #11](https://bitbucket.org/fm_ebiz/sell-n-tell/pull-requests/11)), and the intent classifier ([PR #18](https://bitbucket.org/fm_ebiz/sell-n-tell/pull-requests/18)) may result in updated audio synthesis, VAD pacing, and confirmation behavior.

### Discrepancy 2: Cloud Run Cold Start Latency
- **Observation:** Initial session minting (`POST /api/sessions`) experiences ~20–30s latency when the service has been idle.
- **Root Cause:** Cloud Run is configured with `min-instances = 0`, spinning down idle containers.
- **Remediation:** Configure `min-instances = 1` for staging/production to eliminate cold starts for active sales reps.

### Discrepancy 3: Corporate VPN Prerequisite (HTTP 502 Bad Gateway)
- **Observation:** Direct connections to the load balancer static IP without corporate network routing are dropped by Cloud Armor with HTTP 502.
- **Remediation:** Ensure active corporate VPN connection until the Cloudflare proxy DNS cutover is finalized.

### Discrepancy 4: Cloud Run Autoscaling maxScale=5 Violates Single-Instance In-Process State Assumptions
- **Observation:** Inspection of Cloud Run service metadata via `gcloud run services describe sellntell-dev` reveals:
  - `autoscaling.knative.dev/maxScale: "5"`
  - `autoscaling.knative.dev/minScale: "0"`
  - `containerConcurrency: 160`
  - `run.googleapis.com/sessionAffinity: "true"`
- **Root Cause & Architectural Risk:** As documented in `app/main.py:726-739`, the in-process session lock, note staging (`_STAGED_NOTES` in `app/voice_notes_agent/notes_workflow.py`), and `turn_guard` (`app/voice_notes_agent/turn_guard.py`) are strictly module-level Python in-memory structures that rely on a single-instance deployment (`--max-instances=1`). While Cloud Run enables session affinity (`run.googleapis.com/sessionAffinity: "true"`), session affinity does not provide absolute affinity guarantees during container autoscaling, instance restarts, or deployment rollouts. If a client turn or reconnection routes to a different container instance, the staged note state will not exist on that instance, leading to draft loss or commit failures.
- **Testing Limitation:** Smoke tests (`scripts/ws_smoke_test.py` and `scripts/ws_audio_smoke_test.py`) use standard `urllib` and `websockets` connections without capturing or sending HTTP session affinity cookies, meaning they cannot exercise session affinity or detect multi-instance state conflicts under load.
- **Remediation:** Configure `--max-instances=1` on the DEV Cloud Run service until in-process session staging state, concurrency locks, and turn guards are externalized to a shared distributed store (such as Google Cloud Memorystore for Redis with `SET NX` + TTL, or Firestore transactions).

---

## 6. Caveats & Limitations

1. **Browser WebSocket Header Limitation**:
   Testing with `Authorization: Bearer` headers validates Cloud Run and GLB connectivity for API clients and automated tests. However, standard browser `WebSocket` APIs cannot send custom HTTP headers during connection establishment. Testing via frontend web UI currently requires either:
   - Approval of the Cloud Run `allUsers` invoker exception (perimeter-protected by Cloud Armor at the GLB edge), or
   - A Cloudflare JWT auth proxy or short-lived query-parameter ticket mechanism.

2. **Timeout Alignment & Session Duration**:
   Inspection of `gcloud run services describe sellntell-dev` confirms that Cloud Run `timeoutSeconds` is configured to **600s**, matching the GCP External Global Load Balancer backend service timeout of **600s**. WebSocket sessions are therefore supported up to a 10-minute ceiling.

3. **In-Process Staging State and Distributed Scaling**:
   While conversation history is persisted in Google Cloud's managed Agent Engine (`VertexAiSessionService`), dictation note staging (`_STAGED_NOTES`), concurrency locks, and `turn_guard` remain in-process. See **Discrepancy 4** above for details on the horizontal scaling risks and the recommended roadmap to externalize state to Redis / Memorystore.

---

## 7. How to Reproduce

```powershell
# Navigate to repository root
cd <repo-root>

# Run End-to-End Live Audio Test (Streams 16kHz PCM WAV fixtures)
.\scripts\run_smoke_test.ps1 -Audio

# Run All Multi-Turn Business Logic Scenarios
.\scripts\run_smoke_test.ps1

# Run Specific Scenario with Strict Verification
.\scripts\run_smoke_test.ps1 -Scenario clean_save -Strict

# Test Local Dev Server (if running uvicorn locally)
.\scripts\run_smoke_test.ps1 -Local
```
