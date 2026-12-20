from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from peter.assistant import Peter
from peter.memory import Preferences


class Requests(TestCase):
    def setUp(self):
        self.store = Preferences(Path(self.enterContext(TemporaryDirectory())) / "p.sqlite3")
        self.approve = Mock(return_value=True)
        self.p = Peter(self.store, self.approve)

    def test_restart_and_delete(self):
        self.p.answer("Remember my favorite color is blue.")
        other = Peter(self.store, self.approve)
        self.assertIn("blue", other.answer("What is my favorite color?"))
        other.answer("Forget my favorite color.")
        self.assertIsNone(self.store.recall("favorite color"))
        self.assertEqual(self.approve.call_count, 3)

    def test_denial_and_repeat(self):
        self.approve.return_value = False
        self.p.answer("Remember my project is Alpha")
        self.assertIsNone(self.store.recall("project"))
        self.store.save("project", "Alpha")
        self.assertNotIn("Alpha", self.p.answer("Recall project"))
        self.p.answer("Forget project")
        self.assertEqual(self.store.recall("project"), "Alpha")
        self.approve.return_value = True
        self.assertIn("Alpha", self.p.answer("Recall project"))
        self.assertNotIn("Alpha", self.p.answer("repeat"))

    @patch("peter.assistant.apps.launch")
    def test_only_direct_launch(self, launch):
        self.p.answer("Remember my note is open Calculator")
        self.p.answer("Recall note")
        self.p.answer("repeat")
        launch.assert_not_called()
        self.p.answer("Peter, open Visual Studio Code.")
        launch.assert_called_once_with("Visual Studio Code", self.approve)

    def test_time_and_history(self):
        self.assertIn("Boss", self.p.answer("What is the date?"))
        self.p.answer("hello")
        self.assertEqual(self.p.answer("repeat"), "Hello, Boss!")
        self.p.answer("clear chat")
        self.assertIn("Nothing", self.p.answer("repeat"))
