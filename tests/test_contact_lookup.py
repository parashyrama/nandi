from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from genie_assistant.conversation import TurnOrchestrator
from genie_assistant.conversation.contact_lookup import answer_contacts
from genie_assistant.qt.contact_review import ContactReview, card
from genie_assistant.memory import SQLiteAssistantStore, SQLiteAssistantStoreConfig
from genie_assistant.services.memory_service import AssistantMemoryService


class LookupTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.book = ContactReview(self.root)
        self.one = card(name="নমুনা", area="উজিরপুর", source="Mr. Guide")
        self.one.update(activity="Teaching", availability="Tuesday")
        self.two = card(name="Test", source="Mr. Guide")
        self.book.write(dict(people=[self.one, self.two, dict(card(), archived=True)], sections=[]))

        self.book.path.with_name("lookup_aliases.json").write_text(
            '{"names":{"example":"নমুনা"},"source":["guide","সহায়ক"]}', encoding="utf8")

    def lookup(self, text):
        return answer_contacts(self.book, text, ())

    def test_source_and_contract_confusion(self):
        for request in ("Show contacts from Guide", "Mr Guide gave us the contract",
                        "contract button in the GUI", "সহায়ক কন্টাক্ট"):
            self.assertIn("2 active", self.lookup(request))
        self.assertIsNone(self.lookup("Find the legal contract terms for Guide"))
        self.assertIsNone(self.lookup("Explain contracts"))
        self.assertIn("introducer", self.lookup("Call Mr Guide"))

    def test_map_aliases_and_current(self):
        events = []
        self.book.requested.connect(lambda key, show_map: events.append((key, show_map)))
        self.assertIn("Teaching", self.lookup("Show contacts in Uzirpur on the map"))
        self.assertEqual(events, [(self.one["id"],True)])
        self.assertIn("Tuesday", self.lookup("উজিরপুর কারা"))
        self.assertIn("verify", self.lookup("Call Example"))
        self.book.focus_card(self.one["id"], True)
        self.assertIn("Teaching", self.lookup("What are we doing?"))
        self.assertIn("Teaching", self.lookup("What is this person doing?"))
        areas = self.book.points([self.one, self.two])
        self.assertEqual(len(areas[0]["coords"]), 2)
        self.assertFalse(areas[1]["coords"])
        self.assertEqual(len(self.book.districts()), 64)

    def test_region_has_four_neighbors_and_preserves_bangladesh(self):
        shapes = self.book.neighbors()
        self.assertEqual({s["name"] for s in shapes}, {"India", "Nepal", "Bhutan", "Myanmar"})
        for shape in shapes:
            self.assertTrue(shape["rings"])
            for ring in shape["rings"]:
                self.assertEqual(ring[0], ring[-1])
        self.assertEqual(len(self.book.districts()), 64)

    def test_no_match_and_no_false_live_presence(self):
        self.assertIn("no matching area", self.lookup("Find contacts in London"))
        self.assertIn("Area missing", self.lookup("Contacts with no area"))
        self.assertIsNone(self.lookup("Where is Rangpur?"))
        self.assertIsNone(self.lookup("Find the signed contract document"))
        self.assertIn("Reported availability", self.lookup("Where is Example?"))

    def test_dialer_requires_review(self):
        with patch("PySide6.QtGui.QDesktopServices.openUrl", return_value=True) as dial:
            self.assertFalse(self.book.dial(self.one["id"]))
            dial.assert_not_called()
            self.one.update(nameOK=True,phoneOK=True,phone="01234567890")
            self.book.save(self.one)
            self.assertTrue(self.book.dial(self.one["id"]))
            self.assertEqual(dial.call_args.args[0].scheme(), "tel")

    def test_chat_and_voice_bypass_general_model(self):
        store = SQLiteAssistantStore(SQLiteAssistantStoreConfig(self.root / "test.db"))
        memory = AssistantMemoryService(store)
        chat = memory.start_session("Local", {})
        general, search, context = Mock(), Mock(), Mock()
        runner = TurnOrchestrator(memory_service=memory, memory_search=search,
            context_manager=context, response_router=general, contact_review=self.book)
        for source, text in [("stt","Mr Guide gave us the contract"), ("text","Find it")]:
            result = runner.process_user_turn(session_id=chat.id, user_text=text,
                                              user_source_type=source, language="en")
            self.assertIn("2 active", result.answer_text)
        self.assertFalse(general.mock_calls or search.mock_calls or context.mock_calls)
