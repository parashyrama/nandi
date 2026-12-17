# Nandi master timeline and regression checklist

17 December 2026 • Canonical workspace D:\Nandi • main • a84d8ba85e3f15fb84b87722451411b1785ed13a plus uncommitted changes

**Use this desktop.** Start D:\Nandi\Start-Nandi-Recordings.bat for Qt with the local transcription libraries. The regular launcher remains unchanged. Use mobile\out\NandiVoice-0.6-main.apk. The unversioned APK examined was 0.5. The older 0.6 file without “main” points to another desktop identity. Preserve the phone app and its local history during upgrades.

**Current decision.** Keep the familiar desktop and phone workflows. Test the upgrade on a phone before depending on it. The same tests failed on both sides of the desktop merge. No one has established that every integration, visual layout or hardware path still works.

## Timeline and evidence

| When | What the evidence establishes |
|---|---|
| Before the Git record | Genie names in the compatibility package, documentation and settings reflect earlier development. No reliable first-release date. [Earlier handoff](HANDOFF.md) reports 480 unittest cases, mixed results and a later 58-test focused pass. Its missing-Git statement is historical. |
| 9 Oct 2026 | [Trading workspace notes](kuberas_lotus_trading.md) carry this update date and describe Qt alongside the existing backend and Tk. This dates the notes only. |
| 10 Dec | Local history starts with “Initialize Nandi desktop assistant”, followed by browser navigation and saved research links, then shared browser UI and research library. The initial import bundles existing features. It cannot date each one. |
| 11 Dec | a84d8ba improved browser research, sign-in and accessibility. Last shared committed revision observed. |
| 15 Dec | [Android design](nandi_android.md) discusses independent phone conversation and eventual synchronization. Local APK timestamps and embedded versions show 0.2–0.5. HTML IDs show copy/export arriving by 0.4 and named connection indicators by 0.5. Installed versions and release dates unknown. |
| 16 Dec | [Capability inspection](../NANDI_CURRENT_CAPABILITY_REPORT.md) describes persistent memory, bounded actions and two task systems. It identifies weak evidence of completion. Estimates and milestones there remain proposals. |
| 17 Dec | Compared actual working trees, reconciled recording import into main, rebuilt against its original desktop endpoint, ran regression checks and built a local dependency map. All changes remain local. No commit, push, paid action or customer communication. |

## What to protect on every release

Each row describes existing code or documented controls. The last column is an acceptance checklist, not a claim of live verification. Test names refer to tests/test_*.py. Use synthetic data and fake adapters. Treat a missing sibling project as a blocked integration.

