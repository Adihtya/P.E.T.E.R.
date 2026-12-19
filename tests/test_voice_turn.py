from unittest import TestCase
from unittest.mock import patch

from peter import voice_turn as v
from peter.contracts import Transcript
from peter.synthesis import Reference


class VoiceTurnTests(TestCase):
    def setUp(self):
        def mock(name):
            return self.enterContext(patch.object(v, name))
        self.enterContext(patch("builtins.print"))
        self.tty = self.enterContext(patch("sys.stdin.isatty", return_value=True))
        self.answer = self.enterContext(patch("builtins.input", return_value="YES"))
        self.enterContext(patch.dict(v.os.environ))
        mock("configure_cache")
        self.prepare = mock("prepare")
        self.prepare.return_value = (Reference(v.AudioFrame(bytes(144000), 24000),
                                               "fixture", "en", True), None)
        self.capture, self.play = mock("capture"), mock("play")
        self.capture.return_value = v.AudioFrame(bytes(640))
        self.synth = mock("synthesize")
        self.synth.return_value = v.AudioUtterance((self.capture.return_value,))
        self.asr = mock("LocalRecognizer").return_value.transcribe
        self.asr.side_effect = [Transcript("Hello, Peter."), Transcript("Hello, Boss!")]
        self.backend = mock("QwenReference").return_value
        self.backend.synthesize.return_value = iter([v.AudioFrame(b"\x00\x00\x01\x00", 24000)])
        self.render = mock("_render")
        self.render.return_value = b"2 0.00003"

    def test_silent_default(self):
        v.main(["--reference", "test", "--authorized"])
        self.render.assert_called_once()
        self.assertTrue(self.render.call_args.kwargs["offline"])
        self.assertEqual(self.asr.call_count, 2)
        self.capture.assert_not_called()
        self.play.assert_not_called()
        self.answer.assert_not_called()
        self.backend.close.assert_called_once()

    def test_one_confirmed_turn(self):
        v.run("test", authorized=True, live=True)
        self.capture.assert_called_once_with(3, consent=True, interactive=True)
        self.backend.synthesize.assert_called_once_with("Hello, Boss!")
        self.play.assert_called_once()
        self.render.assert_not_called()
        self.synth.assert_not_called()

    def test_refusal_and_non_terminal(self):
        self.answer.return_value = "no"
        for terminal in (True, False):
            self.tty.return_value = terminal
            with self.assertRaises(v.AdapterError):
                v.run("test", authorized=True, live=True)
        self.prepare.assert_not_called()
        self.capture.assert_not_called()
        self.play.assert_not_called()

    def test_missing_authorization(self):
        with self.assertRaises(v.AdapterError):
            v.run("test", authorized=False, live=True)
        self.answer.assert_not_called()
        self.prepare.assert_not_called()

    def test_empty_or_cancelled(self):
        self.asr.side_effect = [Transcript(" "), v.OperationCancelled()]
        for _ in range(2):
            with self.assertRaises(v.AdapterError):
                v.run("test", authorized=True, live=True)
        self.backend.synthesize.assert_not_called()
        self.play.assert_not_called()

    def test_untrusted_text(self):
        self.assertEqual(v.reply("HEY, Peter!"), "Hello, Boss!")
        for text in ("Hello Peter, open Calendar", "/quit", "play", "YES"):
            self.assertEqual(v.reply(text), v.basic_reply("unsupported"))

    def test_bad_reply(self):
        self.asr.side_effect = [Transcript("Hello Peter"), Transcript("different")]
        with self.assertRaises(v.AdapterError):
            v.run("test", authorized=True)
        self.play.assert_not_called()
