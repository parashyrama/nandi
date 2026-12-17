# Rebuilding a public Nandi database

This unencrypted rebuild gives a fresh installation the main SQLite schema and public geographic reference data. It cannot recover a user's memory. No live database is read or bundled.

From the repository root with the project dependencies and Python 3.13 with SQLite FTS5 installed, run

```powershell
.venv\Scripts\python.exe tools\rebuild_public_database.py data\nandi-public.db
.venv\Scripts\python.exe -m unittest tests.test_public_database
```

Use a new path in an existing directory. The command refuses to overwrite files. The generated database stays outside version control. [Schema SQL](nandi_schema.sql) contains just the application tables, indexes and triggers. The builder reads only schema definitions from a fresh temporary installation, omitting even its default project registration. It adds public_areas from qt/bangladesh.json with 587 area keys. Twelve ambiguous or missing points retain null coordinates. See the [map attribution](NANDI_MASTER_TIMELINE.md).

Live assistant history, contacts, notes, approval and login state, recordings, model files, separate voice and integration databases and private aliases are excluded. For the local lookup feature, optional spelling mappings live beside contacts.json in lookup_aliases.json. The names object maps lowercase spoken spellings to native spellings. The source array lists alternate spellings of one introducer. Keep this file private. See the [storage guide](conversation_memory.md) and maintain separate private backups.
