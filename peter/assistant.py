"""Local rule-based requests. Only direct inputs can propose a side effect."""
from collections.abc import Callable
import re

from . import apps
from .conversation import Conversation, Generate
from .errors import AdapterError
from .memory import Preferences, key_name


class Peter:
    def __init__(self, store: Preferences | None = None,
                 approve: Callable[[str], bool] = apps.confirm, *,
                 generate: Generate | None = None):
        self.store = store if store is not None else Preferences()
        self.approve = approve
        self.chat = Conversation(generate)

    def answer(self, text: str) -> str:
        if len(text) > 1000 or not text.isprintable():
            return "Please use a short, plain request, Boss."
        line = " ".join(text.split())
        line = re.sub(r"^(?:hey,? )?peter[, ]+|^please ", "", line, flags=re.I)
        question = line
        line = line.rstrip(".!?")
        try:
            match = re.fullmatch(r"(?:open|launch) (.+)", line, re.I)
            if match:
                return apps.launch(match[1], self.approve)
            match = re.fullmatch(r"remember (?:that )?(?:my )?(.+?) is (.+)", line, re.I)
            if match:
                key, value = key_name(match[1]), match[2]
                if len(value) > 120:
                    return "Please use a shorter value, Boss."
                if self.approve(f"Save or replace {key} with {value!r}?") is not True:
                    return "Cancelled, Boss."
                self.store.save(key, value)
                return "I'll remember that, Boss."
            match = re.fullmatch(r"(forget|recall|what is|what's) (?:my )?(.+)", line, re.I)
            if match and (match[1].lower() in ("forget", "recall") or
                          re.match(r"^(what is|what's) my ", line, re.I)):
                key = key_name(match[2])
                forget = match[1].lower() == "forget"
                action = "Delete" if forget else "Reveal"
                if self.approve(f"{action} saved preference {key}?") is not True:
                    return "Cancelled, Boss."
                if forget:
                    self.store.forget(key)
                    return "That preference is cleared, Boss."
                value = self.store.recall(key)
                return f"{key.capitalize()} is {value}, Boss." if value else "I don't have that saved, Boss."
        except (AdapterError, OSError, ValueError):
            return "I couldn't verify that request, Boss."
        if line.casefold() == "help":
            return "Ask for the time, open an app, or say remember my favorite color is blue."
        if line.casefold() == "clear chat":
            self.chat.clear()
            return "Session history cleared, Boss."
        try:
            return self.chat.answer(question if self.chat.generate else line)
        except AdapterError:
            return "NED couldn't continue that, Boss. Check the local model or try another prompt."
