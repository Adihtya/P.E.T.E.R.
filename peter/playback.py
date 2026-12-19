"""Explicit macOS playback. Never adjust the system volume or mute state."""
import argparse
import math
from pathlib import Path
import struct
import sys
import tempfile

from .audio_process import _run
from .cancellation import TurnToken
from .contracts import AudioFrame, AudioUtterance
from .errors import AdapterError


def test_tone() -> AudioFrame:
    """250 ms at 440 Hz with 10 ms ramps and a 2% full-scale peak."""
    samples = (round(655 * min(1, i / 160, (3999 - i) / 160)
                     * math.sin(2 * math.pi * 440 * i / 16000)) for i in range(4000))
    return AudioFrame(struct.pack("<4000h", *samples))


def _render(audio: AudioUtterance, token: TurnToken, *, offline: bool) -> bytes:
    token.checkpoint()
    first = audio.frames[0]
    rate = first.sample_rate
    if first.channels != 1 or not 8000 <= rate <= 192000:
        raise ValueError("Expected mono PCM16 at 8–192 kHz")
    if sum(len(f.samples) for f in audio.frames) > 30 * rate * 2:
        raise ValueError("Playback exceeds 30 seconds")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            binary = str(Path(tmp) / "playback")
            cache = Path(tempfile.gettempdir()) / "peter-m3a-cache"
            _run(["/usr/bin/swiftc", "-module-cache-path", str(cache),
                  str(Path(__file__).with_suffix(".swift")), "-o", binary], 120, token)
            payload = b"".join(f.samples for f in audio.frames)
            mode = "--offline" if offline else "--play"
            return _run([binary, mode, str(rate)], len(payload) / (2 * rate) + 6,
                        token, payload)
    except OSError as exc:
        raise AdapterError("Unable to launch playback helper.") from exc


def verify_offline(audio: AudioUtterance, token: TurnToken | None = None) -> tuple[int, float]:
    """Verify the native render without opening the physical output."""
    result = _render(audio, token or TurnToken(), offline=True)
    try:
        count, peak = result.split()
        samples, level = int(count), float(peak)
    except ValueError as exc:
        raise AdapterError("Invalid offline render report.") from exc
    if samples != sum(len(f.samples) // 2 for f in audio.frames) or not 0 <= level <= 1:
        raise AdapterError("Unexpected offline sample count or level.")
    return samples, level


def play(audio: AudioUtterance, token: TurnToken | None = None) -> None:
    """Play a bounded utterance at its own rate on the default output."""
    _render(audio, token or TurnToken(), offline=False)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--offline", action="store_true", help="Render in memory only")
    mode.add_argument("--tone", action="store_true", help="Play a short test tone")
    args = parser.parse_args()
    audio = AudioUtterance((test_tone(),))
    try:
        if args.offline:
            frames, peak = verify_offline(audio)
            print(f"Offline: {frames} samples, peak {peak:.5f}")
        else:
            play(audio)
    except AdapterError as exc:
        sys.exit(str(exc))
    except KeyboardInterrupt:
        sys.exit("Cancelled.")


if __name__ == "__main__":
    main()
