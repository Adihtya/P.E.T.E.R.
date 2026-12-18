"""M3G synthetic benchmark. Never opens the microphone or plays sound."""
from dataclasses import dataclass
from time import perf_counter

from .cancellation import TurnToken
from .capture import _capture
from .errors import AdapterError
from .playback import _render
from .resample import prepare_audio


@dataclass(frozen=True)
class Measurements:
    capture_ms: float
    conversion_ms: float
    render_ms: float
    peak: float


def check() -> Measurements:
    token = TurnToken()
    start = perf_counter()
    source = _capture(2, token, synthetic=True)
    captured = perf_counter()
    if source.sample_rate != 48000 or len(source.samples) != 192000:
        raise AdapterError("Unexpected synthetic input format")
    audio = prepare_audio(source, token=token)
    converted = perf_counter()
    if len(audio.frames) != 100 or any(
        f.sample_rate != 16000 or len(f.samples) != 640 for f in audio.frames
    ):
        raise AdapterError("Unexpected normalized frame layout")
    count, peak = _render(audio, token, offline=True).split()
    end = perf_counter()
    if int(count) != 32000 or not 0.019 <= float(peak) <= 0.021:
        raise AdapterError("Unexpected offline output duration or peak")
    return Measurements((captured-start)*1000, (converted-captured)*1000,
                        (end-converted)*1000, float(peak))


if __name__ == "__main__":
    result = check()
    print(f"Fixture {result.capture_ms:.1f} ms | conversion {result.conversion_ms:.1f} ms | "
          f"offline rendering {result.render_ms:.1f} ms | peak {result.peak:.5f}")
