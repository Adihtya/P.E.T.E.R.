from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from peter.memory import AdapterError, Preferences


class MemoryTests(TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(TemporaryDirectory())) / "test.sqlite3"
        self.store = Preferences(self.path)

    def test_restart_update_and_forget(self):
        self.store.save("Favorite Color", "Blue")
        self.assertEqual(Preferences(self.path).recall("favorite  color"), "Blue")
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.store.save("favorite color", "Green")
        self.assertEqual(self.store.recall("favorite color"), "Green")
        self.store.forget("favorite color")
        self.assertIsNone(Preferences(self.path).recall("favorite color"))

    def test_literal_and_invalid_data(self):
        self.store.save("note", "It's a test.")
        self.assertEqual(self.store.recall("note"), "It's a test.")
        for key, value in [("../key", "ok"), ("item", "x"*121), ("item", "bad\nvalue")]:
            with self.assertRaises(AdapterError):
                self.store.save(key, value)

    def test_reject_links_and_readable_files(self):
        other = self.path.with_suffix(".db")
        other.touch()
        self.path.symlink_to(other)
        with self.assertRaises(AdapterError):
            self.store.recall("test")
        other.chmod(0o644)
        with self.assertRaises(AdapterError):
            Preferences(other).recall("test")
