"""Exercise the shared request handler across independent sessions."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

from peter.assistant import Peter
from peter.memory import Preferences


class ReleaseTests(TestCase):
    def test_preference_lifecycle_across_sessions(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "preferences.sqlite3"
            consent = Mock(side_effect=[True, False, True, True, True])

            def session():
                return Peter(Preferences(path), consent)

            first = session()
            self.assertIn("remember", first.answer("Remember my favorite color is blue."))
            second = session()
            self.assertIn("Cancelled", second.answer("Forget my favorite color"))
            self.assertIn("blue", second.answer("What is my favorite color?"))
            self.assertNotIn("blue", second.answer("repeat"))
            self.assertIn("cleared", second.answer("Forget my favorite color"))
            self.assertIn("don't have", session().answer("Recall favorite color"))
            self.assertEqual(consent.call_count, 5)
