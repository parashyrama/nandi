import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from genie_assistant.memory import recordings


class RecordingTests(unittest.TestCase):
    def test_worker_failure_does_not_publish_note(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(recordings, "_cache", return_value=Path(tmp)), \
                patch.object(recordings, "_run_worker", side_effect=recordings.WorkerError("Stopped")):
            result = recordings.import_recording(Path(tmp), io.BytesIO(b"test"), 4)
            self.assertIn("error", result)
            self.assertFalse(list(Path(tmp).glob("follow-up*")))

    def test_worker_output_reused_after_note_write_interruption(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(recordings, "_cache", return_value=Path(tmp)), \
                patch.object(recordings, "_run_worker") as worker:
            worker.side_effect = lambda path, progress: path.with_suffix(".transcript").write_text("hello")
            self.assertEqual(recordings.transcribe(b"test"), "hello")
            self.assertEqual(recordings.transcribe(b"test"), "hello")
            worker.assert_called_once()

    def test_spoken_digits_and_multiple_contacts(self):
        text = "আমার নাম রিনা ফোন শূন্য এক সাত এক দুই তিন চার পাঁচ ছয় সাত আট। নাম করিম নম্বর +৮৮০১৮-১২৩৪৫৬৭৮"
        self.assertEqual(list(recordings.candidates(text)), [
            "Review · রিনা · 01712345678", "Review · করিম · 01812345678"])

    def test_name_prefix(self):
        text = "My name is Reena. Phone number 01712345678"
        self.assertEqual(list(recordings.candidates(text)), ["Review · Reena · 01712345678"])

    def test_incomplete_number(self):
        self.assertEqual(list(recordings.candidates("০১৭১২৩৪৫")), ["Check digits · Unknown · 01712345"])

    def test_failed_import_does_not_save(self):
        with tempfile.TemporaryDirectory() as root, patch.object(recordings, "transcribe", return_value=""):
            result = recordings.import_recording(Path(root), io.BytesIO(b"test"), 4)
            self.assertIn("error", result)
            self.assertFalse(list(Path(root).iterdir()))
