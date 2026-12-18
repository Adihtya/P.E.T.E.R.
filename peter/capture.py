"""Explicit, one-shot native-rate capture. No audio files or automatic retries."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile
from time import monotonic

from .cancellation import TurnToken
from .config import AssistantConfig
from .contracts import AudioFrame
from .errors import AdapterError


def _decode(data: bytes, seconds: int) -> AudioFrame:
    rate = int.from_bytes(data[:4], "little")
    if not 1 <= rate <= 192000 or len(data) != 4 + rate * seconds * 2:
        raise AdapterError("Incomplete or invalid microphone data.")
    return AudioFrame(data[4:], sample_rate=rate)


def _run(command: list[str], timeout: float, token: TurnToken) -> bytes:
    token.checkpoint()
    deadline = monotonic() + timeout
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as child:
        try:
            while True:
                token.checkpoint()
                if monotonic() >= deadline:
                    raise AdapterError("Audio helper timed out.")
                try:
                    data, _ = child.communicate(timeout=0.05)
                    break
                except subprocess.TimeoutExpired:
                    continue
        finally:
            if child.poll() is None:
                child.kill()
        token.checkpoint()
        if child.returncode == 3:
            raise AdapterError("Microphone access unavailable. Check macOS privacy settings.")
        if child.returncode:
            raise AdapterError("Audio helper failed. Check Swift tools and audio input.")
        return data


def capture(seconds: int, *, consent: bool, token: TurnToken | None = None,
            config: AssistantConfig = AssistantConfig()) -> AudioFrame:
    """Call only after explicit consent. The returned block uses the device rate."""
    if consent is not True:
        raise AdapterError("Recording requires explicit consent.")
    if type(seconds) is not int or not 1 <= seconds <= config.max_recording_seconds:
        raise ValueError("Recording duration outside configured limits.")
    return _capture(seconds, token or TurnToken(), synthetic=False)


def _capture(seconds: int, token: TurnToken, *, synthetic: bool) -> AudioFrame:
    try:
        with tempfile.TemporaryDirectory() as tmp:
            binary = str(Path(tmp) / "capture")
            source = Path(__file__)
            _run(["/usr/bin/swiftc", "-module-cache-path",
                  str(Path(tempfile.gettempdir()) / "peter-m3a-cache"), str(source.with_suffix(".swift")),
                  "-Xlinker", "-sectcreate", "-Xlinker", "__TEXT", "-Xlinker",
                  "__info_plist", "-Xlinker", str(source.with_suffix(".plist")),
                  "-o", binary], 120, token)
            args = ["--synthetic"] if synthetic else ["--record", str(seconds)]
            data = _run([binary, *args], seconds + 35, token)
            return _decode(data, seconds)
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
