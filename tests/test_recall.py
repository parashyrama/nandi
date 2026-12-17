from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock

from genie_assistant.conversation import ContextManager, TurnOrchestrator
from genie_assistant.memory import MemorySearchEngine, SQLiteAssistantStore, SQLiteAssistantStoreConfig
from genie_assistant.services.memory_service import AssistantMemoryService


class RecallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "memory.db"
        self.db = SQLiteAssistantStore(SQLiteAssistantStoreConfig(self.path))
        self.time = datetime.now().astimezone().replace(hour=12)
        self.service = AssistantMemoryService(self.db, clock=lambda: self.time)
        self.search = MemorySearchEngine(self.db)
        self.chat = self.service.start_session("Test", {"project_id": "genie"})
        self.other = self.service.start_session("Other", {"project_id": "other"})

    def add(self, text, index=1, session=None):
        return self.service.add_turn(session_id=(session or self.chat).id, speaker="user",
            text=text, language="en", turn_index=index, source_type="stt", metadata={})

    def test_english_and_bengali_with_scope(self):
        self.time -= timedelta(days=1)
        self.add("Phone uploads stay local. ফোন রেকর্ডিং")
        self.add("Phone uploads elsewhere", session=self.other)
        self.time += timedelta(days=1)
        self.add("Phone uploads this morning", 2)
        reply = self.search.history_reply("Search chats yesterday in project Nandi about phone uploads")
        self.assertIn("stay local", reply)
        self.assertNotIn("elsewhere", reply)
        self.assertNotIn("morning", reply)
        self.assertIn("ফোন", self.search.history_reply("গতকাল রেকর্ডিং নিয়ে কী বলেছিলাম"))
        self.assertEqual(len(self.db.search_turns("রেকর্ডিং")), 1)
        self.assertFalse(self.db.search_turns("অসম্ভব"))
        self.assertIsNone(self.search.history_reply("I plan to work today"))

    def test_substring_fallback_and_precise_date(self):
        self.add("Our recording decision is final")
        self.db._fts = False
        self.assertIn("decision", self.search.history_reply(f"Search chats {self.time.date()} record"))
        self.assertNotIn("decision", self.search.history_reply("Search history yesterday record"))
        self.assertIsNone(self.search.history_reply("Remember to call today"))
        self.assertIsNone(self.search.history_reply("What is the plan today?"))

    def test_index_migration_and_updates(self):
        turn = self.add("Earlier upload")
        with closing(sqlite3.connect(self.path)) as db, db:
            for operation in ("insert", "update", "delete"):
                db.execute(f"DROP TRIGGER turn_search_{operation}")
            db.execute("DROP TABLE turn_search")
        store = SQLiteAssistantStore(SQLiteAssistantStoreConfig(self.path))
        self.assertTrue(store._fts)
        with closing(sqlite3.connect(self.path)) as db, db:
            def count():
                return db.execute("SELECT count(*) FROM turn_search WHERE turn_search MATCH 'upload'").fetchone()[0]
            self.assertEqual(count(), 1)
            db.execute("UPDATE conversation_turns SET text='changed' WHERE id=?", (turn.id,))
            self.assertEqual(count(), 0)
            db.execute("DELETE FROM conversation_turns WHERE id=?", (turn.id,))
            self.assertEqual(db.execute("SELECT count(*) FROM turn_search").fetchone()[0], 0)

    def test_running_summary(self):
        self.add("My goal is a local assistant")
        self.add("We decided to use cloud storage", 2)
        self.add("Correction: keep files offline", 3)
        self.add("Next we need to review contacts", 4)
        for i in range(5, 21):
            self.add(f"Later message {i}", i)
        context = ContextManager(self.service).build(self.chat.id, ()).recent_turns_text
        self.assertIn("local assistant", context)
        self.assertIn("offline", context)
        self.assertIn("review contacts", context)
        self.assertIn("Later message 20", context)
        self.assertIn("offline", self.db.saved_summary(self.chat.id, 4))
        self.assertIsNone(self.db.saved_summary(self.other.id, 4))

    def test_voice_uses_dated_local_reply(self):
        self.add("We decided to save uploads locally")
        router = Mock()
        runner = TurnOrchestrator(memory_service=self.service, memory_search=self.search,
                                  context_manager=ContextManager(self.service), response_router=router)
        result = runner.process_user_turn(session_id=self.chat.id, language="en",
                                          user_text="What did we decide today about uploads?")
        self.assertIn("save uploads locally", result.assistant_turn.text)
        self.assertIn(self.time.date().isoformat(), result.assistant_turn.text)
        self.assertEqual(result.response_source, "memory")
        router.route.assert_not_called()
