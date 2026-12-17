# NANDI — Current capability report

**16 December 2026 | Inspected working tree at D:/Nandi | Git HEAD a84d8ba**

## Finding

Nandi can already carry out bounded work. The desktop can retrieve prior experience, answer by voice, dispatch actions, run approved development tasks through Codex, and validate some changes to its own source. The phone is an independent online chat client with authenticated access to selected desktop memory operations.

**The largest gap is how Nandi decides that an objective has been met.** A queued assistant task can finish when it receives an answer. A development task can be marked complete based partly on a nonempty Tests section in generated prose. A separate code path really does run tests for Nandi itself. These different definitions of success prevent dependable unattended work across projects.

The smallest useful next milestone is one approved objective carried from request to independently checked result, with a record that a later session can retrieve. Reuse the two existing queues and the memory repository. Start with one reversible, local class of work.

## Evidence and limits

- Git reported the root and revision above. This report describes the files on disk, including changes beyond HEAD. At inspection start Git listed modified desktop wiring, QML, ignore rules and local-model tests. The mobile directory, mobile memory service, status component, Android design document and mobile-link tests were untracked. A checkout of the named commit alone cannot reproduce this snapshot.
- I read the launchers, routing and service implementations, development engines, persistence and backup code, Android Java and web client, QML and representative tests. I checked code paths with targeted source reads. I did not audit every line or every integration.
- A read-only Python AST pass parsed **210 Python files with zero syntax errors**. Scope was root Python files and Python files under non-hidden top-level directories except data and mobile. The 60 top-level tests/test_*.py modules contained **528 functions or methods named test_***. This counts definitions, not collected tests, passes or coverage. Java, QML and JavaScript were outside this parse.
- **Every section below is verified by source inspection only. Runtime behavior is unverified in this inspection.** I did not start Nandi, import the application, run tests, open user databases, read credential values, invoke a model, contact a device, install dependencies, or run development or backup jobs. The user's earlier successful phone conversation and pairing are historical reports. They do not establish the current build or connection state.
- Starting the desktop is consequential. After unlock, app.py can apply pending restores, configure workspace records, recover tasks and start scheduled services. The only authorized write was this report. Missing means no implementation found in the inspected paths. It does not rule out external tooling or another branch.

## 1. Architecture

**Built.** run_app.bat selects an interpreter. run_app.py loads local environment settings and enters the compatibility package genie_assistant. app.py main constructs the SQLite repository, memory and search services, model providers, action router, development engines, turn orchestrator, microphone, speaker and workers. The same service instances are passed into the UI. Qt is the default, with an alternate Tk branch. qt/window.py run_qt_app loads Main.qml and Circle.qml with a shared GenieBridge and mobileLink. CompanionWindows starts in circle mode.

**Partial.** Most communication is in-process Python calls, worker callbacks and Qt signals. Codex runs as a subprocess, Ollama and remote providers use separate endpoints, and mobile memory has a dedicated HTTPS listener. The mobile listener is constructed in the Qt branch. Equivalent Tk support was not found.

**Missing or limited.** There is no single durable objective spanning these boundaries. Desktop startup owns the lifetime of several services. No independent always-on central service was found. Platform-specific launchers, drive defaults and project paths constrain portability.

## 2. Voice and conversational continuity

**Built.** services/conversation_service.py LiveConversationService.start_conversation and _run_loop maintain a session across successive turns. audio/microphone_stream.py supplies audio. audio/turn_detector.py TurnDetector uses pre-roll, minimum speech, silence and duration limits and can reopen a silent input. stt/speech_to_text.py build_default_speech_to_text_provider selects available faster-whisper, Whisper or Google fallback paths. Retry prompts handle unclear speech. Recognized text reaches TurnOrchestrator.process_user_turn. tts/provider.py supplies pyttsx3 or an unavailable provider. Manual recording and dictation have separate services.

**Partial.** _speak_and_resume stops capture, clears buffered input, speaks and restarts capture. This supports repeated hands-free turns after starting desktop listening. It limits interruption during playback. conversation/context_manager.py build uses the last 16 session turns and up to five memory hits. For an empty session it looks through up to eight recent sessions, excludes development and queue sessions, and includes up to eight prior user statements.

