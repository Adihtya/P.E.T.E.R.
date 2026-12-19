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
