from unittest import TestCase

from peter.asr_scores import score


class ScoreTests(TestCase):
    def test_case_and_punctuation(self):
        self.assertEqual(score("Hello, Peter!", "hello peter"), (0, 2))

    def test_hindi_and_mixed_script(self):
        self.assertEqual(score("Peter, समय बताओ।", "peter समय बताओ"), (0, 3))
        self.assertEqual(score("समय", "samay"), (1, 1))
        self.assertEqual(score("दिन", "दीन"), (1, 1))

    def test_edits(self):
        self.assertEqual(score("open calendar", ""), (2, 2))
        self.assertEqual(score("open", "please open calendar"), (2, 1))
        with self.assertRaises(ValueError):
            score("!", "")
