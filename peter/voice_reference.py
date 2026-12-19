"""Explicit local reference preparation. No enrollment, recording or playback."""
import argparse
from array import array
from dataclasses import dataclass
from math import log10, sqrt
from pathlib import Path
import sys
import wave

from .cancellation import TurnToken
from .contracts import AudioFrame
from .errors import AdapterError
from .resample import reference_audio
from .synthesis import Reference

ROOT = Path(__file__).resolve().parents[1] / "private" / "voices"


@dataclass(frozen=True)
class Levels:
    peak_dbfs: float
    rms_dbfs: float
    full_scale_samples: int


def levels(audio: AudioFrame) -> Levels:
    samples = array("h", audio.samples)
    if sys.byteorder != "little":
        samples.byteswap()
    if max(samples) == min(samples):
        raise AdapterError("Reference is silent or constant.")
    peak = max(map(abs, samples))
    rms = sqrt(sum(x * x for x in samples) / len(samples))
    return Levels(20 * log10(peak / 32768), 20 * log10(rms / 32768),
                  samples.count(-32768) + samples.count(32767))


def _file(name: str, suffix: str, limit: int) -> Path:
    if not name.isascii() or not name.replace("-", "").replace("_", "").isalnum():
        raise AdapterError("Use a simple local reference identifier.")
    path = ROOT / (name + suffix)
    if (ROOT.parent.is_symlink() or ROOT.is_symlink() or path.is_symlink()
            or not path.is_file() or path.stat().st_size > limit):
        raise AdapterError("Missing, linked or oversized reference file.")
    return path


def prepare(name: str, language: str, *, authorized: bool = False,
            token: TurnToken | None = None) -> tuple[Reference, Levels]:
    """Read an authorized WAV and matching UTF-8 transcript from private/voices."""
    if authorized is not True or language not in ("en", "hi"):
        raise AdapterError("Explicit permission and reference language required.")
    token = token or TurnToken()
    token.checkpoint()
    try:
        text = _file(name, ".txt", 16384).read_text(encoding="utf-8-sig").strip()
        if not text or "\x00" in text:
            raise AdapterError("An exact transcript is required.")
        with wave.open(str(_file(name, ".wav", 2100000)), "rb") as wav:
            channels, width, rate, count = wav.getparams()[:4]
            if channels != 1 or width != 2 or not 3 * rate <= count <= 10 * rate:
                raise AdapterError("Expected 3–10 seconds of mono PCM16 WAV.")
            data = wav.readframes(count)
            if len(data) != 2 * count:
                raise AdapterError("Truncated WAV.")
        source = AudioFrame(data, rate)
        source_levels = levels(source)
        audio = reference_audio(source, token)
        levels(audio)
    except (OSError, EOFError, wave.Error, ValueError):
        raise AdapterError("Unreadable transcript or unsupported PCM WAV.") from None
    return Reference(audio, text, language, authorized), source_levels


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", help="File stem inside private/voices")
    parser.add_argument("--language", required=True, choices=["en", "hi"])
    parser.add_argument("--authorized", action="store_true", required=True,
                        help="I have permission to use this speaker's voice for synthesis")
    args = parser.parse_args()
    try:
        ref, stats = prepare(args.name, args.language, authorized=args.authorized)
    except AdapterError as exc:
        sys.exit(str(exc))
    print(f"Prepared in memory: {len(ref.audio.samples)/48000:.3f} s, 24 kHz mono PCM16")
    print(f"Source peak {stats.peak_dbfs:.1f} dBFS, RMS {stats.rms_dbfs:.1f} dBFS, "
          f"full-scale samples {stats.full_scale_samples}")
    print("Check speaker identity, background noise and transcript accuracy separately.")


if __name__ == "__main__":
    main()
