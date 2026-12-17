import tempfile
import unittest
from pathlib import Path

from genie_assistant.qt.contact_review import ContactReview, card


class ContactReviewTests(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.review = ContactReview(root.name)
        self.review.load()

    def test_confirm_fields_independently_and_reopen(self):
        draft = card(2, "পরীক্ষা", source="Example")
        draft.update(nameOK=True, phoneOK=True)
        self.assertEqual(self.review.save(draft), "")
        saved = self.review.load()["people"][0]
        self.assertTrue(saved["nameOK"])
        self.assertFalse(saved["phoneOK"])
        saved.update(phone="00123456789", area="Sample town", followed=True)
        self.assertEqual(self.review.save(saved), "")
        self.assertEqual(self.review.read()["people"], [saved])

    def test_distinct_people_can_have_same_name(self):
        for _ in range(2):
            self.assertEqual(self.review.save(card(name="Demo")), "")
        self.assertEqual(len(self.review.read()["people"]), 2)

    def test_blank_and_stale_updates_are_rejected(self):
        self.assertTrue(self.review.save(card()))
        other = ContactReview(self.review.path.parent.parent)
        other.load()
        self.review.save(card(name="New"))
        self.assertTrue(other.save(card(name="Old")))
        self.assertEqual(self.review.read()["people"][0]["name"], "New")

    def test_suggestions_never_assign_numbers(self):
        draft = card(name="Test")
        self.review.save(draft)
        self.assertIn("01712344567", self.review.numbers("[01:30] 017123 double four 567"))
        self.assertEqual(self.review.read()["people"][0]["phone"], "")

    def test_corrupt_store_is_not_overwritten(self):
        self.review.path.parent.mkdir(parents=True)
        self.review.path.write_text("broken")
        self.assertIn("error", self.review.load())
        self.assertTrue(self.review.save(card(name="Demo")))
        self.assertEqual(self.review.path.read_text(), "broken")
