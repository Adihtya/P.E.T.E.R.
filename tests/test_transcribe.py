from unittest import TestCase
from unittest.mock import patch

from peter.cancellation import TurnToken
from peter.contracts import AudioFrame, Transcript
from peter.errors import AdapterError, OperationCancelled
from peter.transcribe import listen_once


class TranscribeTests(TestCase):
    def setUp(self):
        self.model = self.enterContext(patch("peter.transcribe.LocalRecognizer"))
        self.capture = self.enterContext(patch("peter.transcribe.capture"))
        self.capture.return_value = AudioFrame(bytes(1920), 48000)
        self.token = TurnToken()

    def test_no_consent(self):
        with self.assertRaises(AdapterError):
            listen_once(1, "hi", consent=False, token=self.token)
        self.model.assert_not_called()
        self.capture.assert_not_called()

    def test_failed_preflight_never_records(self):
        self.model.side_effect = AdapterError("Missing weights")
        with self.assertRaises(AdapterError):
            listen_once(1, "auto", consent=True, token=self.token)
        self.capture.assert_not_called()

    def test_normalization_and_untrusted_text(self):
        recognize = self.model.return_value.transcribe
        recognize.return_value = Transcript("/quit")
        result = listen_once(1, "hi", consent=True, token=self.token)
        self.model.assert_called_once_with("hi", self.token, devanagari=False, model="base")
        self.assertEqual(recognize.call_args.args[0].frames, (AudioFrame(bytes(640)),))
        self.assertEqual(result.text, "/quit")

    def test_cancelled(self):
        self.token.cancel()
        with self.assertRaises(OperationCancelled):
            listen_once(1, "auto", consent=True, token=self.token)
        self.capture.assert_not_called()

    def test_opt_in_script_hint(self):
        listen_once(1, "hi", consent=True, token=self.token, devanagari=True, model="small")
        self.model.assert_called_once_with("hi", self.token, devanagari=True, model="small")
