"""Choose a local greeting. Audio output requires explicit --play."""
import argparse
import sys
import wave

from .contracts import AudioFrame, AudioUtterance
from .errors import AdapterError
from .playback import play, verify_offline
from .voice_reference import ROOT

TONES = ("professional", "friendly")


def greeting(tone: str) -> AudioUtterance:
    if tone not in TONES:
        raise AdapterError("Unknown greeting.")
    folder = ROOT / "greetings"
    path = folder / (tone + ".wav")
    try:
        if (any(p.is_symlink() for p in (ROOT.parent, ROOT, folder, path))
                or not path.is_file() or path.stat().st_size > 500000):
            raise AdapterError("Missing or unsafe greeting.")
        with wave.open(str(path), "rb") as wav:
            channels, width, rate, count = wav.getparams()[:4]
            if (channels, width, rate) != (1, 2, 24000) or not 0 < count <= 240000:
                raise AdapterError("Expected up to 10 seconds of mono PCM16 at 24 kHz.")
            data = wav.readframes(count)
            if len(data) != count * 2:
                raise AdapterError("Truncated greeting.")
    except (EOFError, OSError, wave.Error, ValueError):
        raise AdapterError("Unreadable greeting.") from None
    return AudioUtterance((AudioFrame(data, rate),))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("tone", choices=TONES)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--play", action="store_true")
    mode.add_argument("--offline", action="store_true")
    args = parser.parse_args(argv)
    clip = greeting(args.tone)
    if args.offline:
        count, peak = verify_offline(clip)
        print(f"{args.tone}: {count} samples, peak {peak:.5f}, no playback")
    elif args.play:
        play(clip)
    else:
        print(f"{args.tone}: {len(clip.frames[0].samples)/48000:.3f} s, no playback")


if __name__ == "__main__":
    try:
        main()
    except AdapterError as exc:
        sys.exit(str(exc))
