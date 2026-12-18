import math
import struct
from unittest import TestCase
from unittest.mock import Mock
from peter.core import Assistant, basic_reply
from peter.contracts import Transcript

from peter.cancellation import TurnToken
from peter.config import AssistantConfig
from peter.contracts import AudioFrame
from peter.errors import OperationCancelled
from peter.resample import prepare_audio


def output(source, **kwargs):
    return b"".join(f.samples for f in prepare_audio(source, **kwargs).frames)


def tone_rms(hz):
    samples = [round(12000 * math.sin(2 * math.pi * hz * i / 48000)) for i in range(4800)]
    data = output(AudioFrame(struct.pack("<4800h", *samples), 48000))
    middle = struct.unpack("<1600h", data)[100:-100]
    return math.sqrt(sum(x*x for x in middle) / len(middle))


class ResampleTests(TestCase):
    def test_native_rates_and_constant_level(self):
        for rate in (32000, 44100, 48000, 88200, 96000):
            with self.subTest(rate=rate):
                value = struct.pack("<h", -1234)
                source = AudioFrame(value * (rate // 10), rate)
                self.assertEqual(output(source), value * 1600)

    def test_passband_and_alias_rejection(self):
        self.assertAlmostEqual(tone_rms(1000), 12000 / math.sqrt(2), delta=10)
        self.assertLess(tone_rms(12000), 10)

    def test_final_partial_frame(self):
        frames = prepare_audio(AudioFrame(bytes(962 * 2), 48000)).frames
        self.assertEqual([len(f.samples) for f in frames], [640, 2])
        self.assertTrue(all(f.sample_rate == 16000 for f in frames))

    def test_passthrough(self):
        data = bytes(range(256)) * 4
        self.assertEqual(output(AudioFrame(data)), data)

    def test_limits(self):
        for source in (AudioFrame(bytes(4), channels=2), AudioFrame(bytes(2), 8000),
                       AudioFrame(bytes(32002))):
            with self.assertRaises(ValueError):
                prepare_audio(source, AssistantConfig(max_recording_seconds=1))

    def test_cancel(self):
        token = TurnToken()
        token.cancel()
        with self.assertRaises(OperationCancelled):
            prepare_audio(AudioFrame(bytes(2)), token=token)

    def test_recognizer_receives_normalized_frames(self):
        source = AudioFrame(bytes(3840), 48000)
        recognizer = Mock()
        recognizer.transcribe.return_value = Transcript("hi")
        replies = []
        assistant = Assistant(lambda: prepare_audio(source), basic_reply,
                              replies.append, recognizer)
        assistant.turn()
        frames = recognizer.transcribe.call_args.args[0].frames
        self.assertEqual(frames, (AudioFrame(bytes(640)),) * 2)
        self.assertEqual(replies, ["Hello, Aditya!"])
