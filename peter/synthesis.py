"""Single-owner speech routing. No model, device or file access on import."""
from collections.abc import Callable, Iterator, Mapping
from contextlib import closing
from dataclasses import dataclass, field
from typing import Protocol
import unicodedata

from .cancellation import TurnToken
from .contracts import AudioFrame, AudioUtterance, SpeechSynthesizer
from .errors import AdapterError

LANGUAGES = ("en", "hi", "hinglish")


def normalize(text: str) -> str:
    clean = " ".join(unicodedata.normalize("NFC", text).split())
    if not clean or len(clean) > 1000 or any(unicodedata.category(c) == "Cc" for c in clean):
        raise AdapterError("Invalid synthesis text.")
    return clean


@dataclass(frozen=True, slots=True)
class Reference:
    """An in-memory, explicitly authorized reference for a future voice adapter."""
    audio: AudioFrame = field(repr=False)
    transcript: str = field(repr=False)
    language: str
    authorized: bool = False

    def __post_init__(self) -> None:
        if self.authorized is not True:
            raise AdapterError("Reference permission required.")
        if self.language not in ("en", "hi") or not self.transcript.strip():
            raise AdapterError("Reference needs a language and exact transcript.")
        if (self.audio.channels != 1 or self.audio.sample_rate != 24000
                or not 3 * 48000 <= len(self.audio.samples) <= 10 * 48000):
            raise AdapterError("Expected 3–10 seconds of 24 kHz mono PCM16.")


@dataclass(frozen=True, slots=True)
class Speaker:
    name: str
    reference: Reference | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if not self.name.strip() or (self.reference is not None and
                                     not isinstance(self.reference, Reference)):
            raise AdapterError("Invalid speaker profile.")


class Backend(SpeechSynthesizer, Protocol):
    def close(self) -> None: ...


Factory = Callable[[Speaker, str, TurnToken], Backend]
Sink = Callable[[Iterator[AudioFrame], TurnToken], None]


class SilentMock:
    """Emit two silent 20 ms frames for integration tests only."""
    def __init__(self, speaker: Speaker, language: str, token: TurnToken):
        self.closed = False

    def synthesize(self, text: str) -> Iterator[AudioFrame]:
        if self.closed:
            raise AdapterError("Backend closed.")
        for _ in range(2):
            yield AudioFrame(bytes(960), 24000)

    def close(self) -> None:
        self.closed = True


def deliver_clip(player: Callable[[AudioUtterance, TurnToken], None]) -> Sink:
    """Bridge to the existing whole-clip player only when explicitly injected."""
    def consume(frames: Iterator[AudioFrame], token: TurnToken) -> None:
        clip = AudioUtterance(tuple(frames))
        token.checkpoint()
        player(clip, token)
    return consume


def _bounded(backend: Backend, text: str, token: TurnToken) -> Iterator[AudioFrame]:
    stream = backend.synthesize(text)
    rate = total = count = 0
    end = object()
    try:
        while True:
            token.checkpoint()
            frame = next(stream, end)
            token.checkpoint()
            if frame is end:
                if not count:
                    raise AdapterError("Empty speech stream.")
                return
            if not isinstance(frame, AudioFrame):
                raise AdapterError("Expected an audio frame.")
            rate = rate or frame.sample_rate
            count += 1
            total += len(frame.samples)
            if (frame.channels != 1 or not 8000 <= rate <= 48000
                    or frame.sample_rate != rate or len(frame.samples) > rate * 2
                    or total > 30 * rate * 2 or count > 3000):
                raise AdapterError("Invalid or oversized speech stream.")
            yield frame
    finally:
        close = getattr(stream, "close", None)
        if close is not None:
            close()


class VoiceRouter:
    """Explicit language routes and profiles. At most one loaded backend."""
    def __init__(self, routes: Mapping[str, Factory], sink: Sink):
        if not routes or any(lang not in LANGUAGES for lang in routes):
            raise ValueError("Select en, hi or hinglish routes.")
        self._routes = dict(routes)
        self._sink = sink
        self._profiles: dict[str, Speaker] = {}
        self._busy = False

    def register(self, speaker: Speaker) -> None:
        if speaker.name in self._profiles:
            raise AdapterError("Remove the old profile before replacing it.")
        self._profiles[speaker.name] = speaker

    def forget(self, name: str) -> None:
        if self._busy:
            raise AdapterError("Cancel the active turn before removing a profile.")
        self._profiles.pop(name, None)

    def bind(self, name: str, language: str) -> Callable[[str, TurnToken], None]:
        def speak(text: str, token: TurnToken) -> None:
            token.checkpoint()
            clean = normalize(text)
            if self._busy or name not in self._profiles or language not in self._routes:
                raise AdapterError("Voice route unavailable.")
            self._busy = True
            try:
                factory = self._routes[language]
                with closing(factory(self._profiles[name], language, token)) as backend:
                    token.checkpoint()
                    with closing(_bounded(backend, clean, token)) as stream:
                        self._sink(stream, token)
                        token.checkpoint()
            finally:
                self._busy = False
        return speak
