"""One interactive press-to-start, press-to-finish recording."""
import argparse
import sys

from .cancellation import TurnToken
from .capture import capture
from .errors import AdapterError, OperationCancelled
from .playback import play
from .resample import prepare_audio


def talk(seconds: int, *, replay: bool, token: TurnToken) -> None:
    token.checkpoint()
    if not sys.stdin.isatty():
        raise AdapterError("Run this command in an interactive terminal.")
    mode = "Replay on default output." if replay else "No replay."
    if input(f"{mode} Enter to record up to {seconds}s, q to quit: ") != "":
        return
    print("Preparing microphone. Wait for the recording prompt.", flush=True)
    source = capture(seconds, consent=True, interactive=True, token=token)
    audio = prepare_audio(source, token=token)
    token.checkpoint()
    duration = len(source.samples) / (source.sample_rate * source.sample_width)
    print(f"Captured {duration:.3f}s at {source.sample_rate} Hz. "
          f"Prepared {len(audio.frames)} frames at 16000 Hz.", flush=True)
    if replay:
        play(audio, token)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--play", action="store_true", help="Replay once after recording")
    parser.add_argument("--limit", type=int, default=30, choices=range(1, 31), metavar="1-30")
    args = parser.parse_args()
    try:
        talk(args.limit, replay=args.play, token=TurnToken())
    except (KeyboardInterrupt, EOFError, OperationCancelled):
        sys.exit("Cancelled.")
    except AdapterError as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
