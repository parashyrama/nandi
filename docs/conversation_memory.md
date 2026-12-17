# Conversation memory and recall

Restart desktop Nandi to load the update. At the first start, SQLite indexes stored conversation turns. This can take longer than a normal startup and uses extra disk space. The index and summaries are inside the existing local database. No new model, account or vector service is required.

## Try by voice or text in ordinary chat

- Search my chats about phone uploads.
- What did we decide yesterday about uploads?
- Search chats today in project Nandi about recordings.
- Search history 2026-12-16 about pairing.
- গতকাল রেকর্ডিং নিয়ে কী বলেছিলাম?

These searches return up to three dated excerpts with the speaker, using local time. Use a project ID or a name recorded in session metadata. Project Nandi also matches the internal Genie ID. Quote names with spaces. A project filter excludes untagged chats. The explicit history command looks in the main conversation database. The separate voice archive and personal knowledge remain part of general memory retrieval.

## Longer conversations

The normal conversation context keeps the newest 16 messages. For older turns in the same session, Nandi stores a compact selection of user excerpts for goals, decisions, corrections, next steps and context. Each excerpt has a turn number. The selection uses English and Bengali phrases and can miss implicit decisions. It does not infer that a request has been completed. Later corrections take precedence. The Development workspace has separate project context.

Search uses SQLite FTS5 and a substring fallback. Results are lexical and can miss paraphrases. Direct history replies use local search. Ordinary model replies may include excerpts in the context passed to the selected provider, so choose a local provider for private discussions. Treat backups as private.

## Verification

Run the recall, memory, conversation flow, routing and live conversation service tests with unittest. Fixtures use temporary databases. The migration test covers older messages, edits and deletions. No real microphone or private conversation data is required.

## Where Nandi saves memory

The default data folder is D:\Nandi\data for the saved checkout. NANDI_ASSISTANT_DATA_DIR overrides that root for the main database, contact book, recording inbox and transcription cache. Choose the folder before starting Nandi. Switching roots does not move existing files. Keep all of these private.

| What | Location and behavior |
|---|---|
| Sessions and turns | data\genie_assistant.db, SQLite tables conversation_sessions and conversation_turns. The most recent 16 messages are context, not a retention limit. |
| Summaries and search | conversation_summaries stores selected older excerpts. turn_search is the FTS5 index in the same file when supported. Substring search is the fallback. |
| Saved facts and work history | knowledge_memory, response_events, tool_events and assistant_tasks in that database. Development uses development_tasks and development_task_sessions in the same file. |
| Separate voice archive | First NANDI_VOICE_MEMORY_DB_PATH, then NANDI_VOICE_MEMORY_APP_DATA_DIR\voice_memory.db, then voice_memory_app\data\voice_memory.db in the project if present. Otherwise an existing project data\voice_memory_archive.db is used. An absent archive is optional. This lookup is independent of the main data override. |
| Contact cards and source sections | data\Contacts\contacts.json contains draft fields, confirmations, notes and source text. Unsaved fields are not available to chat. |
| Phone audio and review notes | data\mobile-link\recordings\<key>.audio, with .error markers for interrupted or failed imports. Published notes are data\mobile-link\follow-ups\follow-up-<key>.txt. Inbox counts describe jobs, not the number of people. |
| Worker files and manual exports | data\Transcription contains a second working .audio, .transcript, numbered text checkpoints under .bangla or .whisper and migrated .segments and exports. The worker prefers zip-bn plus speech-lib, with audio-runtime and whisper-small for the fallback. A second fallback model location is project data\whisper-small. Original files on the phone are separate. |
| Source map | data\dev-tools\nandi-graph.json and revision.json under the project, independent of the app data override. This is a developer dependency map and Git state, not personal memory or a transcript index. |

The one-time migration copied Contacts and Transcription from the Windows local Nandi folder. Originals remain as safety copies. The newer launcher code never synchronizes back to those folders. Close older instances before editing or importing. A running old instance still uses its original paths. If changes were made during migration compare versions before resuming. Keep the D drive attached and use a protected backup before updates. Whole-folder backups can contain private audio, source text and large runtimes. The old Qt cache copy is under data\cache\qt-legacy. Generated OS or framework caches are separate from user records.

## Local discovery in chat and voice

- Try “What tools do you have?”, “What screen am I on?”, “Where do you save your memory?”, “Recording status” or “Development task queue”.
- “Hey, can you see the contract now?” asks for clarification. “Find it” immediately after that question checks the saved contact list. Say “legal agreement” to clarify a document instead. A legal question with explicit terms stays on the ordinary conversation route.
- Communication opens the map beside Development and Copy. Choose Review cards or Phone & recordings. Reopening Communication preserves a dirty card. A map position represents a reported area, never a live person. Explicit actions such as opening a card still use the existing reviewed workflow.
- Directory discovery uses labels, operation descriptions, the current Qt workspace and inbox state counts. It does not capture pixels, read unsaved text or run actions. Unknown availability is distinct from a successfully read empty list. Ordinary model conversations can still contain recent replies, retrieved facts and existing task context.

## Extending a workspace

Add a stable key and Capability(label, aliases, operations) to DIRECTORY in conversation/capabilities.py. Reuse a pane key or publish it from Main.qml's activeWorkspace. Keep live providers read-only, return only allowlisted values and handle storage failures. Wire services in app.py and keep Qt access on the UI thread. Add a narrow local question and a session-scoped topic for follow-ups where useful. Keep action requests under their existing permission and confirmation routes. Test with synthetic services, include a false-positive and a missing-source case, then refresh the source map with tools\refresh_nandi_map.py. The directory describes features. It does not grant a model permission to operate them.

## Editing contacts in conversation

In desktop chat or live voice, open Communication → Review cards and select a saved person. You can also name a unique person, for example “Change Rina’s area to Dhaka”. The map alone does not select someone for a pronoun.

Give one change at a time. Try “She lives in Khulna”, “She is available Friday”, “Her phone number is …”, “She prefers a morning call” or “Add a note that I should ask about transport”. For Bengali try “তার নাম রিনা” or “নোট করো সকালে কথা বলতে চান”. Phone digits are read individually. Check the preview. “Actually, Monday” corrects the last field. Further changes accumulate. Say “Save changes” or “সেভ করো” to commit, or “Cancel” to discard.

Recognized edits stay in memory for up to two minutes in the same conversation. Switching subjects discards the proposal. Saved notes append to existing notes. Changed names, areas and numbers require fresh verification. Duplicate names, unsaved edits and changed records block saves. Review fields manually when speech is unclear. The editor uses local phrase patterns and does not make calls or send messages. Recognized edit turns store placeholders in chat. Live speech recognition and unrecognized requests still use the configured service routes.
