"""One explicitly requested local microphone transcription. No execution."""
import argparse
import sys

from .cancellation import TurnToken
from .capture import capture
from .contracts import Transcript
from .errors import AdapterError, OperationCancelled
from .recognition import LocalRecognizer
from .resample import prepare_audio


def listen_once(seconds: int, language: str, *, consent: bool, token: TurnToken,
                interactive: bool = False, devanagari: bool = False,
                model: str = "base") -> Transcript:
    if consent is not True:
        raise AdapterError("Recording requires explicit consent.")
    token.checkpoint()
    recognizer = LocalRecognizer(language, token, devanagari=devanagari, model=model)
    source = capture(seconds, consent=True, token=token, interactive=interactive)
    try:
        audio = prepare_audio(source, token=token)
    except ValueError as exc:
        raise AdapterError("Unsupported capture format.") from exc
    result = recognizer.transcribe(audio)
    token.checkpoint()
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=("base", "small"), default="base")
    parser.add_argument("--language", choices=("auto", "en", "hi"), default="auto")
    parser.add_argument("--devanagari", action="store_true",
                        help="Experimental Hindi and English script hint")
    parser.add_argument("--limit", type=int, choices=range(1, 31), default=5, metavar="1-30")
    args = parser.parse_args()
    if not sys.stdin.isatty():
        sys.exit("Interactive terminal required.")
    try:
        if input("Transcript will appear in terminal history. Enter to record, q to quit: "):
            return
        print("Checking model. Wait for the recording prompt.", flush=True)
        result = listen_once(args.limit, args.language, consent=True,
                             token=TurnToken(), interactive=True, devanagari=args.devanagari,
                             model=args.model)
        print(result.text or "[No text returned]")
    except (AdapterError, OperationCancelled) as exc:
        sys.exit(str(exc) or "Cancelled.")
    except (KeyboardInterrupt, EOFError):
        sys.exit("Cancelled.")


if __name__ == "__main__":
    main()
