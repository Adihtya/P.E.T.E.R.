import unittest
from unittest.mock import patch

from peter import voice_eval as ev
from peter.synthesis import Reference


class TrialTests(unittest.TestCase):
    def test_permission_before_read(self):
        with patch.object(ev, "prepare") as read, patch("sys.stderr"):
            with self.assertRaises(SystemExit):
                ev.main(["hi", "--reference", "sample"])
            read.assert_not_called()

    def test_hindi_target_english_reference(self):
        ref = Reference(ev.AudioFrame(bytes(144000), 24000), "fixture", "en", True)
        speaker = ev.Speaker("test", ref)
        for lang in ("hi", "hinglish"):
            opts = ev.MayaTrial.parameters(speaker, lang)
            self.assertEqual((opts["lang_code"], opts["ref_lang"]), ("hi", "en"))
            self.assertNotIn("voice", opts)
        with self.assertRaises(ev.AdapterError):
            ev.MayaTrial.parameters(speaker, "en")

    def test_no_preset(self):
        with self.assertRaises(ev.AdapterError):
            ev.MayaTrial.parameters(ev.Speaker("test"), "hi")

    def test_resample_duration(self):
        clip = ev.AudioFrame(bytes([50, 0]) * 24000, 24000)
        frames = ev.prepare_audio(clip).frames
        self.assertTrue(all(f.sample_rate == 16000 for f in frames))
        self.assertEqual(b"".join(f.samples for f in frames), bytes([50, 0]) * 16000)

    def test_bad_outputs(self):
        class Fake:
            def synthesize(self, text):
                yield from output

        for output in ([], [ev.AudioFrame(bytes(2))],
                       [ev.AudioFrame(bytes(480002), 24000)],
                       [ev.AudioFrame(bytes(10), 24000)],
                       [ev.AudioFrame(bytes([0, 0, 255, 127]), 24000)]):
            with self.assertRaises(ev.AdapterError):
                ev.render(Fake(), "test", ev.TurnToken())

    def test_two_lines_per_language(self):
        self.assertEqual(set(ev.CASES), {"en", "hi", "hinglish"})
        for pair in ev.CASES.values():
            self.assertEqual(len(set(pair)), 2)
            for text in pair:
                self.assertRegex(text, "Boss|बॉस")

    def test_payload_timeout_terminates_slow_reader(self):
        import sys
        from peter.audio_process import _run
        with self.assertRaisesRegex(ev.AdapterError, "timed out"):
            _run([sys.executable, "-c", "import time; time.sleep(5)"],
                 0.1, ev.TurnToken(), bytes(500000))
