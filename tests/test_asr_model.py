import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from peter import asr_model
from peter.errors import AdapterError


class ModelTests(TestCase):
    def setUp(self):
        self.model = Path(self.enterContext(TemporaryDirectory())) / "fixture.bin"
        self.cli = self.enterContext(patch("peter.asr_model.shutil.which", return_value="cli"))
        self.enterContext(patch.multiple(asr_model, MODEL=self.model, SIZE=4,
                                       SHA256=hashlib.sha256(b"test").hexdigest()))

    def test_missing_runtime(self):
        self.cli.return_value = None
        with self.assertRaisesRegex(AdapterError, "whisper-cli"):
            asr_model.preflight()

    def test_missing_or_incomplete(self):
        for data in (None, b"abc"):
            if data:
                self.model.write_bytes(data)
            with self.assertRaisesRegex(AdapterError, "incomplete"):
                asr_model.preflight()

    def test_wrong_content(self):
        self.model.write_bytes(b"tEst")
        with self.assertRaisesRegex(AdapterError, "checksum"):
            asr_model.preflight()

    def test_verified(self):
        self.model.write_bytes(b"test")
        self.assertEqual(asr_model.preflight(), ("cli", self.model))

    def test_small_never_falls_back_to_base(self):
        self.model.write_bytes(b"test")
        with self.assertRaisesRegex(AdapterError, "ggml-small.bin"):
            asr_model.preflight("small")

    def test_unlisted_model_rejected(self):
        with self.assertRaises(ValueError):
            asr_model.preflight("../other")
