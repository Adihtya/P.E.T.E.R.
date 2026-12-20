from datetime import datetime
from unittest import TestCase
from unittest.mock import Mock

from peter.conversation import Conversation


class ConversationTests(TestCase):
    def test_local_answers(self):
        model = Mock()
        c = Conversation(model, lambda: datetime(2026, 1, 5, 13, 30))
        self.assertEqual(c.answer("Hello, Peter!"), "Hello, Boss!")
        self.assertIn("01:30 PM", c.answer("What time is it?"))
        self.assertIn("Monday", c.answer("date"))
        self.assertIn("Monday", c.answer("repeat that"))
        model.assert_not_called()

    def test_context_and_clear(self):
        c = Conversation(lambda question, history: str(len(history)))
        for i in range(8):
            self.assertEqual(c.answer(str(i)), str(min(4, i)))
        c.clear()
        self.assertEqual(c.answer("anything"), "0")

    def test_length_bound(self):
        c = Conversation()
        c.answer("a" * 1001)
        self.assertFalse(c.history)
