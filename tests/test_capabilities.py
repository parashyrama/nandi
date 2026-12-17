import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from PySide6.QtCore import QObject, QUrl, Slot
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest

from genie_assistant.conversation import TurnOrchestrator
from genie_assistant.conversation.capabilities import CapabilityDirectory
from genie_assistant.conversation.context_manager import AssistantContext
from genie_assistant.conversation.response_router import RouteDecision
from genie_assistant.memory import SQLiteAssistantStore, SQLiteAssistantStoreConfig
from genie_assistant.qt.contact_review import ContactReview, card
from genie_assistant.services.memory_service import AssistantMemoryService
from tests import test_qt_interface as fixtures


class FakeLink(QObject):
    @Slot(result="QVariantMap")
    def presence(self):
        return {"live": False}

    @Slot(result="QVariantList")
    def recording_rows(self):
        return []


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.book = ContactReview(root)
        self.book.write(dict(people=[card(name="PrivateFixture", area="Test area")], sections=[]))
        self.events = []
        self.book.requested.connect(lambda *args: self.events.append(args))
        store = SQLiteAssistantStore(SQLiteAssistantStoreConfig(root / "test.db"))
        memory = AssistantMemoryService(store)
        self.session = memory.start_session("Local", {})
        self.general, self.search, self.context = Mock(), Mock(), Mock()
        self.search.search.return_value = []
        self.context.build.return_value = AssistantContext(self.session.id, "recent", "summary")
        self.general.route.return_value = RouteDecision(
            response_source="memory", answer_text="normal", answer_language="en",
            confidence_score=1, memory_hits=(), local_model_used=None,
            cloud_model_used=None, tool_result=None, metadata={})
        self.runner = TurnOrchestrator(memory_service=memory, memory_search=self.search,
            context_manager=self.context, response_router=self.general, contact_review=self.book)
        self.directory = self.runner.capabilities
        self.directory.inbox = Mock()
        self.directory.inbox.rows.return_value = [{"state": "ready", "detail": "PrivateFixture"}]

    def ask(self, text, source="text"):
        return self.runner.process_user_turn(session_id=self.session.id, user_text=text,
            user_source_type=source, language="en").answer_text

    def test_voice_text_followup(self):
        self.assertIn("legal", self.ask("Hey, can you see the contract now?", "stt"))
        self.assertIn("1 active", self.ask("Find it"))
        self.assertIn("1 ready", self.ask("Communicational Map Contract Recording inside you ... find that body", "stt"))
        self.assertIn("Area map", self.ask("Find it"))
        self.assertIn("genie_assistant.db", self.ask("Where do you save your memory?"))
        self.assertFalse(self.events or self.general.mock_calls or self.search.mock_calls or self.context.mock_calls)

    def test_correction_legal_and_model_context(self):
        self.book.set_workspace("map")
        self.book.focus_card("", True)
        self.ask("Can you see the contract now?")
        self.assertIn("1 active", self.ask("No, I meant contacts"))
        self.assertEqual("normal", self.ask("Explain the signed contract terms"))
        context = self.general.route.call_args.kwargs["context"]
        self.assertIn("Workspace: Area map", context.recent_turns_text)
        self.assertNotIn("PrivateFixture", context.recent_turns_text)
        self.assertEqual("summary", context.memory_summary)

    def test_project_storage_override(self):
        import os
        from unittest.mock import patch
        from genie_assistant.memory import recordings

        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {
            "NANDI_ASSISTANT_DATA_DIR": tmp, "LOCALAPPDATA": str(Path(tmp) / "unused")
        }):
            book = ContactReview()
            book.write(dict(people=[card(name="Example")], sections=[]))
            self.assertEqual(book.path, Path(tmp).resolve() / "Contacts" / "contacts.json")
            self.assertEqual(recordings._cache(), Path(tmp).resolve() / "Transcription")
            self.assertFalse((Path(tmp) / "unused").exists())

    def test_history_priority_and_screen(self):
        self.book.set_workspace("map")
        self.assertIn("Area map", self.ask("What are we doing?"))
        self.assertEqual(self.directory.answer("Search my chats about recordings", ()), (None, "history"))
        self.assertEqual(self.directory.answer("Where is the signed contract?", ()), (None, "legal"))
        self.assertIn("1 active", self.ask("How many contacts are on the map?"))
        self.assertFalse(self.events)

    def test_live_sources(self):
        self.assertIn("Phone & recordings", self.ask("What tools do you have?"))
        self.directory.inbox.rows.side_effect = OSError("PrivateFixture")
        self.assertIn("unavailable", self.ask("Recording status"))
        self.assertIn("unavailable", self.ask("Development tasks"))
        self.book.path.unlink()
        self.assertIn("unavailable", self.ask("Can you see my contacts?"))
        self.assertIn("unavailable", CapabilityDirectory().recordings())

    def select_fixture(self):
        self.book.set_workspace("contacts")
        person = self.book.read()["people"][0]
        self.book.focus_card(person["id"], True)
        return person

    def test_spoken_changes_and_observation(self):
        person = self.select_fixture()
        person.update(areaOK=True, nameOK=True, notes="Keep me")
        self.book.write(dict(people=[person], sections=[]))
        self.assertIn("Dhaka", self.ask("Change his area to Dhaka", "stt"))
        self.assertIn("Khulna", self.ask("No, I meant Khulna", "stt"))
        self.assertIn("prefers Friday", self.ask("Add a note that he prefers Friday", "stt"))
        self.assertEqual(self.book.read()["people"][0], person)
        self.assertIn("Saved", self.ask("Save changes", "stt"))
        updated = self.book.read()["people"][0]
        self.assertEqual(updated["area"], "Khulna")
        self.assertEqual(updated["notes"], "Keep me\nhe prefers Friday")
        self.assertFalse(updated["areaOK"])
        self.assertTrue(updated["nameOK"])
        self.assertFalse(self.general.mock_calls or self.events)
        history = self.runner._memory_service.get_session_turns(self.session.id)
        self.assertNotIn("Khulna", " ".join(t.text for t in history))

    def test_phone_and_cancel(self):
        person = self.select_fixture()
        self.assertIn("What phone", self.ask("Change her phone number", "stt"))
        self.assertIn("0 1 7 1 2 3 4 5 6 7 8", self.ask("zero one seven one two three four five six seven eight"))
        self.assertIn("Cancelled", self.ask("Cancel"))
        self.assertEqual(self.book.read()["people"][0], person)
        self.assertIn("0 1 7 1 2 3 4 5 6 7 8", self.ask("তার ফোন নম্বর ০১৭১২৩৪৫৬৭৮"))
        self.assertIn("Saved", self.ask("সেভ করো"))
        self.assertEqual(self.book.read()["people"][0]["phone"], "01712345678")

    def test_observation_and_lookup_are_distinct(self):
        self.select_fixture()
        editor = self.runner._editor
        for query in ("What's PrivateFixture's phone number?", "Area map", "Phone recordings"):
            self.assertIsNone(editor.respond(self.session.id, query))
        self.assertIn("notes", self.ask("She prefers a morning call", "stt"))
        self.assertIn("Saved", self.ask("Confirm"))
        self.assertEqual(self.book.read()["people"][0]["notes"], "She prefers a morning call")
        self.assertFalse(self.general.mock_calls)

    def test_expired_and_cross_session_confirmations(self):
        self.select_fixture()
        editor = self.runner._editor
        editor.respond("first", "His name is Other")
        self.assertIsNone(editor.respond("second", "Confirm"))
        editor.respond("first", "His name is Other")
        editor.pending.expires = 0
        self.assertIn("expired", editor.respond("first", "Confirm"))
        self.assertEqual(self.book.read()["people"][0]["name"], "PrivateFixture")

    def test_named_edit_and_ambiguity(self):
        self.assertIn("Dhaka", self.ask("Change PrivateFixture's area to Dhaka"))
        self.assertIn("Saved", self.ask("Confirm"))
        person = self.book.read()["people"][0]
        self.assertEqual(person["area"], "Dhaka")
        self.book.write(dict(people=[person, card(name="PrivateFixture")], sections=[]))
        self.assertIn("one matching", self.ask("Change PrivateFixture’s name to Example"))
        self.book.set_workspace("map")
        self.assertIn("Open", self.ask("Change his area to London"))
        self.assertFalse(self.general.mock_calls)

    def test_selection_and_revision_conflicts(self):
        person = self.select_fixture()
        self.ask("Her name is Example")
        self.book.focus_card("another", True)
        self.assertIn("changed", self.ask("Save it"))
        self.select_fixture()
        self.ask("He lives in Khulna")
        self.book.write(dict(people=[person], sections=[]))
        self.assertIn("changed", self.ask("Save changes"))
        self.assertEqual(self.book.read()["people"][0], person)
        self.assertEqual("normal", self.ask("Explain the legal contract terms"))
        self.assertIn("ready", self.ask("Phone recordings"))

    def test_communication_toolbar(self):
        case = fixtures.QtInterfaceTests()
        case.setUpClass()
        case.setUp()
        self.addCleanup(case.tearDown)
        engine = QQmlApplicationEngine()
        link = FakeLink()
        for key, value in (("bridge", case.bridge), ("contactReview", self.book), ("mobileLink", link)):
            engine.rootContext().setContextProperty(key, value)
        engine.load(QUrl.fromLocalFile(str(Path(__file__).resolve().parents[1] / "qt/qml/Main.qml")))
        window = engine.rootObjects()[0]
        def item(name):
            return window.findChild(QObject, name)
        desk = item("communicationWindow")
        try:
            window.show()
            QTest.qWait(100)
            button = item("contactReviewButton")
            self.assertTrue(button.property("visible"))
            button.clicked.emit()
            QTest.qWait(80)
            self.assertTrue(desk.property("visible"))
            self.assertEqual(self.book.workspace, "map")
            self.assertIn("Area map", self.ask("What screen am I on?"))
            item("areaMapToggle").clicked.emit()
            self.assertEqual(self.book.workspace, "contacts")
            name = item("reviewName")
            self.assertIn("Example", self.ask("Change her name to Example", "stt"))
            self.assertIn("Saved", self.ask("Save changes", "stt"))
            QTest.qWait(30)
            self.assertEqual(name.property("text"), "Example")
            self.assertIn("Monday", self.ask("She is available Monday"))
            name.setProperty("text", "Unsaved")
            name.textEdited.emit()
            self.assertIn("unsaved", self.ask("Save changes"))
            button.clicked.emit()
            self.assertTrue(desk.property("dirty"))
            self.assertFalse(desk.property("mapMode"))
            item("communicationRecordings").clicked.emit()
            QTest.qWait(100)
            self.assertEqual(self.book.workspace, "recordings")
            self.assertTrue(item("communicationPhoneDialog").property("visible"))
            self.book.requested.emit("", True)
            self.assertEqual(name.property("text"), "Unsaved")
            self.assertEqual(self.book.read()["people"][0]["name"], "Example")
        finally:
            desk.setProperty("dirty", False)
            desk.hide()
            window.close()
            engine.deleteLater()
            QTest.qWait(30)
