import math
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import wave

from peter.cancellation import TurnToken
from peter.contracts import AudioFrame
from peter.errors import AdapterError, OperationCancelled
from peter.voice_reference import levels, prepare


class ReferenceTests(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch("peter.voice_reference.ROOT", self.root))
        self.wav = self.root / "test.wav"
        self.text = self.root / "test.txt"
        self.text.write_text("नमस्ते Peter\n", encoding="utf-8")

    def write(self, rate=24000, seconds=3, channels=1, width=2):
        with wave.open(str(self.wav), "wb") as f:
            f.setparams((channels, width, rate, 0, "NONE", "NONE"))
            pattern = struct.pack("<8h", 0, 1000, 2000, 1000, 0, -1000, -2000, -1000)
            size = rate * seconds * channels * width
            f.writeframes((pattern * ((size + 15) // 16))[:size])

    def test_authorization_before_io(self):
        with patch("peter.voice_reference._file") as read:
            for value in (False, 1, None):
                with self.assertRaises(AdapterError):
                    prepare("test", "hi", authorized=value)
            read.assert_not_called()

    def test_preserve_and_redact(self):
        self.write(seconds=10)
        before = self.wav.read_bytes()
        ref, stats = prepare("test", "hi", authorized=True)
        self.assertEqual(ref.transcript, "नमस्ते Peter")
        self.assertNotIn("Peter", repr(ref))
        self.assertEqual(len(ref.audio.samples), 480000)
        self.assertEqual(stats.full_scale_samples, 0)
        self.assertEqual(self.wav.read_bytes(), before)
        self.assertEqual(len(list(self.root.iterdir())), 2)

    def test_native_conversion(self):
        for rate in (44100, 48000):
            self.write(rate)
            ref, _ = prepare("test", "en", authorized=True)
            self.assertEqual(ref.audio.sample_rate, 24000)
            self.assertEqual(len(ref.audio.samples), 144000)

    def test_invalid_format(self):
        for kwargs in (dict(seconds=2), dict(seconds=11), dict(channels=2),
                       dict(width=1), dict(rate=16000)):
            self.write(**kwargs)
            with self.assertRaises(AdapterError):
                prepare("test", "en", authorized=True)

    def test_incomplete_files(self):
        self.write()
        self.wav.write_bytes(self.wav.read_bytes()[:-100])
        with self.assertRaises(AdapterError):
            prepare("test", "en", authorized=True)
        self.write()
        for data in (b" ", b"\xff", b"a\x00"):
            self.text.write_bytes(data)
            with self.assertRaises(AdapterError):
                prepare("test", "en", authorized=True)

    def test_path_boundaries(self):
        self.write()
        for name in ("../test", "/tmp/test", ".", "test.wav"):
            with self.assertRaises(AdapterError):
                prepare(name, "en", authorized=True)
        (self.root / "other.txt").symlink_to(self.text)
        (self.root / "other.wav").write_bytes(self.wav.read_bytes())
        with self.assertRaises(AdapterError):
            prepare("other", "en", authorized=True)

    def test_signal_metrics(self):
        for sample in (0, 7):
            with self.assertRaises(AdapterError):
                levels(AudioFrame(struct.pack("<h", sample) * 10, 24000))
        stats = levels(AudioFrame(struct.pack("<4h", -32768, 0, 32767, 0), 24000))
        self.assertEqual(stats.full_scale_samples, 2)
        self.assertEqual(stats.peak_dbfs, 0)
        self.assertAlmostEqual(stats.rms_dbfs, 10 * math.log10(0.5), places=3)

    def test_cancel(self):
        token = TurnToken()
        token.cancel()
        with self.assertRaises(OperationCancelled):
            prepare("test", "en", authorized=True, token=token)

    def test_one_sample_short(self):
        with wave.open(str(self.wav), "wb") as f:
            f.setparams((1, 2, 44100, 0, "NONE", "NONE"))
            f.writeframes(b"abcd" * 66149 + b"ab")
        with self.assertRaisesRegex(AdapterError, "3–10"):
            prepare("test", "en", authorized=True)
