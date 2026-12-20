"""Compile once per session. Each reply gets a bounded native player."""
from array import array
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
import os
from pathlib import Path
import select
import subprocess
import tempfile
from time import monotonic

from .audio_process import _run
from .cancellation import TurnToken
from .contracts import AudioFrame
from .errors import AdapterError


@dataclass(frozen=True)
class Render:
    samples: int
    first_ack: float
    elapsed: float
    pcm: bytes  # Only retained for the silent verification pass.
    estimated_gap: float = 0.0


@dataclass
class PlaybackClock:
    """Estimate starvation assuming immediate playback of the first packet."""
    end: float | None = None
    gap: float = 0.0

    def accept(self, at: float, seconds: float) -> None:
        if self.end is None:
            self.end = at
        self.gap += max(0.0, at - self.end)
        self.end = max(at, self.end) + seconds


@contextmanager
def compile_player() -> Iterator[Path]:
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp) / "stream-player"
        _run(["/usr/bin/swiftc", "-module-cache-path",
              str(Path(tempfile.gettempdir()) / "peter-m3a-cache"),
              str(Path(__file__).with_suffix(".swift")), "-o", str(binary)], 120, TurnToken())
        yield binary


def exchange(writer: int, reader: int, data: bytes, token: TurnToken) -> None:
    packet = memoryview(len(data).to_bytes(4, "little") + data)
    deadline = monotonic() + 6
    while True:
        token.checkpoint()
        if monotonic() >= deadline:
            raise AdapterError("Streaming player timed out.")
        readable, writable, _ = select.select([reader], [writer] if packet else [], [], .05)
        if readable:
            if packet or os.read(reader, 1) != (b"\x01" if data else b"\x02"):
                raise AdapterError("Invalid player acknowledgement.")
            return
        if writable:
            packet = packet[os.write(writer, packet):]


def render(binary: Path, frames: Iterator[AudioFrame], token: TurnToken, *,
           live: bool = False) -> Render:
    token.checkpoint()
    start = monotonic()
    total = 0
    saved = bytearray()
    clock = PlaybackClock()
    try:
        with subprocess.Popen([str(binary), "--play" if live is True else "--offline"],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL) as child:
            try:
                writer, reader = child.stdin.fileno(), child.stdout.fileno()
                os.set_blocking(writer, False)
                for frame in frames:
                    token.checkpoint()
                    data = frame.samples
                    if (frame.sample_rate != 24000 or frame.channels != 1
                            or len(data) > 15360 or total + len(data) > 1440000):
                        raise AdapterError("Invalid streaming audio.")
                    samples = array("h", data)
                    if -32768 in samples or 32767 in samples:
                        raise AdapterError("Clipped streaming audio.")
                    exchange(writer, reader, data, token)
                    at = monotonic()
                    clock.accept(at, len(data) / 48000)
                    if not total:
                        first = at - start
                    total += len(data)
                    if not live:
                        saved.extend(data)
                if not total:
                    raise AdapterError("Empty streaming reply.")
                exchange(writer, reader, b"", token)
                if child.wait(timeout=3):
                    raise AdapterError("Streaming player failed.")
                token.checkpoint()
                return Render(total // 2, first, monotonic() - start, bytes(saved), clock.gap)
            finally:
                if child.poll() is None:
                    child.kill()
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise AdapterError("Streaming player unavailable.") from exc
