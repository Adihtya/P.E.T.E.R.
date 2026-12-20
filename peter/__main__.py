"""English terminal assistant. Use --voice --help for voice options."""
import argparse
import sys

from .assistant import Peter
from .local_chat import LocalChat
from .core import Assistant
from .errors import AdapterError, OperationCancelled


def main() -> None:
    if sys.argv[1:2] == ["--voice"]:
        from .voice_turn import main as voice
        try:
            voice(sys.argv[2:])
        except (AdapterError, OperationCancelled, OSError, ImportError, EOFError, KeyboardInterrupt):
            sys.exit("Voice session ended. Check local setup and any requested action.")
        return
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--apps", action="store_true", help="List verified application names")
    if parser.parse_args().apps:
        from .apps import identity, installed
        for path in sorted(installed(), key=lambda p: p.stem.casefold()):
            try:
                identity(path)
            except (AdapterError, OSError, ValueError):
                continue
            print(path.stem)
        return
    model = LocalChat()
    peter = Peter(generate=model)
    print("NED-10M • Experimental story continuation. Try: Once upon a time")
    assistant = Assistant(lambda: input("You> "), peter.answer, print)
    try:
        while assistant.turn():
            pass
    finally:
        model.close()


if __name__ == "__main__":
    main()
