from unittest import TestCase
from unittest.mock import patch

from peter.cancellation import TurnToken
from peter.capture import _decode
from peter.contracts import AudioFrame
from peter.errors import AdapterError, OperationCancelled
from peter.talk import talk


class TalkTests(TestCase):
    def setUp(self):
        self.tty = self.enterContext(patch("sys.stdin.isatty", return_value=True))
        self.key = self.enterContext(patch("builtins.input", return_value=""))
        self.capture = self.enterContext(patch("peter.talk.capture"))
        self.capture.return_value = AudioFrame(bytes(3840), 48000)
        self.play = self.enterContext(patch("peter.talk.play"))
        self.enterContext(patch("builtins.print"))
        self.token = TurnToken()

    def test_noninteractive(self):
        self.tty.return_value = False
        with self.assertRaises(AdapterError):
            talk(2, replay=True, token=self.token)
        self.capture.assert_not_called()

    def test_quit(self):
        self.key.return_value = "q"
        talk(2, replay=True, token=self.token)
        self.capture.assert_not_called()

    def test_no_replay(self):
        talk(2, replay=False, token=self.token)
        self.capture.assert_called_once_with(2, consent=True, interactive=True, token=self.token)
        self.play.assert_not_called()

    def test_replay_normalized_clip(self):
        talk(2, replay=True, token=self.token)
        audio, token = self.play.call_args.args
        self.assertIs(token, self.token)
        self.assertEqual(audio.frames, (AudioFrame(bytes(640)),) * 2)

    def test_cancel_discards_clip(self):
        def interrupted(*args, **kwargs):
            self.token.cancel()
            return AudioFrame(bytes(640))
        self.capture.side_effect = interrupted
        with self.assertRaises(OperationCancelled):
            talk(2, replay=True, token=self.token)
        self.play.assert_not_called()

    def test_failure_skips_replay(self):
        self.capture.side_effect = AdapterError("denied")
        with self.assertRaises(AdapterError):
            talk(2, replay=True, token=self.token)
        self.play.assert_not_called()

    def test_variable_length_only_on_request(self):
        header = (16000).to_bytes(4, "little")
        short = header + bytes(640)
        self.assertEqual(_decode(short, 1, variable=True), AudioFrame(bytes(640)))
        with self.assertRaises(AdapterError):
            _decode(short, 1)
        for data in (header, short + b"x", header + bytes(32002)):
            with self.assertRaises(AdapterError):
                _decode(data, 1, variable=True)
