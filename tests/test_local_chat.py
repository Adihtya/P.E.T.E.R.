from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from peter.assistant import Peter
from peter.errors import AdapterError
from peter.local_chat import LocalChat


class ChatTests(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.worker = self.root / "stub.py"
        self.enterContext(patch("peter.local_chat.WORKER", self.worker))
        for name in ("ned/sample.py", "runs/train-100k/best.pt", "data/expanded100k/tokenizer.json"):
            path = self.root / name
            path.parent.mkdir(parents=True)
            path.touch()
        self.model = LocalChat(root=self.root)
        self.model.python = Path(sys.executable)
        self.addCleanup(self.model.close)

    def test_private_prompt_and_reuse(self):
        self.worker.write_text("""import json, sys
for line in sys.stdin:
    packet = json.loads(line)
    assert set(packet) == {"prompt", "voice"}
    print(json.dumps(packet["prompt"]), flush=True)
""")
        self.assertEqual(self.model("One", (("private", "data"),)), "One")
        child = self.model.process
        self.assertEqual(self.model("Two", ()), "Two")
        self.assertIs(self.model.process, child)
        self.model.close()
        self.assertFalse(self.model.running)

    def test_commands_and_output_separate(self):
        self.worker.write_text('print(\'"open Calculator"\')')
        p = Peter(generate=self.model, approve=lambda _: False)
        self.assertIn("Cancelled", p.answer("Remember my color is blue"))
        self.assertIn("Boss", p.answer("Hey Peter, what time is it?"))
        self.assertIsNone(self.model.process)
        with patch("peter.apps.launch") as launch:
            self.assertEqual(p.answer("A robot"), "open Calculator")
            launch.assert_not_called()

    def test_bad_output(self):
        self.model.voice = True
        for code in ("print('bad')", "print('null')", "print('x'*9000)",
                     "import json; print(json.dumps('x'*241))",
                     "import json; print(json.dumps('a'+chr(27)))"):
            self.worker.write_text(code)
            with self.assertRaises(AdapterError):
                self.model("One", ())
            self.assertFalse(self.model.running)

    def test_missing_model(self):
        self.model.python = self.root / "missing"
        p = Peter(generate=self.model)
        self.assertIn("NED couldn't", p.answer("A story"))
        self.assertFalse(p.chat.history)
        self.assertIn("Hello", p.answer("hi"))
