"""Private, bounded request/reply channel to the independent NED checkout."""
import json
import os
from pathlib import Path
from select import select
import subprocess
from time import monotonic

from .conversation import History
from .errors import AdapterError

ROOT = Path.home() / "ned-lm"
WORKER = Path(__file__).with_name("ned_worker.py")


class LocalChat:
    def __init__(self, *, voice: bool = False, root: Path = ROOT):
        self.voice = voice
        self.root = root
        self.python = root / ".venv/bin/python"
        self.process: subprocess.Popen | None = None

    @property
    def running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    @property
    def installed(self) -> bool:
        return all(path.is_file() for path in (
            self.python, self.root / "ned/sample.py", self.root / "runs/train-100k/best.pt",
            self.root / "data/expanded100k/tokenizer.json"))

    def close(self):
        child, self.process = self.process, None
        if child is None:
            return
        with child:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    child.kill()

    def __call__(self, question: str, history: History) -> str:
        # NED learned single stories. Never splice unrelated chat into a prompt.
        if not question.strip() or len(question) > 1000:
            raise AdapterError("Invalid prompt.")
        try:
            if not self.running:
                self.close()
                if not self.installed:
                    raise AdapterError("Missing NED installation.")
                self.process = subprocess.Popen(
                    [str(self.python), "-I", "-B", str(WORKER)], cwd=self.root,
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                    bufsize=0)
            child = self.process
            assert child and child.stdin and child.stdout
            packet = json.dumps({"prompt": question, "voice": self.voice}).encode() + b"\n"
            if child.stdin.write(packet) != len(packet):
                raise AdapterError("Incomplete NED request.")
            data = bytearray()
            deadline = monotonic() + 20
            while len(data) <= 8192:
                remaining = deadline - monotonic()
                if remaining <= 0 or not select([child.stdout], [], [], remaining)[0]:
                    break
                part = os.read(child.stdout.fileno(), 8193 - len(data))
                if not part:
                    break
                data.extend(part)
                if data.endswith(b"\n") and len(data) <= 8192:
                    text = json.loads(data)
                    if isinstance(text, str):
                        text = " ".join(text.split())
                        if text and text.isprintable() and len(text) <= (240 if self.voice else 1000):
                            return text
                    break
            raise AdapterError("Invalid NED response.")
        except (OSError, ValueError, AdapterError, KeyboardInterrupt) as exc:
            self.close()
            if isinstance(exc, KeyboardInterrupt):
                raise
            raise AdapterError("Local NED generation failed.") from exc