| Workflow and source | Existing test evidence | Acceptance check still needed |
|---|---|---|
| Startup, password, environment, logs and identity in run_app.py, app.py, config.py, password.py, system_identity.py | run_app, password, nandi_workspace | Unlock, restart and reopen the same data root. Verify inherited settings, aliases and recovery with a disposable profile. |
| Qt window, compact circle, orb, drawers, activity, source badges, scrollbars, settings and legacy Tk panels in qt and gui | qt_interface, nandi_workspace, model_download_dialog | Check small screens, keyboard navigation, minimize/restore, online switch, replay, busy state, native dialogs and Tk separately. Prior handoff flagged the title switch. |
| Typed and spoken turns, language, context, special requests, routing, assistant identity and quality in conversation, services and text_quality.py | conversation_flow, routing, text_chat_service | Resume a session across restart and language changes, distinguish retrieved history from new input, surface provider failure. |
| Microphone stream, VAD, pre-roll, silence/retry, hands-free loop, push recording, dictation, debug capture, STT and TTS in audio, stt, tts, tools | audio_turn_detection, microphone_stream, microphone_test, live_conversation_service, manual_recording_service, dictation_service, stt, tts, voice_debug | Test actual headset, interruptions, stop/replay and Bengali speech. Verify local model availability before expecting offline speech. Live recognition can use network fallback. |
| SQLite sessions, turns, facts, event history, search, archive, prompt library, mailbox and queued tasks in memory and services | memory, search, prompt_library_service, mailbox, task_queue_service | Create, search, export where supported and restore fixtures. Inspect old archive settings, stale results and interrupted task effects. Recording notes are separate files. |
| Provider settings, credentials, local Ollama, cloud and Codex clients, model storage, setup and training utilities in providers, llm, local_models, setup_local_llm.py, ollama_train | provider_manager, local_provider, local_models, routing | Verify model availability, language, stop, timeout and explicit cost boundaries. Training scripts and cli/debug_cli.py need separate smoke checks. No downloaded model implies usable chat by itself. |
| Action selection, files, scripts, OpenClaw adapter, decisions, feedback and snapshots in actions and decision_review | routing, conversation_flow, bloodline provide partial adjacent coverage | Exercise denied paths, cancellation, feedback retention and read-only inspection. No live external adapter or general autonomous permission established. |
| Development project catalog, access, conversations, screen context, timeline, checkpoints, locks, queues, changes and self-validation in development and evolution | project_setup, development_*, codex_evolution, nandi_development_flow | Prove scope and consent, preserve unrelated edits, reject failing checks, reopen artifacts and resume without repeated side effects. A written test summary alone cannot establish success. |
| Browser, site login, research library and embedded browser controls in tor_browser and qt/qml/KamaSutraBrowser.qml | browser_workspace, tor_browser | Use a local fixture page to verify history, tabs, links, accessibility, saved research and sign-in isolation. No real accounts tested. |
| Integration registry and project connection state in integrations/registry.py and ProjectIntegrationsView.qml | integration_registry, project_setup | Distinguish development-only projects from runnable adapters. Verify disconnect, refresh and missing-project states. |
| Atlas business reports, relationships, person queues, editable drafts, marketing and collaborator attribution in integrations/atlas_market | atlas_business, atlas_market_integration, atlas_marketing, atlas_report_visual, follow_up_desk, partner_performance | Reconcile totals, preserve channel identity and review uncertain attribution. [Relationship desk](relationship_intelligence.md) and [collaborators](collaborator_performance.md) need sibling data fixtures. |
| Ad activity, suggestions, reporting, campaign controls, WhatsApp enquiries and alerts | ad_activity, ad_report_view, ads_reporting, campaign_control, lead_alerts | Keep report refresh read-only. Check deduplication, backlog silence and review acknowledgement. [Campaign actions](campaign_control.md) require separate paid-action review. [WhatsApp leads](whatsapp_leads.md) do not prove conversion. |
| Community AI, Facebook inbox, history refresh, customer journey, stage, options, approval and worker in integrations/community_ai | community_ai_integration, facebook_* | Verify full and compact entry, preview, manual edits, exact approval/rejection, fresh history and no unintended send. Current UI failures remain open. |
| Kuberas Lotus launcher, ownership, accounts, settings, database, decision monitor, history, runtime and log windows in integrations/kuberas_lotus and Trading*.qml | No dedicated trading test file observed | Use a disconnected test backend. Opening either shortcut must leave trading stopped. Check controls and ownership without transactions. |
| Memory backups, restore staging and Git recovery in services/backup_service.py and development/git_backup*.py | backup_service, git_backup | Test cold restore and code rollback separately. Check encrypted storage and coverage of pairing files, notes, Android assets and ignored dependencies. [Nightly backup](memory_backups.md) requires an awake unlocked app. Verify destination and last success after outages. |
| Phone UI and paired desktop in mobile, memory/mobile_link.py and recordings.py | mobile/test.cjs, mobile_link, recordings | Follow the upgrade matrix below. No phone, physical microphone, live provider, remote account or trading session was exercised. |

## Regression evidence and unresolved failures

The actual 0.5 checkout and 0.6 candidate shared HEAD. Comparing Git-listed tracked and nonignored untracked contents after newline normalization found 291 baseline files, 293 candidate files, no removals, ten differences and two new Python files. Existing local app, bridge, window, circle and local-model test edits were identical and preserved. Rechecked baseline hashes before writing. Copied nine changed files, omitted redundant ignore rules because data/ is already ignored and added memory/recordings.py and tests/test_recordings.py. Original affected sources are under ignored data/dev-tools/pre06. The launcher, map tool and report are additional local work.

