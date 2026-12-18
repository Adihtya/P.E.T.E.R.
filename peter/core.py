"""One synchronous turn. Audio adapters own recording and playback."""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Assistant:
    listen: Callable[[], str]
    respond: Callable[[str], str]
    speak: Callable[[str], None]

    def turn(self) -> bool:
        """Return False to end the session. Ignore empty transcripts."""
        text = self.listen().strip()
        if text.casefold() == "/quit":
            return False
        if text:
            self.speak(self.respond(text))
        return True


def basic_reply(text: str) -> str:
    if text.casefold() in {"hello", "hi", "namaste", "नमस्ते"}:
        return "Hello, Aditya!"
    return "I can only respond to greetings so far."
