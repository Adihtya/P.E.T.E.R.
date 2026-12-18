"""No microphone access, including when native tests are enabled."""
import os
import shutil
import struct
import sys
from subprocess import TimeoutExpired
from unittest import TestCase, skipUnless
from unittest.mock import patch

from peter.capture import capture, _capture, _decode, _run
from peter.cancellation import TurnToken
from peter.config import AssistantConfig
from peter.errors import AdapterError, OperationCancelled


class CaptureTests(TestCase):
    @patch("peter.audio_process.subprocess.Popen")
    def test_preflight(self, spawn):
        with self.assertRaises(AdapterError):
            capture(1, consent=False)
        for seconds in (True, 0, 3, 31, 1.5):
            with self.assertRaises(ValueError):
                capture(seconds, consent=True, config=AssistantConfig(max_recording_seconds=2))
        token = TurnToken()
        token.cancel()
        with self.assertRaises(OperationCancelled):
            capture(1, consent=True, token=token)
        spawn.assert_not_called()

    def test_native_rate_and_exact_length(self):
        data = struct.pack("<I", 48000) + bytes(192000)
        self.assertEqual(_decode(data, 2).sample_rate, 48000)
        for packet in (b"", bytes(4), data[:-2], data + bytes(2)):
            with self.assertRaises(AdapterError):
                _decode(packet, 2)

    def test_denial_and_device_failure(self):
        for code, reason in [(3, "access"), (4, "audio device")]:
            with self.assertRaisesRegex(AdapterError, reason):
                _run([sys.executable, "-c", f"exit({code})"], 5, TurnToken())

    @patch("peter.audio_process.subprocess.Popen")
    def test_cancellation_kills_helper(self, spawn):
        token = TurnToken()
        child = spawn.return_value.__enter__.return_value
        child.poll.return_value = None
        def cancel(timeout):
            token.cancel()
            raise TimeoutExpired("fake", timeout)
        child.communicate.side_effect = cancel
        with self.assertRaises(OperationCancelled):
            _run(["fake"], 5, token)
        child.kill.assert_called_once()

    def test_timeout(self):
        with self.assertRaisesRegex(AdapterError, "timed out"):
            _run([sys.executable, "-c", "import time; time.sleep(5)"], 0.01, TurnToken())

    @skipUnless(os.getenv("PETER_TEST_SWIFT") == "1" and sys.platform == "darwin"
                and shutil.which("swiftc"), "requires opt-in Swift check")
    def test_native_final_buffer_trim(self):
        frame = _capture(1, TurnToken(), synthetic=True)
        self.assertEqual(frame.sample_rate, 8000)
        self.assertEqual(len(frame.samples), 16000)
        for offset in (0, 8192):
            self.assertEqual(struct.unpack_from("<3h", frame.samples, offset),
                             (-32768, 32767, 16384))