| Run | Discovered/run | Failures | Errors | Skips |
|---|---:|---:|---:|---:|
| Earlier worktree unittest run | 518 | 4 | 28 | 5 |
| Canonical before merge | 515 | 4 | 29 | 4 |
| Canonical after merge | 519 | 4 | 29 | 4 |

Canonical comparisons used the same interpreter and data/dev-tools/check.py, temporary data setting and Python socket guards. The sets of failing names and recorded exception classes in baseline.txt and merged.txt match exactly. Four additional recording tests passed. The separate focused run passed five tests including authenticated HTTPS. Both Node suites passed. Two earlier disposable offscreen comparisons crashed with Windows 0xC0000005 and yielded no usable totals. Discovery omits pytest-only functions. Different layouts and fixture settings prevent direct numerical comparison with the earlier worktree.

- 21 Git backup, two evolution and two workspace errors occurred alongside Git reporting a missing GIT_CONFIG_VALUE_0. Two assertions about Git preparation also failed. Reproduce under a clean disposable Git environment before attributing all 27 to one cause. A controlled retry was blocked by automatic review quota.
- Two integration fixtures index parents[3] under a shallower canonical path and raise IndexError for Community AI and AtlasCRM. Prompt-library import fails with the standalone voice_memory_app dependency absent. No substitute data was created.
- Facebook inbox navigation fails an assertion and preview routing raises KeyError. Verify the compact toolbar, drawer, preview and decision flow. The archive test supplies legacy VOICE_MEMORY_APP_DATA_DIR while app.py reads NANDI-prefixed settings. A Qt test also logged a missing answer_text on a mock event. Investigate all before release.
- The prior 518-run log was truncated. Exact parity with that run cannot be reconstructed. Matching canonical failure sets show no additional detected failures under this harness. They leave UI, deployment and device risks open.

## Android upgrade and recording review

All five archived builds 0.2–0.6 verify v2/v3 with the same debug signer. Both 0.5 and 0.6 use org.nandi.voice, minimum API 26, target 35, INTERNET only. Version code rises from 5 to 6. The main rebuild has the same signed manifest content as the other 0.6 after APK extraction, the exact canonical HTML and the same embedded endpoint as 0.5. Debug signing is suitable only for this private test. These checks do not prove installation.

| Artifact in mobile/out | SHA-256 |
|---|---|
| NandiVoice-0.5.apk | ED5B19CDD98E7B60EDDF6EED8DF923F997DD1E36B529AEA1310E27B80EC635E2 |
| NandiVoice-0.6.apk (other endpoint) | 95F4E9E72009F2674A3442FBA5F90A8BB14DA03801DB3BE7090BD9349A259F40 |
| NandiVoice-0.6-main.apk (use this) | A5F205007975F2316707E2228EAD61B38425A41C109B09AB17B26AD7D007012C |

- [ ] Back up chat using TXT export and protect the file. Do an in-place upgrade. Avoid uninstalling or clearing data. Check voice.db, visible history and copy/export beyond 100 messages, key access, removal, clear, restart and pairing. Existing alias and preference names remain. No new persistence for speech settings was found. Same-code 0.6 replacement may need a higher future build number.
- [ ] Verify settings, four language choices, spoken replies, auto-send and manual edit, microphone, stop, keyboard, streaming responses, timeout, rejected key and provider outage. Check font scaling, landscape and keyboard overlap. All 33 previous HTML IDs remain. Three new IDs cover upload and review.
- [ ] Check phone/PC names, status, timeout, reconnect, PC search, save and recall. An old encrypted pairing can survive upgrade. If linked to the other desktop, disconnect and pair again in Settings → Android memory → Get 6-digit code on the canonical PC. Enter once within two minutes. Verify revocation. Changed LAN address or certificate may require rebuilding. No remote access assumed.
- [ ] Select each local recording separately via Upload saved audio to PC. Keep Nandi open. Limits are 32 MiB and 15 minutes. Review under Android memory → Open recording follow-ups. The CPU Whisper small model uses Bengali and local files. One synthetic English WAV produced the intended 11 digits. Bengali text fixtures passed. Native Bengali recordings, accents, grouped digits, multiple speakers, partial names and real device formats need manual checking.
- [ ] Test cancel, oversized, corrupt, silent, duplicate, concurrent, revoked, suspended, interrupted and low-memory cases. Raw audio is buffered in memory. Processing holds a request open, has no durable queue and may outlive disconnect. Check old review text after unlink. Verify that reuse by audio hash returns the existing note. The preview truncates at 12,000 characters. Protect plaintext notes and backup copies.
- [ ] Confirm the dedicated route never puts recordings or notes in online chat. Ordinary phone chat can send recent turns and retrieved desktop excerpts to the configured provider. Android live speech may use network recognition. Do not paste private transcripts into chat. A review file is not a saved address-book entry, CRM update, reminder or sent message.

