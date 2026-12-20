"""Explicit, one-shot native-rate capture. No audio files or automatic retries."""
import argparse
from collections.abc import Callable
from pathlib import Path
import sys
import tempfile

from .audio_process import _run
from .cancellation import TurnToken
from .config import AssistantConfig
from .contracts import AudioFrame
from .errors import AdapterError


def _decode(data: bytes, seconds: int, *, variable: bool = False) -> AudioFrame:
    rate = int.from_bytes(data[:4], "little")
    size = len(data) - 4
    limit = rate * seconds * 2
    if (not 1 <= rate <= 192000 or not 0 < size <= limit or size % 2
            or (not variable and size != limit)):
        raise AdapterError("Incomplete or invalid microphone data.")
    return AudioFrame(data[4:], sample_rate=rate)


def capture(seconds: int, *, consent: bool, token: TurnToken | None = None,
            ready: Callable[[], None] | None = None,
            interactive: bool = False, config: AssistantConfig = AssistantConfig()) -> AudioFrame:
    """Call only after explicit consent. The returned block uses the device rate."""
    if consent is not True:
        raise AdapterError("Recording requires explicit consent.")
    if type(seconds) is not int or not 1 <= seconds <= config.max_recording_seconds:
        raise ValueError("Recording duration outside configured limits.")
    if interactive and not sys.stdin.isatty():
        raise AdapterError("Interactive capture requires a terminal.")
    return _capture(seconds, token or TurnToken(), synthetic=False, interactive=interactive, ready=ready)


def _capture(seconds: int, token: TurnToken, *, synthetic: bool, interactive: bool = False,
             ready: Callable[[], None] | None = None) -> AudioFrame:
    if synthetic and seconds not in (1, 2):
        raise ValueError("Synthetic fixtures are one or two seconds long")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            binary = str(Path(tmp) / "capture")
            source = Path(__file__)
            _run(["/usr/bin/swiftc", "-module-cache-path",
                  str(Path(tempfile.gettempdir()) / "peter-m3a-cache"), str(source.with_suffix(".swift")),
                  "-Xlinker", "-sectcreate", "-Xlinker", "__TEXT", "-Xlinker",
                  "__info_plist", "-Xlinker", str(source.with_suffix(".plist")),
                  "-o", binary], 120, token)
            mode = "--talk" if interactive else "--record"
            if synthetic:
                args = ["--pipeline-fixture" if seconds == 2 else "--synthetic"]
            else:
                args = [mode, str(seconds)]
            if ready and not synthetic and not interactive:
                marker = Path(tmp) / "ready"

                def check():
                    if marker.exists():
                        marker.unlink()
                        ready()

                data = _run([binary, "--panel", str(seconds)], seconds + 35, token, poll=check)
            else:
                data = _run([binary, *args], seconds + 35, token, interactive=interactive)
            return _decode(data, seconds, variable=interactive)
    except OSError as exc:
        raise AdapterError("Unable to launch native capture helper.") from exc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=int, required=True, choices=range(1, 31),
                        metavar="SECONDS", help="Record default microphone for 1–30 seconds")
    args = parser.parse_args()
    print(f"Preparing {args.record}s microphone test. Ctrl-C cancels.", flush=True)
    try:
        frame = capture(args.record, consent=True)
    except AdapterError as exc:
        sys.exit(str(exc))
    except KeyboardInterrupt:
        sys.exit("Cancelled.")
    print(f"{frame.sample_rate} Hz, {len(frame.samples)} bytes, nonzero PCM: {any(frame.samples)}")


if __name__ == "__main__":
    main()
