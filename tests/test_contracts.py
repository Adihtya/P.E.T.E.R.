from dataclasses import FrozenInstanceError
from unittest import TestCase

from peter.config import AssistantConfig
from peter.contracts import AudioFrame, AudioUtterance, Transcript


class ContractTests(TestCase):
    def test_audio(self):
        frame = AudioFrame(bytes(AssistantConfig().frame_bytes))
        self.assertEqual(len(frame.samples), 640)
        self.assertEqual(AudioUtterance((frame,)).frames[0], frame)
        for frames in [(), (frame, AudioFrame(bytes(2), 24000)), [frame]]:
            with self.assertRaises(ValueError):
                AudioUtterance(frames)

    def test_bad_samples(self):
        for args in [(b"",), (bytes(1),), (bytes(2), 0), (bytes(2), 16000, 2)]:
            with self.assertRaises(ValueError):
                AudioFrame(*args)

    def test_transcript(self):
        transcript = Transcript("VS Code खोलो")
        self.assertIsNone(transcript.confidence)
        with self.assertRaises(FrozenInstanceError):
            transcript.text = "changed"
        for score in [-1, 1.2, float("nan")]:
            with self.assertRaises(ValueError):
                Transcript("hi", confidence=score)

    def test_limits(self):
        self.assertFalse(AssistantConfig().execution_enabled)
        for kwargs in [dict(channels=True), dict(sample_width=2.0), dict(assistant_name=" "), dict(sample_rate=0),
                       dict(frame_duration_ms=1, sample_rate=44100),
                       dict(max_recording_seconds=31), dict(max_session_turns=0),
                       dict(execution_enabled=True), dict(offline_only=False)]:
            with self.assertRaises(ValueError):
                AssistantConfig(**kwargs)