## Continuity and plans without dates

**Now.** With the PC awake and reachable, use local recording review without chat credits. Verify each name and digit by replaying the source before deciding how to contact anyone. During a power cut keep originals on the phone. Phone online chat still depends on network, provider access and credits. Local history can be viewed. There is no proven automatic upload queue or offline phone model. With the PC running, local desktop answers depend on installed models. Confirm availability and avoid accidental paid fallback.

**Next priorities proposed.** Fix the open regression fixtures and UI paths. Prove restore, safe upgrades and offline behavior. Add editable review and explicit confirmation before contact storage, opt-in retry with duplicate protection and clear local/online/cost indicators. Keep original workflows reachable. Require independent checks and durable evidence for bounded development tasks, with a stop budget and recovery after interruption.

**Longer-term discussion.** A Poe-like single assistant could coordinate marketing/content, business/support and engineering specialists with explicit model choice and spending limits. Evaluate local-first routing, skills and graph-assisted impact review. Native Android, background sync, deep recall, specialist delegation and unattended development remain proposals. No delivery dates or autonomous business permissions were established.

See [local tooling and branch workflow](NANDI_DEVELOPMENT_WORKFLOW.md) for the map, verified experiments and release procedure.


## 2026-12-17 · Nandi Voice 0.8 and the desktop recording inbox

The main desktop window now offers Phone & recordings. Backup and restore remain in Settings. Version 0.8 uses the authenticated recording inbox. Version 0.7 and earlier recording clients still use the synchronous route. Update both sides before relying on background processing.

The phone may close after Saved on PC. Local audio persists under data/mobile-link/recordings as .audio files keyed by content. The desktop processes one at a time, resumes queued work on startup and offers Retry for failures. Follow-up text remains in data/mobile-link/follow-ups. Treat both directories as private. Removing a transcript alone while retaining audio can regenerate the transcript at startup. To remove a recording, close Nandi and remove its matching local audio, error marker if present, and transcript.

Graphify refreshed 216 source files on main. The map covers the Python and Java changes. QML and embedded browser behavior were checked separately. Ponytail review reused paired HTTPS, the status strip, and the existing transcription pipeline. Seven focused Python tests passed, mobile script checks passed, both QML files compiled and the APK signer matches 0.7. Physical phone transfer, device layout and transcription quality on actual recordings still require validation.

## 17 December 2026 · Development context

