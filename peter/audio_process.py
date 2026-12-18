"""Bounded subprocess communication for local audio adapters."""
import subprocess
from time import monotonic

from .cancellation import TurnToken
from .errors import AdapterError


def _run(command: list[str], timeout: float, token: TurnToken,
         payload: bytes | None = None, *, interactive: bool = False) -> bytes:
    token.checkpoint()
    deadline = monotonic() + timeout
    stdin = subprocess.PIPE if payload is not None else subprocess.DEVNULL
    if interactive:
        stdin = None
    with subprocess.Popen(command, stdin=stdin, stdout=subprocess.PIPE,
                          stderr=None if interactive else subprocess.DEVNULL) as child:
        try:
            while True:
                token.checkpoint()
                if monotonic() >= deadline:
                    raise AdapterError("Audio helper timed out.")
                try:
                    if payload is None:
                        data, _ = child.communicate(timeout=0.05)
                    else:
                        data, _ = child.communicate(payload, timeout=0.05)
                    break
                except subprocess.TimeoutExpired:
                    # communicate retains pending input across retries.
                    payload = None
        finally:
            if child.poll() is None:
                child.kill()
        token.checkpoint()
        if child.returncode == 5:
            raise AdapterError("Recording cancelled or too short.")
        if child.returncode == 3:
            raise AdapterError("Microphone access unavailable. Check macOS privacy settings.")
        if child.returncode:
            raise AdapterError("Audio helper failed. Check Swift tools and audio device.")
        return data
