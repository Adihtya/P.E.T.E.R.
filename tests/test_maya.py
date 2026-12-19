import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from peter import maya
from peter.errors import AdapterError, OperationCancelled


class MayaTests(unittest.TestCase):
    def test_missing_or_partial(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for size in (0, 1):
                if size:
                    (root / next(iter(maya.FILES))).write_bytes(b"x")
                with self.assertRaises(AdapterError):
                    maya.verify(root)

    def test_bad_checksum(self):
        with TemporaryDirectory() as folder, patch.dict(maya.FILES, {"test": (1, "bad")}, clear=True):
            (Path(folder) / "test").write_bytes(b"x")
            with self.assertRaisesRegex(AdapterError, "Checksum"):
                maya.verify(Path(folder))

    def test_chunk_and_clamp(self):
        chunks = list(maya.frames([2.] * 24000 + [-2.], maya.TurnToken()))
        self.assertEqual([len(c.samples) for c in chunks], [48000, 2])
        self.assertEqual(chunks[0].samples[:2], bytes([255, 127]))
        self.assertEqual(chunks[1].samples, bytes([1, 128]))

    def test_nonfinite(self):
        with self.assertRaises(AdapterError):
            list(maya.frames([float("nan")], maya.TurnToken()))

    def test_cancel_before_loading(self):
        token = maya.TurnToken()
        token.cancel()
        with self.assertRaises(OperationCancelled):
            maya.MayaPreset(maya.Speaker("Siddhant"), "en", token)

    def test_no_substitution(self):
        with self.assertRaisesRegex(AdapterError, "preset"):
            maya.MayaPreset(maya.Speaker("other"), "en", maya.TurnToken())

    def test_preset_default(self):
        self.assertEqual(maya.select([]), (maya.MayaPreset, maya.Speaker("Siddhant")))

    def test_requires_both_flags_before_reading(self):
        with patch("peter.maya.prepare") as read, patch("sys.stderr"):
            for args in (["--reference", "test"], ["--authorized"], ["--reference", "test", "--auth"]):
                with self.assertRaises(SystemExit):
                    maya.select(args)
            read.assert_not_called()

    def test_reference_never_defaults_to_preset(self):
        with self.assertRaises(AdapterError):
            maya.MayaReference.parameters(maya.Speaker("Siddhant"), "en")

    def test_conditioning(self):
        from peter.synthesis import Reference
        ref = Reference(maya.AudioFrame(bytes([0, 128]) * 72000, 24000),
                        "Synthetic fixture", "en", True)
        with patch("peter.maya.prepare", return_value=(ref, None)) as read:
            backend, speaker = maya.select(["--reference", "test", "--authorized"])
            read.assert_called_once_with("test", "en", authorized=True)
        options = backend.parameters(speaker, "en")
        self.assertNotIn("voice", options)
        self.assertEqual(options["conditioning"], "icl")
        self.assertEqual(options["ref_audio"][0], -1)
        self.assertEqual(options["ref_text"], ref.transcript)
        with self.assertRaises(AdapterError):
            backend.parameters(speaker, "hi")

    def test_private_unique_wav(self):
        import wave
        with TemporaryDirectory() as d, patch("peter.maya.ROOT", Path(d)):
            first = maya.save_preview(bytes(480))
            self.assertNotEqual(first, maya.save_preview(bytes(240)))
            self.assertEqual(first.stat().st_mode & 0o777, 0o600)
            with wave.open(str(first)) as wav:
                self.assertEqual(wav.getparams()[:4], (1, 2, 24000, 240))
