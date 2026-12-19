"""Data exchanged between local adapters. Proposals confer no authority."""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Iterator, Protocol


@dataclass(frozen=True, slots=True)
class AudioFrame:
    samples: bytes
    sample_rate: int = 16000
    channels: int = 1
    sample_width: int = 2

    def __post_init__(self) -> None:
        if any(type(n) is not int or n <= 0 for n in (
                self.sample_rate, self.channels, self.sample_width)):
            raise ValueError("Invalid audio format")
        if self.sample_width != 2 or not isinstance(self.samples, bytes) or not self.samples:
            raise ValueError("Expected nonempty PCM16 bytes")
        if len(self.samples) % (self.channels * self.sample_width):
            raise ValueError("Incomplete sample")


@dataclass(frozen=True, slots=True)
class AudioUtterance:
    frames: tuple[AudioFrame, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.frames, tuple) or not self.frames:
            raise ValueError("Expected a nonempty frame tuple")
        if any(not isinstance(f, AudioFrame) for f in self.frames):
            raise ValueError("Invalid frame")
        if len({(f.sample_rate, f.channels, f.sample_width) for f in self.frames}) != 1:
            raise ValueError("Mixed audio formats")


@dataclass(frozen=True, slots=True)
class Transcript:
    text: str
    language: str | None = None
    confidence: float | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.text, str):
            raise ValueError("Expected text")
        if self.confidence is not None and not 0 <= self.confidence <= 1:
            raise ValueError("Confidence outside [0, 1]")


@dataclass(frozen=True, slots=True)
class AssistantResponse:
    text: str
    should_speak: bool = True


@dataclass(frozen=True, slots=True)
class Intent:
    name: str
    target: str | None = None


@dataclass(frozen=True, slots=True)
class ActionProposal:
    request_id: str
    action: str
    target: str


class PermissionStatus(Enum):
    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_CONFIRMATION = "require_confirmation"


@dataclass(frozen=True, slots=True)
class PermissionDecision:
    proposal: ActionProposal
    status: PermissionStatus
    reason: str


@dataclass(frozen=True, slots=True)
class ExecutionResult:
    request_id: str
    success: bool
    message: str


@dataclass(frozen=True, slots=True)
class MemoryRecord:
    record_id: str
    category: str
    content: str
    created_at: datetime


class SpeechRecognizer(Protocol):
    def transcribe(self, audio: AudioUtterance) -> Transcript: ...


class SpeechSynthesizer(Protocol):
    """One configured voice. Output is mono PCM16 in playback order."""

    def synthesize(self, text: str) -> Iterator[AudioFrame]: ...


class LanguageModel(Protocol):
    def generate(self, prompt: str, max_new_tokens: int) -> str: ...


class MemoryStore(Protocol):
    def save(self, record: MemoryRecord) -> None: ...
    def search(self, query: str) -> list[MemoryRecord]: ...
    def delete(self, record_id: str) -> bool: ...


class PermissionEngine(Protocol):
    def evaluate(self, proposal: ActionProposal) -> PermissionDecision: ...
