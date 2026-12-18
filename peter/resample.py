"""Bounded, whole-clip PCM16 conversion for the recognition boundary."""
from array import array
from functools import lru_cache
from math import ceil, cos, pi, sin
from operator import mul
from sys import byteorder

from .cancellation import TurnToken
from .config import AssistantConfig
from .contracts import AudioFrame, AudioUtterance

TARGET = 16000


@lru_cache(maxsize=512)
def _kernel(rate: int, phase: int) -> tuple[float, ...]:
    """Blackman-windowed sinc, centered at phase / TARGET input samples."""
    radius = ceil(24 * rate / TARGET)
    cutoff = 7400 / rate
    weights = []
    for offset in range(-radius, radius + 1):
        x = offset - phase / TARGET
        angle = pi * x / radius
        window = 0.42 + 0.5 * cos(angle) + 0.08 * cos(2 * angle)
        sinc = sin(2 * pi * cutoff * x) / (pi * x) if x else 2 * cutoff
        weights.append(window * sinc if abs(x) <= radius else 0.0)
    total = sum(weights)
    return tuple(w / total for w in weights)


def _convert(source: AudioFrame, token: TurnToken) -> bytes:
    rate = source.sample_rate
    if rate == TARGET:
        return source.samples
    pcm = array("h")
    pcm.frombytes(source.samples)
    if byteorder != "little":
        pcm.byteswap()
    count = (len(pcm) * TARGET + rate - 1) // rate
    radius = len(_kernel(rate, 0)) // 2
    # Repeat boundary values so constant signals remain constant at both ends.
    padded = array("h", [pcm[0]]) * radius + pcm + array("h", [pcm[-1]]) * radius
    result = array("h")
    for i in range(count):
        if i % 320 == 0:
            token.checkpoint()
        start, phase = divmod(i * rate, TARGET)
        weights = _kernel(rate, phase)
        value = round(sum(map(mul, padded[start:start + len(weights)], weights)))
        result.append(max(-32768, min(32767, value)))
    if byteorder != "little":
        result.byteswap()
    return result.tobytes()


def prepare_audio(source: AudioFrame, config: AssistantConfig = AssistantConfig(),
                  token: TurnToken | None = None) -> AudioUtterance:
    """Downsample one mono capture, then split without dropping the final tail."""
    token = token or TurnToken()
    token.checkpoint()
    if source.channels != 1 or config.sample_rate != TARGET:
        raise ValueError("Expected mono input and a 16 kHz target")
    if source.sample_rate not in (16000, 32000, 44100, 48000, 88200, 96000):
        raise ValueError("Unsupported input rate")
    if len(source.samples) > source.sample_rate * source.sample_width * config.max_recording_seconds:
        raise ValueError("Capture exceeds duration limit")
    data = _convert(source, token)
    size = config.frame_bytes
    frames = tuple(AudioFrame(data[i:i + size], TARGET) for i in range(0, len(data), size))
    token.checkpoint()
    return AudioUtterance(frames)
