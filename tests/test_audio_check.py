import os
from unittest import TestCase, skipUnless
from unittest.mock import patch

from peter.audio_check import check
from peter.contracts import AudioFrame
from peter.errors import AdapterError


class AudioCheckTests(TestCase):
    @patch("peter.audio_check._render")
    @patch("peter.audio_check._capture")
    def test_bad_input_stops_before_render(self, capture, render):
        capture.return_value = AudioFrame(bytes(640))
        with self.assertRaisesRegex(AdapterError, "input"):
            check()
        self.assertTrue(capture.call_args.kwargs["synthetic"])
        render.assert_not_called()

    @patch("peter.audio_check._render")
    @patch("peter.audio_check._capture")
    def test_silence_and_truncation_fail(self, capture, render):
        capture.return_value = AudioFrame(bytes(192000), 48000)
        for output in (b"32000 0", b"31999 0.02"):
            render.return_value = output
            with self.assertRaisesRegex(AdapterError, "output"):
                check()
            self.assertTrue(render.call_args.kwargs["offline"])

    @skipUnless(os.getenv("PETER_TEST_RENDER") == "1", "requires offline engine")
    def test_native_pipeline(self):
        self.assertAlmostEqual(check().peak, 0.02, delta=0.001)
