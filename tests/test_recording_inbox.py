import io
import threading
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from genie_assistant.memory.recording_inbox import RecordingInbox


class InboxTests(unittest.TestCase):
    def wait_idle(self, inbox):
        deadline = time.monotonic() + 5
        while inbox.active and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertFalse(inbox.active)

    def test_saved_before_reply_and_duplicates(self):
        with TemporaryDirectory() as root, patch("genie_assistant.memory.recordings.transcribe") as speech:
            gate = threading.Event()
            speech.side_effect = lambda body, progress: gate.wait(4) and "Test transcript"
            inbox = RecordingInbox(root)
            try:
                job = inbox.save(io.BytesIO(b"abc"), 3)
                self.assertEqual(job["state"], "queued")
                self.assertEqual(next(inbox.folder.glob("*.audio")).read_bytes(), b"abc")
                self.assertEqual(inbox.save(io.BytesIO(b"abc"), 3)["job"], job["job"])
                self.assertNotIn("job", inbox.save(io.BytesIO(b"x"), 2))
                inbox.save(io.BytesIO(b"def"), 3)
            finally:
                gate.set()
            self.wait_idle(inbox)
            self.assertEqual(speech.call_count, 2)
            self.assertIn("Test transcript", inbox.status(job["job"])["review"])

    def test_native_failure_is_retryable_without_new_upload(self):
        with TemporaryDirectory() as root, patch("genie_assistant.memory.recordings.transcribe") as speech:
            from genie_assistant.memory.recordings import WorkerError
            speech.side_effect = WorkerError("Speech worker stopped")
            inbox = RecordingInbox(root)
            key = inbox.save(io.BytesIO(b"abc"), 3)["job"]
            self.wait_idle(inbox)
            self.assertIn("worker stopped", inbox.status(key)["detail"])
            self.assertEqual((inbox.folder / f"{key}.audio").read_bytes(), b"abc")
            speech.side_effect = None
            speech.return_value = "নমস্কার"
            inbox.retry(key)
            self.wait_idle(inbox)
            self.assertEqual(inbox.status(key)["state"], "ready")
            self.assertFalse((inbox.folder / f"{key}.error").exists())

    def test_restart_and_retry(self):
        with TemporaryDirectory() as root, patch("genie_assistant.memory.recordings.transcribe") as speech:
            speech.return_value = ""
            inbox = RecordingInbox(root)
            key = inbox.save(io.BytesIO(b"abc"), 3)["job"]
            self.wait_idle(inbox)
            inbox = RecordingInbox(root)
            self.assertEqual(inbox.status(key)["state"], "failed")
            speech.return_value = "hello"
            inbox.retry(key)
            self.wait_idle(inbox)
            self.assertEqual(inbox.status(key)["state"], "ready")
            inbox.note(key).unlink()
            restored = RecordingInbox(root)
            self.wait_idle(restored)
            self.assertEqual(restored.status(key)["state"], "ready")
