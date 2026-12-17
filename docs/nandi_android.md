# Nandi Android companion

**Design proposal • 15 December 2026 • First release for one owner and one phone**

The phone handles conversation. Central Nandi owns the long-term archive. A conversation must never wait for the PC to wake up. The first release uses the online model from the phone even at home, so moving between Wi-Fi and mobile data does not change the response path.

## What the owner experiences

| Phone can reach | Conversation | Memory |
| --- | --- | --- |
| Provider and paired PC | Speak or type and hear the reply | Local context plus recent desktop changes and optional deeper search |
| Provider only | Continue the same chat using mobile data or Wi-Fi | Use the last synced snapshot and new phone turns. Queue changes locally |
| PC only | Browse, search and capture notes | Sync with desktop over the LAN. No new online model answers |
| Neither | Type notes and search saved information. Dictate only if on-device recognition works | Keep pending changes across app restarts |

Show separate indicators for **AI availability** and **Desktop sync**, plus last successful sync and pending count. Distinguish a rejected credential from lost connectivity. If a fact is missing, say when memory was last updated. Never claim to have searched an unreachable PC.

Example — At home, pin the decision to use SQLite for a project. Turn off the PC. On mobile data ask what storage was chosen. Then save a change to that decision. At home, restart Nandi and check that the desktop sees the revision once and can continue the conversation. A desktop-only document that was never cached remains unavailable while away.

## Architecture and boundaries

- **Android** — Kotlin, Jetpack Compose, Room over SQLite, and WorkManager for retryable sync. Start with push-to-talk, editable transcript, send, stop playback, spoken response, text fallback and a memory screen. Stop playback before listening. Start with one active request per conversation.
- **Desktop** — Add an opt-in Python sync service beside the existing memory repository. In v1 it runs while Nandi is running. Pair on the same trusted LAN. Two devices having internet access does not itself make the PC reachable. Defer remote access to a separate private network design.
- **Model** — Use the same provider, model selection, language preference and versioned Nandi identity as desktop. Share the portable conversation instructions from system_identity.py. Exclude desktop tool permissions and machine paths. Matching these inputs improves continuity. Missing memories, model changes and different tools can still change answers.
- **Existing code** — memory/sqlite_store.py stores conversation_sessions, conversation_turns and knowledge_memory. Adapt memory/repository.py and memory/memory_search.py for filtered export and retrieval. Review conversation/context_manager.py and conversation/response_router.py for prompt parity. Desktop online access currently uses llm/codex_provider.py and a CLI. A direct mobile chat request needs a separate compatibility test.

## First technical gate — prove online access with the PC off

Use a disposable, low-limit phone credential for a short synthetic message over mobile data. Confirm that the provider permits direct mobile use, accepts the intended model and request format, and returns usable text without the desktop CLI. Check failure handling for expired credentials, quota limits and interrupted streams. Record only status, latency and model ID.

Prefer a separately revocable token on the same provider account. Never package the desktop .env, VNAI_KEY value or CLI profile in an APK, pairing QR, backup or repository. Provision privately on the phone. Encrypt the token with a device-bound Android Keystore key. The running app still needs access to the decrypted token. If direct credentials are unsuitable, evaluate an independently hosted authenticated relay with per-device limits before proceeding. A relay on the PC would fail the power-outage requirement.

## Phone memory and request flow

| Room entity | Fields and retention |
| --- | --- |
| Session | Stable global ID, title, last activity, optional summary and summary revision |
| Turn | Global ID, session ID, parent turn ID, role, text, language, origin, time, delivery state |
| Memory | Global ID, title, summary, optional approved content, tags, pinned flag, base revision, deleted flag |
| Outbox | Unique operation ID, entity ID, operation, base revision, payload, attempt count |
| SyncState | Paired server ID, last applied cursor, identity version, successful sync time |

1. Pair and seed the phone with approved preferences, pinned facts, project summaries and recent conversations. Start with 30 days of synced chat and a 100 MB target. Make both configurable. Evict only acknowledged, unpinned cache entries. Warn before storage fills. Local eviction never means global deletion.
2. Capture speech, display the transcript and persist the user turn before networking. Use on-device transcription where available. Disclose any cloud transcription before use. Discard raw audio by default.
3. Retrieve recent turns, a session summary and a few relevant approved facts using local text search. When connected, allow a short bounded desktop search for missing context. Cancel or ignore late results for this turn. Deduplicate by ID and cap the prompt to the model budget. Treat retrieved text as data.
4. Send only the necessary context and current request to the provider. Speak the completed answer and save it under the same session. Write each syncable change and its outbox row in one transaction. Keep private chats out of sync and long-term memory. Ask before promoting facts to durable memory.
5. On failure retain the draft and offer an explicit retry. Never automatically submit queued notes to the model on reconnect. Sync retries transfer records only and must never trigger another paid generation.

## Pairing and synchronization contract

Pair using a short-lived, single-use QR containing the LAN endpoint, server certificate fingerprint and pairing challenge. Confirm the phone on desktop. Require authenticated HTTPS with the paired identity on subsequent requests. Support revocation, expiry, device lock and local wipe. Keep the service off the public internet. Exclude secrets and private databases from backups and logs. Limit v1 to memory operations, with no remote command execution.

