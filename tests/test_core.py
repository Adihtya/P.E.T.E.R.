import unittest
from unittest.mock import Mock

from peter.core import Assistant, basic_reply
from peter.errors import AdapterError, InvalidStateError
from peter.state import AssistantState as S


class TurnTests(unittest.TestCase):
    def test_turn_preserves_language_and_order(self):
        respond = Mock(return_value="reply")
        output = []
        assistant = Assistant(lambda: "  मेरा Mac  ", respond, output.append)
        self.assertTrue(assistant.turn())
        respond.assert_called_once_with("मेरा Mac")
        self.assertEqual(output, ["reply"])

    def test_control_inputs_skip_response_and_output(self):
        for text, expected in [("  ", True), (" /QUIT ", False)]:
            with self.subTest(text=text):
                respond, speak = Mock(), Mock()
                self.assertIs(Assistant(lambda: text, respond, speak).turn(), expected)
                respond.assert_not_called()
                speak.assert_not_called()

    def test_greetings(self):
        for text in ("Hi", "HELLO", "नमस्ते", "Namaste"):
            self.assertEqual(basic_reply(text), "Hello, Aditya!")

    def test_command_is_only_text(self):
        self.assertEqual(basic_reply("open Safari"),
                         "I can only respond to greetings so far.")


class LifecycleTests(unittest.TestCase):
    def test_cancel_then_retry(self):
        output = []
        def reply(text):
            if not output and text == "first":
                assistant.cancel()
            return text

        assistant = Assistant(iter(["first", "second"]).__next__, reply, output.append)
        assistant.turn()
        assistant.turn()
        self.assertEqual(output, ["second"])

    def test_adapter_failure_is_redacted_and_recoverable(self):
        errors, output = [], []
        respond = Mock(side_effect=[AdapterError("private"), "ok"])
        assistant = Assistant(lambda: "hi", respond, output.append, report_error=errors.append)
        assistant.turn()
        self.assertIs(assistant.state, S.IDLE)
        self.assertEqual(len(errors), 1)
        self.assertNotIn("private", errors[0])
        assistant.turn()
        self.assertEqual(output, ["ok"])

    def test_programming_error_is_visible(self):
        assistant = Assistant(lambda: "hi", Mock(side_effect=TypeError), print)
        with self.assertRaises(TypeError):
            assistant.turn()
        self.assertIs(assistant.state, S.IDLE)

    def test_shutdown(self):
        for listen in (lambda: "/quit", Mock(side_effect=EOFError),
                       Mock(side_effect=KeyboardInterrupt)):
            assistant = Assistant(listen, basic_reply, print)
            self.assertFalse(assistant.turn())
            self.assertIs(assistant.state, S.STOPPED)
            with self.assertRaises(InvalidStateError):
                assistant.turn()
