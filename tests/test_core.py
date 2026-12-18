import unittest
from unittest.mock import Mock

from peter.core import Assistant, basic_reply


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
