"""Stream English replies from a dedicated local Ollama instance."""
from collections.abc import Callable
from http.client import HTTPConnection, HTTPException
import json
from time import monotonic

from .conversation import History
from .errors import AdapterError

MODEL = "gemma4:e4b"
SYSTEM = (
    "You are Peter, a friendly professional English assistant. Address the user as Boss "
    "when natural. Answer directly in plain English. You have no tools, live data or "
    "computer access. Never claim to have executed actions or ask for confirmation codes."
)


class LocalChat:
    def __init__(self, emit: Callable[[str], None] | None = None, *, voice: bool = False):
        self.emit = emit
        self.voice = voice

    def __call__(self, question: str, history: History) -> str:
        style = (" Give a clear factual answer in one concise spoken sentence. No formatting."
                 if self.voice else " Keep answers concise, under 100 words.")
        messages = [{"role": "system", "content": SYSTEM + style}]
        for user, reply in history[-4:]:
            messages.extend([{"role": "user", "content": user[:320]},
                             {"role": "assistant", "content": reply[:400]}])
        messages.append({"role": "user", "content": question})
        data = json.dumps(dict(model=MODEL, messages=messages, stream=True, think=False,
                               keep_alive="5m", options=dict(num_ctx=4096,
                               num_predict=64 if self.voice else 256, temperature=0.0)))
        conn = HTTPConnection("127.0.0.1", 11435, timeout=30)
        deadline = monotonic() + 45
        answer = ""
        try:
            conn.request("POST", "/api/chat", data, {"Content-Type": "application/json"})
            response = conn.getresponse()
            if response.status != 200:
                raise AdapterError("Local model unavailable.")
            for _ in range(512):
                raw = response.readline(16385)
                if not raw or len(raw) > 16384 or monotonic() > deadline:
                    break
                event = json.loads(raw)
                part = event["message"]["content"]
                if not isinstance(part, str) or any(
                        not c.isprintable() and c not in "\n\t" for c in part):
                    break
                answer += part
                if len(answer) > (240 if self.voice else 3000):
                    break
                if part and self.emit:
                    self.emit(part)
                if event.get("done") is True:
                    if not answer.strip() or event.get("done_reason") == "length":
                        break
                    return " ".join(answer.split()) if self.voice else answer.strip()
        except (OSError, HTTPException, KeyError, TypeError, ValueError) as exc:
            raise AdapterError("Local model unavailable.") from exc
        finally:
            conn.close()
        raise AdapterError("Incomplete local reply.")