Automatic local Graphify lookup added to Nandi development prompts. See [workflow and scope](NANDI_DEVELOPMENT_WORKFLOW.md#automatic-graphify-lookup--17-december-2026). The refreshed map covers 218 files. A live recording-inbox lookup returned related paths. All 42 focused tests passed with malformed inherited Git settings isolated for that run. No live Codex edit was issued.

## December 17, 2026 · SQLite conversation recall

[Conversation memory and voice examples](conversation_memory.md) describes the local full-text index, dated and project-scoped history search, and running user excerpts for long sessions. Existing messages are indexed at desktop startup. Forty-two focused tests passed using isolated data. No vector service was added.

### Recording progress
The desktop recording list now shows model loading, speech detection and the last decoded segment position relative to the audio duration. This measures audio processed, not remaining wall-clock time. Silence and model loading can pause updates. The original recording remains separate from the finished text. Eight focused recording and pairing tests passed.

### Desktop Retry and local Bengali transcription

The new recording worker runs separately from Qt. On this PC the private project folder under D:\Nandi\data\Transcription holds the offline runtime, a second copy of each processed recording, 30-second text checkpoints and completed transcripts. These persist after a note is published. To remove a recording completely, also remove its corresponding cached audio, transcript, checkpoint directory and any manual exports while Nandi is closed. The desktop note is still under data/mobile-link/follow-ups. Retry can reuse a completed transcript or resume saved sections. A failed worker does not automatically start another run.

The local Bengali backend uses sherpa-onnx 2.0.4 and [Bangla Zipformer INT8](https://huggingface.co/SayedShaun/bangla-zipformer-onnx/tree/d3698b7410692c27d99592235fca2bfa824d0940) by SayedShaun, CC BY-SA 4.0. This runtime is installed on this machine only. Other installations fall back to their existing Whisper model. Confirm contact details against the recording. Word boundaries at chunk transitions can be inaccurate.

The USB system volume containing the project repeatedly disconnected. Isolation preserves completed sections but cannot prevent a desktop crash when its source, libraries or database disappear. Check the USB connection before further use. Twenty-nine focused tests passed, plus a real cached Retry in an isolated inbox and a silent sample through the subprocess.

### Desktop contact review

Choose Communication → Review cards from the main window. Each draft links to one 30-second recording section and shows the following section for context. Moving the source arrows changes the attached start section. Review the name, phone and area independently. Changes to those fields clear their confirmations. Save and next advances through the current filter. Switching people or closing saves edits. Use Undo edits first to discard them. Archive possible duplicates after checking them. Follow up filters unfinished outreach and never sends a message.

The initial drafts were prepared for the first recording only. Add person creates another draft. The private local file is D:\Nandi\data\Contacts\contacts.json and contains the source transcript as well as corrections. It is separate from SQLite and can be included in data-folder backups. No contact data is inserted into the Improve this view draft. That action opens Nandi Development and leaves the request for manual review and submission. Local hints flag missing fields and matching names or numbers. Grouping uses manually supplied introducers and areas, with no device tracking or geocoding.

## Contact lookup and offline area map

Launch Start-Nandi-Contacts.bat and unlock normally, or use the Communication toolbar icon. The desktop voice and text orchestrator reads the same saved contact file as the GUI before ordinary memory search or model routing. Recognized local questions do not need Codex, an internet search, or a model API. The normal conversation history still records the exchange. Save edits before asking. Only manual area and availability information is available. There is no live person tracking.

Examples include “How many contacts did the introducer introduce?”, “Show contacts in Uzirpur on the map”, “What are we doing?” with a contact selected, and “Who needs follow-up?” with Contacts in the question. Some common spoken aliases are recognized. The specific confusion between contract and contact is handled when a source or GUI clue is present. Legal questions still use the general route. Unknown names or spellings can require manual search.

Drag to pan and scroll to zoom. Clusters expand on click. Pick an area in the sidebar for its people, select a person, and enter Work or role and Reported availability. Include the date you checked. Save and verify details independently. A request to call opens the contact for review. Open dialer requires verified name and phone, explicit confirmation and an installed Windows phone app. No direct automated calls.

The offline map uses simplified Bangladesh ADM2 district polygons and approximate centers derived from ADM2 and ADM3 geometry. Source: Bangladesh Bureau of Statistics (BBS), OCHA ROAP, via [geoBoundaries gbOpen Bangladesh](https://www.geoboundaries.org/api/current/gbOpen/BGD/ADM2/) and [ADM3](https://www.geoboundaries.org/api/current/gbOpen/BGD/ADM3/), snapshot 1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc, [CC BY 3.0 IGO](https://creativecommons.org/licenses/by/3.0/igo/). Place names are matched locally using normalized names and Bengali aliases. Unmatched areas remain listed. No private data is sent to a map provider.

### Regional context for the contact map

Bangladesh remains the default view with district outlines and area pins. Region fits India, Nepal, Bhutan, Myanmar and Bangladesh together. Scroll to zoom around the pointer and drag to pan. Bangladesh resets the view. Neighbors are grayscale geographic context only. Automatic area matching still covers Bangladesh. No contact details leave the PC for mapping.

The offline qt/region.json contains rounded exterior rings and label centers from Natural Earth 1:50m Admin 0 Countries, v5.1.2 (public domain), https://github.com/nvkelso/natural-earth-vector/blob/v5.1.2/geojson/ne_50m_admin_0_countries.geojson. These generalized outlines are for orientation.
