"""Opt-in local model tests with synthetic speech only."""
import os
from unittest import TestCase, skipUnless

from peter.asr_eval import synthesize
from peter.recognition import LocalRecognizer


@skipUnless(os.getenv("PETER_TEST_ASR") == "1", "requires verified weights and macOS voices")
class InferenceTests(TestCase):
    def test_english(self):
        audio = synthesize("Hello Peter, open the calendar.", "Samantha")
        result = LocalRecognizer("en").transcribe(audio)
        self.assertIn("calendar", result.text.casefold())

    @skipUnless(os.getenv("PETER_TEST_SMALL") == "1", "requires verified multilingual Small")
    def test_small_english(self):
        audio = synthesize("Hello Peter, open the calendar.", "Samantha")
        result = LocalRecognizer("en", model="small").transcribe(audio)
        self.assertIn("calendar", result.text.casefold())
