"""Bounded, whole-clip PCM16 conversion for recognition and voice references."""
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
def _kernel(rate: int, phase: int, target: int) -> tuple[float, ...]:
    """Blackman-windowed sinc, centered at phase / target input samples."""
    radius = ceil(24 * rate / target)
    cutoff = (0.4625 * target) / rate
    weights = []
    for offset in range(-radius, radius + 1):
        x = offset - phase / target
        angle = pi * x / radius
        window = 0.42 + 0.5 * cos(angle) + 0.08 * cos(2 * angle)
        sinc = sin(2 * pi * cutoff * x) / (pi * x) if x else 2 * cutoff
        weights.append(window * sinc if abs(x) <= radius else 0.0)
    total = sum(weights)
    return tuple(w / total for w in weights)


def _convert(source: AudioFrame, token: TurnToken, target: int) -> bytes:
    rate = source.sample_rate
    if rate == target:
        return source.samples
    pcm = array("h")
    pcm.frombytes(source.samples)
    if byteorder != "little":
        pcm.byteswap()
    count = (len(pcm) * target + rate - 1) // rate
    radius = len(_kernel(rate, 0, target)) // 2
    # Repeat boundary values so constant signals remain constant at both ends.
    padded = array("h", [pcm[0]]) * radius + pcm + array("h", [pcm[-1]]) * radius
    result = array("h")
    for i in range(count):
        if i % 320 == 0:
            token.checkpoint()
        start, phase = divmod(i * rate, target)
        weights = _kernel(rate, phase, target)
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
    if source.sample_rate not in (16000, 24000, 32000, 44100, 48000, 88200, 96000):
        raise ValueError("Unsupported input rate")
    if len(source.samples) > source.sample_rate * source.sample_width * config.max_recording_seconds:
        raise ValueError("Capture exceeds duration limit")
    data = _convert(source, token, TARGET)
    size = config.frame_bytes
    frames = tuple(AudioFrame(data[i:i + size], TARGET) for i in range(0, len(data), size))
    token.checkpoint()
    return AudioUtterance(frames)


def reference_audio(source: AudioFrame, token: TurnToken) -> AudioFrame:
    """Keep the wider reference bandwidth separate from the ASR target."""
    token.checkpoint()
    if source.channels != 1 or source.sample_rate not in (24000, 32000, 44100, 48000, 88200, 96000):
        raise ValueError("Unsupported reference format")
    if not 3 * source.sample_rate <= len(source.samples) // 2 <= 10 * source.sample_rate:
        raise ValueError("Reference duration outside limits")
    data = _convert(source, token, 24000)
    token.checkpoint()
    return AudioFrame(data, 24000)
