"""Limits for the offline foundation."""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AssistantConfig:
    assistant_name: str = "Peter"
    sample_rate: int = 16_000
    channels: int = 1
    sample_width: int = 2
    frame_duration_ms: int = 20
    max_recording_seconds: int = 30
    max_session_turns: int = 10
    offline_only: bool = True
    wake_word_enabled: bool = False
    memory_enabled: bool = False
    execution_enabled: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.assistant_name, str) or not self.assistant_name.strip():
            raise ValueError("Missing assistant name")
        for value, limit in ((self.sample_rate, 192000), (self.frame_duration_ms, 1000),
                             (self.max_recording_seconds, 30), (self.max_session_turns, 100)):
            if type(value) is not int or not 1 <= value <= limit:
                raise ValueError("Invalid resource limit")
        if self.sample_rate * self.frame_duration_ms % 1000:
            raise ValueError("Partial sample")
        if (type(self.channels) is not int or type(self.sample_width) is not int
                or self.channels != 1 or self.sample_width != 2):
            raise ValueError("Expected mono PCM16")
        if self.offline_only is not True or any(flag is not False for flag in (
                self.wake_word_enabled, self.memory_enabled, self.execution_enabled)):
            raise ValueError("Unsupported capability in V0")

    @property
    def frame_bytes(self) -> int:
        return self.sample_rate * self.frame_duration_ms // 1000 * self.sample_width

    @property
    def max_recording_bytes(self) -> int:
        """Raw PCM budget, independent of how capture callbacks split frames."""
        return self.sample_rate * self.channels * self.sample_width * self.max_recording_seconds
