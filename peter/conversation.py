"""English conversation with bounded, process-local context and no tools."""
from collections import deque
from collections.abc import Callable
from datetime import datetime

from .asr_scores import words

History = tuple[tuple[str, str], ...]
Generate = Callable[[str, History], str]


def _asks_time(key: str) -> bool:
    for suffix in (" please peter", " peter please", " peter", " please"):
        key = key.removesuffix(suffix)
    return key in {
        "time", "what time is it", "what time is it now", "what time is it right now",
        "what is the time", "what s the time", "whats the time", "tell me the time",
        "can you tell me the time", "could you tell me the time",
    }


class Conversation:
    def __init__(self, generate: Generate | None = None, clock=datetime.now):
        self.generate = generate
        self.clock = clock
        self.history: deque[tuple[str, str]] = deque(maxlen=4)

    def clear(self) -> None:
        self.history.clear()

    def answer(self, text: str) -> str:
        text = " ".join(text.split())
        if not text or len(text) > 1000:
            return "Please ask a shorter question, Boss."
        key = " ".join(words(text))
        if key in {"repeat", "repeat that", "say that again"}:
            return self.history[-1][1] if self.history else "Nothing to repeat yet, Boss."
        if key in {"hello", "hey", "hi", "hello peter", "hey peter", "hi peter", "namaste", "नमस्ते"}:
            result = "Hello, Boss!"
        elif _asks_time(key):
            result = self.clock().strftime("It's %I:%M %p, Boss.")
        elif key in {"what day is it", "what is the date", "date", "what day is it today"}:
            result = self.clock().strftime("Today is %A, %B %d, Boss.")
        elif key in {"thanks", "thank you", "thanks peter"}:
            result = "You're welcome, Boss."
        elif key in {"who are you", "what is your name"}:
            result = "I'm Peter, your local assistant."
        elif key in {"how are you", "how are you peter"}:
            result = "Ready to help, Boss. How's your day going?"
        elif self.generate is not None:
            result = self.generate(text, tuple(self.history))
        else:
            result = "I can help with greetings, time, and date. Try asking what time it is."
        self.history.append((text, result))
        return result
