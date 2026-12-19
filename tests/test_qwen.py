from array import array
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import wave

from peter import qwen
from peter.errors import AdapterError, OperationCancelled
from peter.synthesis import Reference, Speaker, TurnToken


class QwenTests(unittest.TestCase):
    def test_explicit_authorization_before_read(self):
        with patch("sys.stderr"), patch.object(qwen, "prepare") as read:
            for args in ([], ["--authorized"], ["--reference", "x"],
                         ["--reference", "x", "--auth"]):
                with self.assertRaises(SystemExit):
                    qwen.main(args)
            read.assert_not_called()

    def test_no_preset_fallback(self):
        with self.assertRaisesRegex(AdapterError, "Authorized"):
            qwen.QwenReference(Speaker("preset"), "en", TurnToken())

    def test_cancel_before_model_load(self):
        token = TurnToken()
        token.cancel()
        ref = Reference(qwen.AudioFrame(bytes(144000), 24000), "test", "en", True)
        with self.assertRaises(OperationCancelled):
            qwen.QwenReference(Speaker("test", ref), "en", token)

    def test_incomplete_or_corrupt(self):
        with TemporaryDirectory() as folder, patch.dict(qwen.WEIGHTS, {"test": (1, "bad")}, clear=True):
            with self.assertRaisesRegex(AdapterError, "incomplete"):
                qwen.verify(Path(folder))
            (Path(folder) / "test").write_bytes(b"x")
            with self.assertRaisesRegex(AdapterError, "Checksum"):
                qwen.verify(Path(folder))

    def test_private_output(self):
        with TemporaryDirectory() as folder, patch.object(qwen, "ROOT", Path(folder)):
            with redirect_stdout(StringIO()):
                for _ in range(2):
                    qwen.preview(qwen.frames([0, .5, -.25], TurnToken()), TurnToken())
            files = list(Path(folder).glob("*.wav"))
            self.assertEqual(len(files), 2)
            for path in files:
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)
                with wave.open(str(path)) as wav:
                    self.assertEqual(wav.getparams()[:4], (1, 2, 24000, 3))
                    self.assertEqual(list(array("h", wav.readframes(3))), [0, 4400, -2200])

    def test_reject_constant_or_clipped(self):
        with TemporaryDirectory() as folder, patch.object(qwen, "ROOT", Path(folder)):
            for audio in ([0, 0], [0, 1]):
                with self.assertRaises(AdapterError):
                    qwen.preview(qwen.frames(audio, TurnToken()), TurnToken())
            self.assertFalse(list(Path(folder).iterdir()))