**Missing or limited.** No full-duplex desktop conversation or automatic mobile re-listening loop was found. Android uses a recognition activity and Android TTS. The phone's speech service and desktop Google fallback can require network access independently of model selection. Actual microphone quality, latency, language support and uninterrupted long-session behavior remain unverified.

## 3. Memory and long-term recall

**Built.** memory/sqlite_store.py SQLiteAssistantStore._bootstrap enables WAL and creates conversation_sessions, conversation_turns, knowledge_memory, response_events, tool_events and assistant_tasks. services/memory_service.py mediates writes. conversation/orchestrator.py records both sides of a turn, response metadata and available tool events. _personal_fact_to_remember handles explicit English remember requests, capped at 500 characters. _should_promote_to_knowledge_memory can also save qualifying answers above its confidence threshold, with exclusions for several sources.

**Retrieval.** memory/memory_search.py MemorySearchEngine.search ranks saved knowledge, eligible turns and an optional voice archive. search_turns and search_knowledge_memory use lexical SQLite LIKE matching. The orchestrator requests six hits. Broad personal recall has a separate path. conversation/response_router.py _answerable_memory_hits excludes personal and conversation domains from direct memory answers. These can still contribute context. Other qualifying knowledge may answer without an inference call.

**Partial or missing.** Persistence is broader than prompt context. Rephrasing, stale material and similarly named people can affect recall. Generated answers can return as future evidence. No general conflict resolver, verified-outcome requirement, or semantic index was found in this path. Multiple writes occur across a turn, so a partial turn is possible. Actual stored facts, archive availability, retrieval accuracy and consistency after interruption are unverified.

## 4. Development infrastructure

**Built.** development/coordinator.py DevelopmentCoordinator.handle classifies development requests and routes status, history, next-step, inspection and change work. development/workspace.py configure_workspace restricts registration to the application and the configured KamaSutra partner. It unregisters other project paths and can pause their tasks. app.py supplies a fixed partner path. Conversation history, task requests and screen-related requests have dedicated routes.

llm/codex_provider.py run_codex locates the CLI, builds an environment, supplies the working directory and prompt, collects a final message and supports JSON events, timeout and cancellation. llm/codex_events.py public_codex_event normalizes activity and reported usage. The coordinator forwards activity to the desktop. actions/local_script_action.py LocalScriptAction.execute is a separate subprocess path for recognized script requests. It checks file type and handles selected exclusions. Its path resolver accepts absolute paths. The selected development workspace is not a universal boundary for all actions.

**Important access finding.** Ordinary Codex calls request read-only access. Development or project-access calls can request danger-full-access with CLI approval policy never. development/access.py full_access_enabled defaults to true when the setting is missing or unreadable. DevelopmentCoordinator._inspect passes project_access=True. A request described as inspection can therefore receive write-capable execution. Actual saved access settings and effective host permissions were not checked. This inspection did not use Nandi's CLI runner.

**Partial.** evolution/engine.py EvolutionEngine._run_locked checkpoints eligible source, invokes Codex, compares changes, checks Git differences, runs unittest discovery and an import smoke check, then reports whether restart is required. development/project_change.py ProjectChangeEngine._run_locked also checkpoints and compares hashes and Git state. It asks Codex to run relevant tests but explicitly reports that independent project tests are unconfigured. Cancellation or failure can leave working-tree changes.

**Missing.** No general mechanism was found that detects an unavailable capability, builds it in isolation, independently verifies it, registers it and retries the original objective. No universal automatic source rollback or deployment gate was found.

## 5. Internal connections

| Entry point | Actual path | Boundary |
| --- | --- | --- |
| Desktop speech or text | LiveConversationService or TextChatService.send_message → TurnOrchestrator.process_user_turn → memory search and context → special route or ResponseRouter.route → persistence and UI | Shared turn handling, with mode-dependent branches |
| Ordinary online chat | Sufficient eligible memory, selected provider or configured fallback chain, then possible ActionRouter.run | A usable model answer can precede an action. A reply alone does not establish execution |
| Development | Project/session metadata and task or screen handling → coordinator → inspection, evolution or project change → events and session result | Explicit evolution requests also have a route from ordinary online conversation |
| Decision review | app.py ReviewService → qt/bridge.py TradingBridge → decision_review/service.py submit and _run | Specialized review work. No universal evaluator for each assistant action was found |
| Android chat | mobile/assets/index.html sendMessage → optional desktop search → direct provider request through mobile/Main.java → phone history and voice | Mobile prompts bypass desktop TurnOrchestrator and the development queue |

