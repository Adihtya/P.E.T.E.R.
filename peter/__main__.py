"""English terminal assistant. Use --voice --help for voice options."""
import argparse
import sys

from .assistant import Peter
from .local_chat import LocalChat
from .contracts import AssistantResponse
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
    chunks: list[str] = []

    def emit(part: str) -> None:
        chunks.append(part)
        print(part, end="", flush=True)

    peter = Peter(generate=LocalChat(emit))

    def respond(question: str) -> AssistantResponse:
        chunks.clear()
        reply = peter.answer(question)
        if chunks:
            print()
        return AssistantResponse(reply, should_speak=not chunks or "".join(chunks).strip() != reply)

    assistant = Assistant(lambda: input("You> "), respond, print)
    while assistant.turn():
        pass


if __name__ == "__main__":
    main()
