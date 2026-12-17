CREATE TABLE archived_voice_prompts (prompt_id TEXT PRIMARY KEY, archived_at TEXT NOT NULL);

CREATE TABLE assistant_tasks (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    instructions_text TEXT NOT NULL,
    preferred_language TEXT NOT NULL,
    task_type TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    started_at TEXT,
    completed_at TEXT,
    cancelled_at TEXT,
    last_heartbeat_at TEXT,
    session_id TEXT,
    user_turn_id TEXT,
    assistant_turn_id TEXT,
    result_summary TEXT NOT NULL,
    error_message TEXT NOT NULL,
    metadata_json TEXT NOT NULL,
    archived_at TEXT
);

CREATE TABLE conversation_sessions (
    id TEXT PRIMARY KEY,
    started_at TEXT NOT NULL,
    ended_at TEXT,
    title TEXT NOT NULL,
    metadata_json TEXT NOT NULL
);

CREATE TABLE conversation_summaries(
        session_id TEXT PRIMARY KEY REFERENCES conversation_sessions(id) ON DELETE CASCADE,
        through_turn INTEGER NOT NULL, summary TEXT NOT NULL);

CREATE TABLE conversation_turns (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    speaker TEXT NOT NULL,
    text TEXT NOT NULL,
    language TEXT NOT NULL,
    turn_index INTEGER NOT NULL,
    source_type TEXT NOT NULL,
    created_at TEXT NOT NULL,
    metadata_json TEXT NOT NULL
);