**Partial or missing.** Mailbox and business handlers, provider routing, tools and development can cooperate through the orchestrator, but each has its own outcome format. actions/action_router.py selects the first supporting action. The inspected router does not generally decompose a request into a sequence of tools and check the objective after each effect.

## 6. Autonomy already present

**Built.** services/task_queue_service.py start requeues interrupted running work. _run_loop claims queued tasks. _process_task sends instructions through the text service, maintains a heartbeat, stores turn references and marks completion or records exceptions. Saved tasks have separate run controls. This is automatic processing of queued instructions.

Development has a different lifecycle. development/tasks.py DevelopmentTasks.list ranks tasks, checks approval, dependencies, archive state and estimated token fit. qt/bridge.py _run_next_development_task is called by timers and completion events. It waits for conflicting activity to clear and can run eligible work without another click. runDevelopmentTask builds a prompt including previous session information. Startup pauses interrupted development tasks for explicit review. Memory backups and authorized Git backups have scheduled paths.

**Partial.** Assistant queue completion records the returned answer. It does not verify the requested real-world result. In the Qt development completion path, auto_verify=True flows to DevelopmentTasks.finish. With a successful change, a nonempty Tests field and no reported blocker, the task can become complete. The field is parsed as text. A statement such as “not run” is nonempty. This is a code-level risk, not an observed incident.

**Missing.** No general unattended cycle of objective decomposition, permission-aware capability selection, bounded repair, independent acceptance and validated experience capture was found. Existing approval and interruption boundaries remain useful.

## 7. Desktop and Android connectivity

**Built.** mobile/AndroidManifest.xml and mobile/Main.java implement a WebView app with a Java bridge, Android recognition and speech, SQLite history, clipboard and text export. mobile/assets/index.html is the shared chat interface. Android loads the latest 100 messages for display and reads all retained rows for export. sendMessage supplies up to 13 messages including the current request. The provider call goes directly to the configured Vibi Responses endpoint with a phone credential protected using Android Keystore. Browser-only behavior differs from the APK.

memory/mobile_link.py MobileLink and MemoryHandler implement HTTPS on a selected private IPv4 address, port 18462. new_pin and exchange provide a six-digit code, 120-second lifetime, five attempts and single successful use. A new pairing replaces the one active token. The client verifies the desktop certificate fingerprint. Authenticated operations are ping, search and explicit save. Search returns up to four excerpts of 650 characters each. Saving uses a content-derived identifier. The phone can send retrieved excerpts to its online provider.

**Presence.** Main.java reports device name and activity, with a five-second heartbeat while foregrounded or active. MobileLink.presence expires after 16 seconds. qt/qml/MobileStatus.qml appears in Main.qml and Circle.qml. Presence proves recent authenticated contact. It does not prove an individual memory matched or was saved.

**Partial or missing.** The app can continue online chat when the desktop is unavailable. The phone keeps its own history. There is no automatic two-way transcript replication, durable offline save queue, deletion reconciliation or remote desktop task endpoint in this protocol. mobile/build.ps1 embeds the current LAN address and public certificate fingerprint and uses debug signing. Address or certificate changes can require a rebuild. Physical pairing, current firewall reachability, phone identity, installed version and live synchronization remain unverified.

## 8. Providers, token use and hardware

**Built.** providers/manager.py ProviderManager supports profiles, selection and connection checks. providers/clients.py implements HTTP adapters and can capture returned usage. app.py wires the router parameter named local_provider to Codex CLI, fallback_provider to Ollama, and cloud_provider to the cloud adapter. The local-mode branch separately requests the selected local model from local_models/manager.py. Development is exempt from the ordinary local-only branch. An active selected provider can return an unavailable response without cascading through every alternative.

**Partial.** Codex events can report input and output counts. Development scheduling compares estimated and available tokens, with zero treated as unknown or unrestricted. No shared hard cost ceiling, unified usage ledger or phone-to-desktop billing reconciliation was found. Context caps limit message counts, not exact cost. No live token usage or prices were measured.