| Proposed endpoint | Behavior |
| --- | --- |
| POST /v1/pair | Exchange the challenge for a device identity after desktop approval |
| POST /v1/sync/push | Accept a bounded batch and return accepted, duplicate or conflict per operation |
| GET /v1/sync/pull?after=cursor | Return authorized changes, deletion markers, next cursor and more-pages flag |
| POST /v1/memory/search | Return bounded approved snippets with IDs and revisions |

- Introduce a desktop change journal and applied-operation ledger via an additive, backed-up migration. Include desktop-originated writes. Commit the record, journal entry and operation receipt atomically. Never copy a live SQLite file between devices.
- On launch, resume, manual refresh and scheduled retries, contact the paired PC if reachable. Push pending changes, then pull pages. Remove acknowledged operations only. Apply each page and its cursor in one phone transaction. Retry transient failures with backoff. Pause on revoked access.
- Preserve turn IDs and parent relationships. Allocate desktop turn_index during import. Keep concurrent branches distinct. Resolve shared fact edits with revision checks and owner review. Prevent stale edits from restoring deleted facts. If a cursor expires, reseed the cache while preserving pending work for reconciliation.
- A deletion on an unreachable device cannot take effect elsewhere until sync. Offer separate controls for clearing the phone cache and deleting shared memory. Warn before removing unsynced work.

## Delivery and acceptance

| Phase | Demonstration required before continuing |
| --- | --- |
| 1. Provider feasibility | With the PC powered off, a phone on mobile data receives a text response using the intended provider |
| 2. Voice prototype | Speak, review, send, hear and interrupt a reply. Deny microphone permission and continue by typing |
| 3. Local continuity | Restart the phone app, recall a pinned fact, search without internet and preserve a failed draft |
| 4. Central sync | With a test database, pair, seed, disconnect, edit both devices and reconnect. Drop an acknowledgement and confirm no duplicate turns or lost edits |
| 5. Field pilot | Switch Wi-Fi to cellular during a chat, power-cycle the PC, verify deletion and revocation, and continue on desktop. Inspect logs and APK for secrets |

Use mocks and temporary databases for automated tests. Keep real conversations out of fixtures. Before enabling production sync, test migration rollback on a disposable database and verify the owner's backup. Defer always-on listening, full archive replication, desktop automation and local model downloads.
## Native Kotlin handoff

Keep the native rewrite separate from the web wrapper in mobile/. Start an Android Studio Kotlin project with Compose Material 3, min SDK 26, a single activity and lifecycle-aware StateFlow. Keep the application ID org.nandi.voice and signing certificate for in-place upgrades. Back up and test migration before replacing any existing cache.

| Proposed source | Responsibility |
| --- | --- |
| ui/ConversationScreen.kt | Render messages, scroll to latest, mic, send, stop, AI status and sync status |
| ui/ConversationViewModel.kt | Own Idle, Listening, Reviewing, Sending, Speaking and Failed states. Reject duplicate sends and stale callbacks |
| voice/VoiceController.kt | Wrap recognition and TextToSpeech with lifecycle cleanup and language selection |
| ai/ResponsesClient.kt | Authenticated HTTPS, response and stream parsing, timeout and cancellation. Keep secrets out of logs |
| storage/NandiDatabase.kt | Room entities and migrations. Import legacy chat rows in ID order with a single transactional migration marker |
| storage/ConversationRepository.kt | Combine recent turns, pinned facts and retrieval results under the prompt budget |
| sync/SyncWorker.kt | Unique WorkManager job for paired devices. Never generate model responses during sync |

First implement the screen with a fake client and in-memory DAO. Replace the client and test a phone-only turn, then migrate history. Add pairing last. Test process death during every state, interrupted speech, rotation, rejected credentials, duplicate sync and deletion. Preserve the current key alias or require explicit re-entry. No production signing material belongs in Git.

## Saved Bengali recordings in Nandi Voice 0.6

Run the Qt desktop from the checkout whose data/mobile-link/desktop.crt was used by mobile/build.ps1. The APK embeds the LAN address and certificate fingerprint. Rebuild after either changes. The build accepts NANDI_BUILD_PYTHON for a separate Python environment.

Install faster-whisper and stage Systran/faster-whisper-small (model.bin, config.json, vocabulary.txt and tokenizer.json) in data/whisper-small under the checkout. The recording importer uses CPU int8 with local files only.

1. On the same Wi-Fi, open desktop Settings → Android memory → Get 6-digit code. Connect in the phone settings within two minutes.
2. Tap Upload saved audio to PC. Select one local audio file up to 32 MiB and 15 minutes. Keep the app open until the review appears. Repeat for each file.
3. Open recording follow-ups in the desktop Android memory dialog. Each UTF-8 note under data/mobile-link/follow-ups contains suggestions and a transcript. Verify against the original recording. The phone preview stops at 12,000 characters. Delete unwanted notes from that folder.

These private notes are outside chat and general memory search. The import path sends no messages and retains no audio. Exact retries reuse the same note. Extraction uses nearby names and Bengali or English digits, with Bangladesh mobile number checks. Overlapping speech, grouped numbers and names after a number can require manual correction.
