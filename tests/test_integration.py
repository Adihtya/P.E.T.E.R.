"""Exercise the complete turn without devices or weights."""
import subprocess
import sys
from threading import Event, Thread
from unittest import TestCase
from unittest.mock import Mock

from peter.contracts import AssistantResponse, AudioFrame, AudioUtterance, Transcript
from peter.core import Assistant, basic_reply
from peter.state import AssistantState as S


def capture() -> AudioUtterance:
    return AudioUtterance((AudioFrame(bytes(640)),))


class IntegrationTests(TestCase):
    def test_synthetic_turn_and_untrusted_transcript(self):
        states = []
        def record(result):
            def adapter(*args):
                states.append(assistant.state)
                return result
            return adapter

        recognizer = Mock()
        recognizer.transcribe.side_effect = record(Transcript("/quit"))
        respond = Mock(side_effect=record(AssistantResponse("fallback")))
        assistant = Assistant(record(capture()), respond, record(None), recognizer)
        self.assertTrue(assistant.turn())
        self.assertEqual(states, [S.LISTENING, S.TRANSCRIBING, S.THINKING, S.SPEAKING])
        respond.assert_called_once_with("/quit")
        self.assertIs(assistant.state, S.IDLE)

    def test_late_recognition_is_discarded(self):
        started, release = Event(), Event()
        def transcribe(audio):
            started.set()
            release.wait(timeout=3)
            return Transcript("hi")

        recognizer, respond, speak = Mock(), Mock(), Mock()
        recognizer.transcribe.side_effect = transcribe
        assistant = Assistant(capture, respond, speak, recognizer)
        results = []
        worker = Thread(target=lambda: results.append(assistant.turn()))
        worker.start()
        try:
            self.assertTrue(started.wait(timeout=2))
            assistant.cancel()
        finally:
            release.set()
            worker.join(timeout=2)
        self.assertEqual(results, [True])
        respond.assert_not_called()
        speak.assert_not_called()
        self.assertIs(assistant.state, S.IDLE)

    def test_silent_reply(self):
        speak = Mock()
        assistant = Assistant(lambda: "hi", lambda _: AssistantResponse("ok", False), speak)
        self.assertTrue(assistant.turn())
        speak.assert_not_called()
        self.assertIs(assistant.state, S.IDLE)

    def test_missing_recognizer(self):
        errors, output = [], []
        assistant = Assistant(capture, basic_reply, output.append, report_error=errors.append)
        self.assertTrue(assistant.turn())
        self.assertEqual(len(errors), 1)
        self.assertEqual(output, [])
        self.assertIs(assistant.state, S.IDLE)

    def test_cli(self):
        result = subprocess.run([sys.executable, "-B", "-m", "peter"], check=True,
                                input="नमस्ते\nopen Safari\n/quit\nhi\n",
                                text=True, capture_output=True, timeout=5)
        self.assertEqual(result.stdout.count("Hello, Boss!"), 1)
        self.assertTrue("Cancelled" in result.stdout or "couldn't verify" in result.stdout)
        self.assertEqual(result.stderr, "")
