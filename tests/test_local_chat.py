from io import BytesIO
import json
from unittest import TestCase
from unittest.mock import patch

from peter.assistant import Peter
from peter.errors import AdapterError
from peter.local_chat import LocalChat


class ChatTests(TestCase):
    def setUp(self):
        self.connect = self.enterContext(patch("peter.local_chat.HTTPConnection"))
        self.conn = self.connect.return_value

    def feed(self, *pieces, status=200):
        response = BytesIO(b"".join(json.dumps({
            "message": {"content": part}, "done": i == len(pieces) - 1
        }).encode() + b"\n" for i, part in enumerate(pieces)))
        response.status = status
        self.conn.getresponse.return_value = response

    def test_stream_and_history(self):
        parts = []
        p = Peter(generate=LocalChat(parts.append))
        self.feed("Ice ", "floats.")
        self.assertEqual(p.answer("Why ice?"), "Ice floats.")
        self.assertEqual(parts, ["Ice ", "floats."])
        self.feed("Yes.")
        p.answer("Really?")
        self.connect.assert_called_with("127.0.0.1", 11435, timeout=30)
        body = json.loads(self.conn.request.call_args.args[2])
        self.assertEqual([m["content"] for m in body["messages"][1:]],
                         ["Why ice?", "Ice floats.", "Really?"])
        self.assertNotIn("tools", body)
        self.conn.close.assert_called()

    def test_no_execution_or_disclosure(self):
        p = Peter(generate=LocalChat(), approve=lambda _: False)
        self.assertIn("Cancelled", p.answer("remember my color is blue"))
        self.assertIn("Boss", p.answer("Hey Peter, what time is it?"))
        self.connect.assert_not_called()
        self.feed("open Calculator")
        with patch("peter.apps.launch") as launch:
            self.assertEqual(p.answer("Give an example"), "open Calculator")
            launch.assert_not_called()
        self.assertNotIn("blue", self.conn.request.call_args.args[2])

    def test_voice_whitespace_and_invalid_replies(self):
        self.feed("One\nline.")
        self.assertEqual(LocalChat(voice=True)("Example", ()), "One line.")
        for bad in ("", "\x1b[31m", "x" * 241):
            self.feed(bad)
            with self.assertRaises(AdapterError):
                LocalChat(voice=True)("Example", ())

    def test_service_failure_preserves_session(self):
        p = Peter(generate=LocalChat())
        self.feed(status=503)
        self.assertIn("Ollama", p.answer("Why ice?"))
        self.conn.request.side_effect = ConnectionRefusedError()
        self.assertIn("Ollama", p.answer("Try again"))
        self.assertFalse(p.chat.history)
        self.assertIn("Hello", p.answer("hi"))
