import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from tools.rebuild_public_database import ROOT, rebuild, schema


class PublicDatabaseTests(unittest.TestCase):
    def test_portable_schema_and_public_data(self):
        self.assertEqual(schema(), (ROOT / "docs/nandi_schema.sql").read_text(encoding="utf8"))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "public.db"
            rebuild(target)
            with closing(sqlite3.connect(target)) as db:
                self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))
                self.assertFalse(db.execute("PRAGMA foreign_key_check").fetchall())
                self.assertEqual(db.execute("SELECT count(*), count(latitude) FROM public_areas").fetchone(),
                                 (587, 575))
                for _, name, kind, *_ in db.execute("PRAGMA table_list"):
                    if not name.startswith("sqlite_") and name != "public_areas" and kind in {"table", "virtual"}:
                        self.assertEqual(db.execute(f'SELECT count(*) FROM "{name}"').fetchone(), (0,), name)
            with self.assertRaises(FileExistsError):
                rebuild(target)
