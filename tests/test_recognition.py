from io import BytesIO
from unittest import TestCase
from unittest.mock import patch
import wave

from peter.contracts import AudioFrame, AudioUtterance, Transcript
from peter.errors import AdapterError, OperationCancelled
from peter.recognition import LocalRecognizer, wav_bytes


class RecognitionTests(TestCase):
    def setUp(self):
        self.enterContext(patch("peter.recognition.preflight", return_value=("cli", "model")))
        self.run = self.enterContext(patch("peter.recognition._run"))
        self.recognizer = LocalRecognizer()
        self.audio = AudioUtterance((AudioFrame(b"ab"), AudioFrame(b"cd")))

    def test_wav_and_untrusted_text(self):
        self.run.return_value = "  VS Code\nखोलो\x1b".encode()
        self.assertEqual(self.recognizer.transcribe(self.audio), Transcript("VS Code खोलो"))
        command, _, _, payload = self.run.call_args.args
        self.assertEqual(command[-2:], ["-f", "-"])
        self.assertEqual(command[-5:], ["-otxt", "-of", "-", "-f", "-"])
        with wave.open(BytesIO(payload)) as wav:
            self.assertEqual(wav.getparams()[:4], (1, 2, 16000, 2))
            self.assertEqual(wav.readframes(2), b"abcd")

    def test_silence(self):
        silence = AudioUtterance((AudioFrame(bytes(640)),))
        self.assertEqual(self.recognizer.transcribe(silence), Transcript(""))
        self.run.assert_not_called()

    def test_limits(self):
        for frame in (AudioFrame(bytes(2), 48000), AudioFrame(bytes(960002)),
                      AudioFrame(bytes(4), channels=2)):
            with self.assertRaises(ValueError):
                wav_bytes(AudioUtterance((frame,)))

    def test_cancel(self):
        self.recognizer.token.cancel()
        with self.assertRaises(OperationCancelled):
            self.recognizer.transcribe(self.audio)
        self.run.assert_not_called()

    def test_failure(self):
        self.run.side_effect = OSError("private")
        with self.assertRaisesRegex(AdapterError, "^Offline recognition failed.$"):
            self.recognizer.transcribe(self.audio)

    def test_corrupt_utf8_is_never_returned_as_text(self):
        self.run.return_value = b"open \xeb calendar"
        with self.assertRaises(AdapterError) as caught:
            self.recognizer.transcribe(self.audio)
        self.assertIsInstance(caught.exception.__cause__, UnicodeDecodeError)
