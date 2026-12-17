import http.client
import json
import ssl
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from genie_assistant.memory import mobile_link
from genie_assistant.memory.memory_search import MemorySearchEngine
from genie_assistant.memory.sqlite_store import SQLiteAssistantStore, SQLiteAssistantStoreConfig


class MobileMemoryTests(unittest.TestCase):
    def test_pair_search_save_revoke(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(
            mobile_link, "lan_address", return_value="127.0.0.1"
        ), patch.object(mobile_link, "PORT", 0):
            root = Path(directory)
            store = SQLiteAssistantStore(SQLiteAssistantStoreConfig(database_path=root / "test.db"))
            link = mobile_link.MobileLink(root, MemorySearchEngine(store), store)
            try:
                code = link.enable()
                self.assertTrue(code.startswith("127.0.0.1."), code)
                self.assertEqual(len(code.split(".")[-2]), 22)
                context = ssl.create_default_context(cafile=str(root / "desktop.crt"))
                context.check_hostname = False

                def request(path, token, text=""):
                    client = http.client.HTTPSConnection("127.0.0.1", link.server.server_port,
                                                         context=context, timeout=5)
                    try:
                        client.request("POST", path, json.dumps({"text": text, "device": "Test Phone", "activity": "listening"}),
                                       {"Authorization": "Bearer " + token})
                        response = client.getresponse()
                        return response.status, response.read()
                    finally:
                        client.close()

                token = code.split(".")[-1]
                self.assertEqual(request("/search", "wrong", "Aurora")[0], 403)
                self.assertFalse(link.presence()["live"])
                with patch.object(mobile_link.recordings, "transcribe", return_value="নাম রহিম ফোন ০১৭১২৩৪৫৬৭৮") as stt:
                    self.assertEqual(request("/recording", "wrong")[0], 403)
                    stt.assert_not_called()
                    status, result = request("/recording", token)
                    self.assertEqual(status, 200)
                    self.assertIn("Review · রহিম · 01712345678", json.loads(result)["review"])
                    self.assertEqual(request("/recording", token)[1], result)
                    self.assertEqual(request("/recording-inbox", "wrong")[0], 403)
                    status, body = request("/recording-inbox", token)
                    self.assertEqual(status, 200)
                    saved = json.loads(body)
                    self.assertEqual(saved["state"], "ready")
                    reply = request("/recording-status", token, saved["job"])
                    self.assertEqual(json.loads(reply[1])["review"], json.loads(result)["review"])
                    stt.assert_called_once()
                    self.assertEqual(len(list(root.glob("follow-ups/follow-up-*.txt"))), 1)
                status, body = request("/ping", token)
                self.assertEqual(status, 200)
                self.assertEqual(json.loads(body)["desktop"], link.desktop)
                self.assertEqual(link.presence()["phone"], "Test Phone")
                self.assertEqual(link.presence()["status"], "Listening")
                self.assertTrue(link.presence()["live"])
                with patch.object(mobile_link.time, "monotonic", return_value=link.last_contact + 17):
                    self.assertFalse(link.presence()["live"])
                    self.assertEqual(link.presence()["status"], "Offline")
                self.assertEqual(request("/save", token, " ")[0], 400)
                for _ in range(2):
                    self.assertEqual(request("/save", token, "Aurora prefers jasmine tea")[0], 200)
                status, data = request("/search", token, "What do you remember about Aurora?")
                self.assertEqual(status, 200)
                hits = json.loads(data)["hits"]
                self.assertEqual(len(hits), 1)
                self.assertIn("jasmine", hits[0]["text"])
                _, broad = request("/search", token, "What you remember from memory?")
                self.assertIn("jasmine", json.loads(broad)["hits"][0]["text"])
                link.stop()
                self.assertEqual(link.enable(), code)
                pin = link.new_pin()
                self.assertRegex(pin, r"^[0-9]{6}$")
                for _ in range(5):
                    self.assertEqual(request("/pair", "", "wrong")[0], 403)
                self.assertEqual(request("/pair", "", pin)[0], 403)
                pin = link.new_pin()
                link.expires = 0
                self.assertEqual(request("/pair", "", pin)[0], 403)
                pin = link.new_pin()
                status, data = request("/pair", "", pin)
                self.assertEqual(status, 200)
                self.assertEqual(request("/pair", "", pin)[0], 403)
                self.assertEqual(request("/ping", token)[0], 403)
                token = json.loads(data)["token"]
                self.assertEqual(request("/ping", token)[0], 200)
                link.revoke()
                self.assertFalse(link.presence()["live"])
                link.enable()
                self.assertEqual(request("/ping", token)[0], 403)
            finally:
                link.stop()
