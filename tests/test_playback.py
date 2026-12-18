"""No physical playback, even with the offline engine test enabled."""
import os
import struct
import sys
from unittest import TestCase, skipUnless
from unittest.mock import patch

from peter.audio_process import _run
from peter.cancellation import TurnToken
from peter.contracts import AudioFrame, AudioUtterance
from peter.errors import AdapterError, OperationCancelled
from peter.playback import _render, play, test_tone as tone


class PlaybackTests(TestCase):
    def test_ramped_tone(self):
        frame = tone()
        values = struct.unpack("<4000h", frame.samples)
        self.assertEqual(frame.sample_rate, 16000)
        self.assertEqual((values[0], values[-1]), (0, 0))
        self.assertEqual(max(map(abs, values)), 655)

    @patch("peter.playback._run")
    def test_preflight(self, run):
        for frame in (AudioFrame(bytes(4), channels=2), AudioFrame(bytes(2), 100),
                      AudioFrame(bytes(960002))):
            with self.assertRaises(ValueError):
                play(AudioUtterance((frame,)))
        token = TurnToken()
        token.cancel()
        with self.assertRaises(OperationCancelled):
            play(AudioUtterance((tone(),)), token)
        run.assert_not_called()

    @patch("peter.playback._run")
    def test_frame_order(self, run):
        frames = (AudioFrame(b"ab", 48000), AudioFrame(b"cd", 48000))
        play(AudioUtterance(frames))
        args = run.call_args.args
        self.assertEqual(args[0][1:], ["--play", "48000"])
        self.assertEqual(args[-1], b"abcd")

    def test_device_failure(self):
        with self.assertRaisesRegex(AdapterError, "audio device"):
            _run([sys.executable, "-c", "import sys; sys.exit(4)"], 3, TurnToken(), b"ab")

    def test_slow_pipe_does_not_drop_or_duplicate_bytes(self):
        data = bytes(range(256)) * 4096
        code = "import sys,time;time.sleep(.12);sys.stdout.buffer.write(sys.stdin.buffer.read())"
        self.assertEqual(_run([sys.executable, "-c", code], 4, TurnToken(), data), data)

    @skipUnless(os.getenv("PETER_TEST_RENDER") == "1", "requires macOS audio engine access")
    def test_offline_engine(self):
        result = _render(AudioUtterance((tone(),)), TurnToken(), offline=True)
        count, peak = result.split()
        self.assertEqual(int(count), 4000)
        self.assertAlmostEqual(float(peak), 655 / 32768, places=5)
