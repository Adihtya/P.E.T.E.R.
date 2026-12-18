"""Capture budgets and optional macOS interoperability check. No devices."""
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

from peter.config import AssistantConfig
from peter.contracts import AudioFrame


class AudioFormatTests(unittest.TestCase):
    def test_default_budget(self):
        config = AssistantConfig()
        self.assertEqual(config.frame_bytes, 640)
        self.assertEqual(config.max_recording_bytes, 960000)
        self.assertEqual(divmod(config.max_recording_bytes, config.frame_bytes), (1500, 0))

    def test_partial_last_frame(self):
        config = AssistantConfig(frame_duration_ms=30, max_recording_seconds=1)
        self.assertEqual(divmod(config.max_recording_bytes, config.frame_bytes), (33, 320))

    @unittest.skipUnless(os.getenv("PETER_TEST_SWIFT") == "1" and
                         sys.platform == "darwin" and shutil.which("swiftc"),
                         "requires the macOS Swift toolchain")
    def test_native_pcm_round_trip(self):
        config = AssistantConfig()
        pattern = struct.pack("<5h", -32768, -1, 0, 1, 32767)
        frame = AudioFrame(pattern * 64)
        self.assertEqual(len(frame.samples), config.frame_bytes)
        source = Path(__file__).with_name("read_pcm.swift")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "synthetic.wav"
            with wave.open(str(path), "wb") as wav:
                wav.setparams((frame.channels, frame.sample_width, frame.sample_rate,
                               0, "NONE", "NONE"))
                wav.writeframes(frame.samples)
            binary = Path(tmp) / "probe"
            subprocess.run(["swiftc", "-module-cache-path",
                            Path(tempfile.gettempdir()) / "peter-m3a-cache",
                            source, "-o", binary], check=True, timeout=120)
            result = subprocess.run([binary, path], check=True, stdout=subprocess.PIPE,
                                    timeout=10)
            self.assertEqual(result.stdout, frame.samples)
