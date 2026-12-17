"""Rebuild a clean Nandi database without opening any live database."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from genie_assistant.memory import SQLiteAssistantStore, SQLiteAssistantStoreConfig
from genie_assistant.development.store import DevelopmentStore
from genie_assistant.development.tasks import DevelopmentTasks
from genie_assistant.development.git_backup_store import GitBackupStore
from genie_assistant.services.prompt_library_service import VoiceMemoryPromptLibraryService


def schema():
    with TemporaryDirectory() as directory:
        base = Path(directory)
        db = base / "clean.db"
        SQLiteAssistantStore(SQLiteAssistantStoreConfig(database_path=db))
        DevelopmentStore(db, base)
        DevelopmentTasks(db)
        GitBackupStore(db)
        VoiceMemoryPromptLibraryService(base / "unused.db", state_database_path=db)._state_connect().close()
        with closing(sqlite3.connect(db)) as conn:
            shadow = {row[1] for row in conn.execute("PRAGMA table_list") if row[2] == "shadow"}
            statements = [sql for name, sql in conn.execute(
                "SELECT name,sql FROM sqlite_schema WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' "
                "ORDER BY CASE type WHEN 'table' THEN 0 WHEN 'index' THEN 1 ELSE 2 END, name"
            ) if name not in shadow]
            if not any("VIRTUAL TABLE" in sql for sql in statements):
                raise RuntimeError("SQLite with FTS5 is required")
            return ";\n\n".join(statements) + ";\n"


def rebuild(target):
    sql = schema()
    areas = json.loads((ROOT / "qt/bangladesh.json").read_text(encoding="utf8"))["areas"]
    with target.open("xb"):
        pass
    with closing(sqlite3.connect(target)) as conn, conn:
        conn.executescript(sql)
        conn.execute("CREATE TABLE public_areas (name TEXT PRIMARY KEY, longitude REAL, latitude REAL)")
        conn.executemany("INSERT INTO public_areas VALUES (?,?,?)",
                         [(name, *(point or (None, None))) for name, point in areas.items()])
        if conn.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise RuntimeError("Database integrity check failed")
        print("Public areas:", len(areas))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply a new output database path or --schema")
    if sys.argv[1] == "--schema":
        print(schema(), end="")
    else:
        rebuild(Path(sys.argv[1]))