CREATE TABLE development_events (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    project_id TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    details_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

CREATE TABLE development_projects (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    path TEXT NOT NULL UNIQUE,
                    is_genie INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

CREATE TABLE development_task_sessions (
                id TEXT PRIMARY KEY, task_id TEXT NOT NULL, started_at TEXT NOT NULL,
                ended_at TEXT, status TEXT NOT NULL, prompt TEXT NOT NULL,
                investigated TEXT NOT NULL DEFAULT '', changes TEXT NOT NULL DEFAULT '',
                tests TEXT NOT NULL DEFAULT '', blockers TEXT NOT NULL DEFAULT '',
                next_step TEXT NOT NULL DEFAULT '', result TEXT NOT NULL DEFAULT '',
                development_session_id TEXT);

CREATE TABLE development_tasks (
                id TEXT PRIMARY KEY, source_task_id TEXT UNIQUE, source_session_id TEXT,
                project_id TEXT NOT NULL, goal TEXT NOT NULL, source_conversation TEXT NOT NULL,
                criteria TEXT NOT NULL, priority INTEGER NOT NULL DEFAULT 3,
                necessity INTEGER NOT NULL DEFAULT 3,
                expected_value INTEGER NOT NULL DEFAULT 3, urgency INTEGER NOT NULL DEFAULT 3,
                effort INTEGER NOT NULL DEFAULT 3, estimated_tokens INTEGER NOT NULL DEFAULT 0,
                dependencies_json TEXT NOT NULL DEFAULT '[]', position INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'idea', next_step TEXT NOT NULL DEFAULT '',
                blockers TEXT NOT NULL DEFAULT '', verified_results TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL, archived_at TEXT, title TEXT NOT NULL DEFAULT '');

CREATE TABLE development_work (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    project_id TEXT NOT NULL,
                    request TEXT NOT NULL,
                    route TEXT NOT NULL,
                    status TEXT NOT NULL,
                    result_summary TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL
                );

CREATE TABLE edited_voice_prompts (prompt_id TEXT PRIMARY KEY, user_text TEXT NOT NULL, edited_at TEXT NOT NULL);

CREATE TABLE genie_prompts (id TEXT PRIMARY KEY, session_id TEXT NOT NULL, timestamp TEXT NOT NULL, user_text TEXT NOT NULL, language TEXT NOT NULL, source_type TEXT NOT NULL, tags_json TEXT NOT NULL, created_at TEXT NOT NULL, title TEXT NOT NULL);

CREATE TABLE git_backup_operations (
                    id TEXT PRIMARY KEY, policy_id TEXT NOT NULL, started_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL, phase TEXT NOT NULL, head_before TEXT NOT NULL DEFAULT '',
                    local_commit TEXT NOT NULL DEFAULT '', remote_commit TEXT NOT NULL DEFAULT '',
                    files_json TEXT NOT NULL DEFAULT '[]', message TEXT NOT NULL DEFAULT '');

CREATE TABLE git_backup_policies (
                    id TEXT PRIMARY KEY, root TEXT NOT NULL, branch TEXT NOT NULL,
                    remote TEXT NOT NULL, remote_url TEXT NOT NULL, enabled INTEGER NOT NULL,
                    authorized_at TEXT NOT NULL, last_nightly TEXT NOT NULL DEFAULT '',
                    pending_day TEXT NOT NULL DEFAULT '', last_attempt REAL NOT NULL DEFAULT 0,
                    last_local TEXT NOT NULL DEFAULT '', last_remote TEXT NOT NULL DEFAULT '',
                    local_commit TEXT NOT NULL DEFAULT '', remote_commit TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT '', UNIQUE(root, branch));

CREATE TABLE knowledge_memory (
    id TEXT PRIMARY KEY,
    memory_type TEXT NOT NULL,
    domain TEXT NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    summary TEXT NOT NULL,
    tags_json TEXT NOT NULL,
    source_type TEXT NOT NULL,
    source_ref TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    importance_score REAL NOT NULL
);

CREATE TABLE response_events (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    user_turn_id TEXT NOT NULL,
    assistant_turn_id TEXT NOT NULL,
    response_source TEXT NOT NULL,
    memory_hit_count INTEGER NOT NULL,
    local_model_used TEXT,
    cloud_model_used TEXT,
    tool_used TEXT,
    confidence_score REAL NOT NULL,
    created_at TEXT NOT NULL,
    metadata_json TEXT NOT NULL
);

CREATE TABLE tool_events (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    turn_id TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    input_payload_json TEXT NOT NULL,
    output_payload_json TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE VIRTUAL TABLE turn_search USING fts5(
            turn_id UNINDEXED, text, tokenize="unicode61 categories 'L* N* M* Co'");

CREATE INDEX idx_assistant_tasks_status_created_at ON assistant_tasks(status, created_at ASC);

CREATE INDEX idx_assistant_tasks_updated_at ON assistant_tasks(updated_at DESC);

CREATE INDEX idx_dev_task_sessions ON development_task_sessions(task_id, started_at);

CREATE INDEX idx_dev_tasks_order ON development_tasks(position);

CREATE INDEX idx_development_events_project ON development_events(project_id, created_at);

CREATE INDEX idx_development_events_session ON development_events(session_id, created_at);

CREATE INDEX idx_development_work_project ON development_work(project_id, updated_at);

CREATE INDEX idx_git_backup_history
                    ON git_backup_operations(policy_id, started_at);

CREATE INDEX idx_knowledge_updated_at ON knowledge_memory(updated_at DESC);

CREATE INDEX idx_response_events_created_at ON response_events(created_at DESC);

CREATE INDEX idx_sessions_started_at ON conversation_sessions(started_at DESC);

CREATE INDEX idx_tool_events_created_at ON tool_events(created_at DESC);

CREATE INDEX idx_turns_created_at ON conversation_turns(created_at DESC);

CREATE INDEX idx_turns_session_id ON conversation_turns(session_id, turn_index);

CREATE TRIGGER clear_session_summary AFTER DELETE ON conversation_sessions
        BEGIN DELETE FROM conversation_summaries WHERE session_id=old.id; END;

CREATE TRIGGER clear_summary_delete
            AFTER delete ON conversation_turns BEGIN
            DELETE FROM conversation_summaries WHERE session_id=old.session_id; END;

CREATE TRIGGER clear_summary_update
            AFTER update ON conversation_turns BEGIN
            DELETE FROM conversation_summaries WHERE session_id=old.session_id; END;

CREATE TRIGGER turn_search_delete AFTER delete ON conversation_turns
                BEGIN DELETE FROM turn_search WHERE turn_id=old.id; END;

CREATE TRIGGER turn_search_insert AFTER insert ON conversation_turns
                BEGIN INSERT INTO turn_search(turn_id,text) VALUES(new.id,new.text); END;

CREATE TRIGGER turn_search_update AFTER update ON conversation_turns
                BEGIN DELETE FROM turn_search WHERE turn_id=old.id; INSERT INTO turn_search(turn_id,text) VALUES(new.id,new.text); END;
