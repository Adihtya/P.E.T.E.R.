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
        self.factory = mock("QwenReference")
        self.backend = self.factory.return_value
        self.backend.synthesize.return_value = iter([v.AudioFrame(b"\x00\x00\x01\x00", 24000)])
        self.render = mock("verify_offline")
        self.render.return_value = (2, 0.00003)

    def test_silent_default(self):
        v.main(["--reference", "test", "--authorized"])
        self.render.assert_called_once()
        self.assertEqual(self.asr.call_count, 2)
        self.capture.assert_not_called()
        self.play.assert_not_called()
        self.answer.assert_not_called()
        self.backend.close.assert_called_once()

    def test_one_confirmed_turn(self):
        v.run("test", authorized=True, live=True)
        self.capture.assert_called_once_with(3, consent=True, interactive=True)
        self.assertEqual(self.backend.synthesize.call_args.args, ("Hello, Boss!",))
        self.assertTrue(self.backend.synthesize.call_args.kwargs["stream"])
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
        peter = v.Peter()
        self.assertEqual(peter.answer("HEY, Peter!"), "Hello, Boss!")
        for text in ("Hello Peter, open Calendar", "/quit", "play", "YES"):
            self.assertEqual(peter.answer(text), peter.answer("unsupported"))

    def test_bad_reply(self):
        self.asr.side_effect = [Transcript("Hello Peter"), Transcript("different")]
        with self.assertRaises(v.AdapterError):
            v.run("test", authorized=True)
        self.play.assert_not_called()

    def test_reuse_and_fresh_tokens(self):
        self.backend.synthesize.side_effect = lambda *a, **kw: iter([
            v.AudioFrame(b"\x00\x00\x01\x00", 24000)])
        self.asr.side_effect = [Transcript("Hello, Peter."), Transcript("Hello, Boss!")] * 3
        v.main(["--reference", "test", "--authorized", "--turns", "3"])
        self.factory.assert_called_once()
        self.backend.close.assert_called_once()
        tokens = [call.kwargs["token"] for call in self.backend.synthesize.call_args_list]
        self.assertEqual(len(set(tokens)), 3)
        self.assertEqual(self.render.call_count, 3)
        self.capture.assert_not_called()
        self.play.assert_not_called()

    def test_stop_before_second_capture(self):
        self.answer.side_effect = ["YES", ""]
        v.run("test", authorized=True, live=True, turns=3)
        self.assertEqual(self.answer.call_count, 2)
        self.capture.assert_called_once()
        self.play.assert_called_once()
        self.backend.close.assert_called_once()

    def test_cancel_second_turn_no_retry(self):
        self.asr.side_effect = [Transcript("hello"), v.OperationCancelled()]
        with self.assertRaises(v.AdapterError):
            v.run("test", authorized=True, live=True, turns=3)
        self.assertEqual(self.answer.call_count, 2)
        self.assertEqual(self.capture.call_count, 2)
        self.play.assert_called_once()
        self.backend.close.assert_called_once()

    def test_limits_checked_before_consent(self):
        for count in (0, -1, True, v.MAX_TURNS + 1):
            with self.assertRaises(v.AdapterError):
                v.run("test", authorized=True, live=True, turns=count)
        self.answer.assert_not_called()
        self.prepare.assert_not_called()

    def test_second_synthesis_failure_releases_engine(self):
        self.asr.side_effect = [Transcript("hi"), Transcript("hello")]
        self.backend.synthesize.side_effect = [
            iter([v.AudioFrame(b"\x00\x00\x01\x00", 24000)]), v.AdapterError("failed")]
        with self.assertRaises(v.AdapterError):
            v.run("test", authorized=True, live=True, turns=3)
        self.factory.assert_called_once()
        self.backend.close.assert_called_once()
        self.play.assert_called_once()
        self.assertEqual(self.answer.call_count, 2)

    def test_streaming_refusal(self):
        self.answer.return_value = ""
        with patch.object(v.stream_player, "compile_player") as compile_player:
            with self.assertRaises(v.AdapterError):
                v.run("test", authorized=True, live=True, stream=True)
            compile_player.assert_not_called()
        self.capture.assert_not_called()

    def test_streaming_live_consent_per_turn(self):
        self.answer.side_effect = ["YES", ""]
        with patch.object(v.stream_player, "compile_player") as compiler, \
                patch.object(v.stream_player, "render") as render:
            render.return_value = v.stream_player.Render(2, .1, .2, b"")
            v.run("test", authorized=True, live=True, stream=True, turns=2)
            compiler.assert_called_once()
            render.assert_called_once()
            self.assertIs(render.call_args.kwargs["live"], True)
        self.assertEqual(self.answer.call_count, 2)
        self.capture.assert_called_once()
        self.play.assert_not_called()
        self.backend.close.assert_called_once()

    def test_spoken_app_needs_separate_permission(self):
        self.asr.side_effect = [Transcript("Open Calculator.")]
        self.answer.side_effect = ["YES", "no"]
        with patch("peter.apps.resolve", return_value="Calculator"), \
                patch("peter.apps.identity", return_value=(1,)), \
                patch("peter.apps.subprocess.run") as launch:
            v.run("test", authorized=True, live=True, seconds=6)
            self.capture.assert_called_once_with(6, consent=True, interactive=True)
            self.assertEqual(self.answer.call_count, 2)
            launch.assert_not_called()
            self.assertEqual(self.backend.synthesize.call_args.args, ("Cancelled, Boss.",))
