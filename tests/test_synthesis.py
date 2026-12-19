from unittest import TestCase
from unittest.mock import Mock

from peter.cancellation import TurnToken
from peter.contracts import AssistantResponse, AudioFrame
from peter.core import Assistant
from peter.errors import AdapterError, OperationCancelled
from peter.state import AssistantState as S
from peter.synthesis import Reference, SilentMock, Speaker, VoiceRouter, deliver_clip, normalize


class VoiceTests(TestCase):
    def setUp(self):
        self.token = TurnToken()
        self.player = Mock()
        self.backend = Mock()
        self.factory = Mock(return_value=self.backend)
        self.router = VoiceRouter({"hi": self.factory, "en": SilentMock},
                                  deliver_clip(self.player))
        self.router.register(Speaker("test"))
        self.speak = self.router.bind("test", "hi")

    def test_normalize(self):
        self.assertEqual(normalize("  नमस्ते\t Cafe\u0301  "), "नमस्ते Café")
        for text in (" ", "a" * 1001, "a\0b"):
            with self.assertRaises(AdapterError):
                self.speak(text, self.token)
        self.factory.assert_not_called()

    def test_private_reference(self):
        audio = AudioFrame(bytes(144000), 24000)
        for frame, consent in [(audio, False), (AudioFrame(bytes(2)), True),
                               (AudioFrame(bytes(480002), 24000), True)]:
            with self.assertRaises(AdapterError):
                Reference(frame, "private words", "hi", consent)
        reference = Reference(audio, "private words", "hi", True)
        self.assertNotIn("private words", repr(reference))
        self.assertNotIn("samples", repr(reference))
        speaker = Speaker("mine", reference)
        self.router.register(speaker)
        self.backend.synthesize.return_value = iter([AudioFrame(bytes(8))])
        self.router.bind("mine", "hi")("hello", self.token)
        self.factory.assert_called_once_with(speaker, "hi", self.token)
        self.backend.close.assert_called_once()

    def test_route_and_removal(self):
        with self.assertRaises(AdapterError):
            self.router.register(Speaker("test"))
        with self.assertRaises(AdapterError):
            self.router.bind("test", "hinglish")("hi", self.token)
        self.router.forget("test")
        with self.assertRaises(AdapterError):
            self.speak("hi", self.token)
        self.factory.assert_not_called()

    def test_invalid_streams_close_backend(self):
        frame = AudioFrame(bytes(960), 24000)
        second = AudioFrame(bytes(48000), 24000)
        for frames in ([], [frame, AudioFrame(bytes(2))], [second] * 31,
                       [AudioFrame(bytes(4), channels=2)], [AudioFrame(bytes(48002), 24000)],
                       [AudioFrame(bytes(2))] * 3001):
            self.backend.synthesize.return_value = iter(frames)
            with self.assertRaises(AdapterError):
                self.speak("hello", self.token)
            self.backend.close.assert_called_once()
            self.backend.reset_mock()
        self.player.assert_not_called()

    def test_turn_to_clip(self):
        assistant = Assistant(lambda: "hi", lambda _: "  hello ", Mock(),
                              stream_reply=self.router.bind("test", "en"))
        assistant.turn()
        clip, token = self.player.call_args.args
        self.assertEqual(clip.frames, (AudioFrame(bytes(960), 24000),) * 2)
        self.assertIsInstance(token, TurnToken)
        assistant.speak.assert_not_called()
        self.assertIs(assistant.state, S.IDLE)

    def test_silent_reply(self):
        Assistant(lambda: "hi", lambda _: AssistantResponse("hi", False),
                  Mock(), stream_reply=self.speak).turn()
        self.factory.assert_not_called()

    def test_interrupt_closes_stream_before_unload(self):
        events = []
        def generate(text):
            try:
                events.append(text)
                yield AudioFrame(bytes(2))
                self.fail("resumed after cancellation")
            finally:
                events.append("close stream")

        def sink(frames, token):
            for _ in frames:
                events.append("received")
                assistant.cancel()

        self.backend.close.side_effect = lambda: events.append("unload")
        self.backend.synthesize.side_effect = generate
        router = VoiceRouter({"hinglish": self.factory}, sink)
        router.register(Speaker("test"))
        assistant = Assistant(lambda: "hi", lambda _: "  Peter   खोलो ", Mock(),
                              stream_reply=router.bind("test", "hinglish"))
        self.assertTrue(assistant.turn())
        self.assertIs(assistant.state, S.IDLE)
        self.assertEqual(events, ["Peter खोलो", "received", "close stream", "unload"])

    def test_cancel_before_load(self):
        self.token.cancel()
        with self.assertRaises(OperationCancelled):
            self.speak("hello", self.token)
        self.factory.assert_not_called()

    def test_failure_releases_route(self):
        self.backend.synthesize.side_effect = AdapterError("private")
        errors = []
        assistant = Assistant(lambda: "hi", lambda _: "hello", Mock(),
                              report_error=errors.append, stream_reply=self.speak)
        assistant.turn()
        self.assertIs(assistant.state, S.IDLE)
        self.assertNotIn("private", errors[0])
        self.backend.close.assert_called_once()
        self.backend.synthesize.side_effect = None
        self.backend.synthesize.return_value = iter([AudioFrame(bytes(8))])
        assistant.turn()
        self.player.assert_called_once()

    def test_busy_router_rejects_nested_generation(self):
        def consume(frames, token):
            next(frames)
            with self.assertRaises(AdapterError):
                router.bind("test", "en")("nested", token)
            with self.assertRaises(AdapterError):
                router.forget("test")
        router = VoiceRouter({"en": SilentMock}, consume)
        router.register(Speaker("test"))
        router.bind("test", "en")("hello", self.token)
        router.forget("test")

    def test_load_failure_releases_busy_flag(self):
        self.factory.side_effect = AdapterError("unavailable")
        with self.assertRaises(AdapterError):
            self.speak("hello", self.token)
        self.router.bind("test", "en")("hello", self.token)
        self.player.assert_called_once()

    def test_invalid_chunk_discards_clip(self):
        self.backend.synthesize.return_value = iter([AudioFrame(bytes(2)), None])
        with self.assertRaises(AdapterError):
            self.speak("hello", self.token)
        self.player.assert_not_called()
        self.backend.close.assert_called_once()

    def test_player_failure_unloads_backend(self):
        self.backend.synthesize.return_value = iter([AudioFrame(bytes(2))])
        self.player.side_effect = AdapterError("device failure")
        with self.assertRaises(AdapterError):
            self.speak("hello", self.token)
        self.backend.close.assert_called_once()