**Requirements.** Local inference requires Ollama and installed model weights. local_models/ollama.py probes NVIDIA tooling and includes CPU AVX2 fallback paths. local_models/storage.py uses 8 GiB model and 2 GiB installer free-space checks, with a drive-specific default. These are disk checks, not RAM or VRAM requirements. Local transcription has separate Whisper dependencies. Online chat needs working provider access. Desktop development also needs Git and Codex CLI. Actual installed models, sustainable model size, GPU support, RAM headroom and throughput are unverified.

## 9. Reliability and recovery

| Mechanism | Present | Remaining limitation |
| --- | --- | --- |
| Tests | tests/test_conversation_flow.py, test_live_conversation_service.py, test_memory.py, test_routing.py, test_codex_evolution.py, test_development_tasks.py, test_task_queue_service.py, test_backup_service.py and test_mobile_link.py, plus mobile/test.cjs | Syntax and test inventory checked only. The Python self-validation command does not run the Node tests, build an APK or prove hardware behavior |
| Failure handling | Transcription retries, provider timeouts, CLI error classification and cancellation, worker heartbeats and persisted task states | Requeuing an interrupted operation can repeat an effect if execution succeeded before completion was recorded |
| Memory recovery | services/backup_service.py backup uses SQLite snapshots, quick_check and staged ZIP output. queue_restore and apply_pending_restore validate and stage data, back up prior state and restore files at startup | A data restore differs from code rollback. No single atomic transaction across all files was found. Broad data selection can include mobile pairing material. Backup availability, confidentiality and restore success were not tested |
| Code recovery | development/repository_lock.py, source ZIPs, Git state comparisons and development/git_backup.py authorize, sync and recover. Authorized sync verifies remote state | Failure reports can point to checkpoints while leaving edits in place. eligible_source uses a suffix list that excludes XML, PNG and CJS. Android manifest, icon and JavaScript test coverage in these filtered snapshots is incomplete |

## Smallest practical improvements

**Scope assumption.** One experienced developer, one desktop and one Android test phone, one owner, one approved local repository, existing model access, runnable build tools and a disposable test workspace. Hours are engineering estimates, not measured runtimes. Testing includes negative cases and regression checks. Excludes model training, public network hosting, app-store release and unrestricted autonomy.

| Priority and existing component | Smallest useful change and acceptance evidence | Development hours | Testing hours |
| --- | --- | ---: | ---: |
| 1. Codex runner and script actions | Force inspection into read-only mode, default to restricted access and check approved roots before execution. Deny changes during an inspection test | 4–7 | 3–5 |
| 2. DevelopmentTasks.finish and both queues | Record objective, acceptance checks, command exit codes and artifact references. Keep prose-only results under review. Prove that skipped and failing tests cannot complete a task | 7–11 | 5–8 |
| 3. TurnOrchestrator and ActionRouter | Describe existing capabilities and map a bounded objective to approved steps. Persist a run ID, limits and stop reasons. Verify resume without repeating a completed effect | 8–14 | 5–9 |
| 4. EvolutionEngine and ProjectChangeEngine | Stage one missing local capability in an isolated workspace. Run project-specific checks, allow one repair attempt, promote only a verified change and retry the original request. Preserve unrelated edits on failure | 14–23 | 9–15 |
| 5. Memory repository and search | Save verified result, source revision, evidence and applicability as a linked experience. Retrieve it on a similar request and ignore stale or failed outcomes | 4–7 | 3–5 |
| **Core desktop milestone** | **One bounded end-to-end objective** | **37–62** | **25–42** |
| Optional phone entry point | Add explicit submission, task status and idempotent offline delivery using the paired connection. Test reconnect, duplicate delivery and revocation | 8–14 | 6–10 |

**Estimated total** is **62–104 hours** for the desktop milestone or **76–128 hours** including mobile task submission. These estimates cover a constrained prototype. General-purpose autonomous operation across arbitrary software and external services remains unverified and cannot be priced defensibly from this inspection alone.

**Suggested acceptance example.** In a disposable project, request a report in a format the assistant lacks. It should identify the missing exporter, obtain the required change authorization, implement it in isolation, run an independent fixture check, produce and reopen the requested report, then retain the verified recipe. A deliberately failing fixture must leave the original workspace intact and the task incomplete. This is a recommendation. No such run was performed.
