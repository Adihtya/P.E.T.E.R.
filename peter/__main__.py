from .core import Assistant, basic_reply


def main() -> None:
    assistant = Assistant(lambda: input("You> "), basic_reply, print)
    try:
        while assistant.turn():
            pass
    except (EOFError, KeyboardInterrupt):
        print()


if __name__ == "__main__":
    main()
