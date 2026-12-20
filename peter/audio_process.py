"""Bounded subprocess communication for local audio adapters."""
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
import subprocess
from time import monotonic

from .cancellation import TurnToken
from .errors import AdapterError


def _run(command: list[str], timeout: float, token: TurnToken,
         payload: bytes | None = None, *, interactive: bool = False,
         poll: Callable[[], None] | None = None) -> bytes:
    token.checkpoint()
    deadline = monotonic() + timeout
    stdin = subprocess.PIPE if payload is not None else subprocess.DEVNULL
    if interactive:
        stdin = None
    with subprocess.Popen(command, stdin=stdin, stdout=subprocess.PIPE,
                          stderr=None if interactive else subprocess.DEVNULL) as child:
        # Python 3.12 can stop writing pending input after a communicate timeout.
        # Keep one writer and poll its future so cancellation stays responsive.
        with ThreadPoolExecutor(max_workers=1) as pool:
            try:
                pending = pool.submit(child.communicate, payload) if payload is not None else None
                while True:
                    token.checkpoint()
                    if poll:
                        poll()
                    if monotonic() >= deadline:
                        raise AdapterError("Audio helper timed out.")
                    try:
                        if pending is None:
                            data, _ = child.communicate(timeout=0.05)
                        else:
                            data, _ = pending.result(timeout=0.05)
                        break
                    except (subprocess.TimeoutExpired, TimeoutError):
                        continue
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
