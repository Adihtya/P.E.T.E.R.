"""One owner runs turns. Other threads may signal the current token."""
from collections.abc import Callable
from dataclasses import dataclass, field

from .cancellation import TurnToken
from .contracts import AssistantResponse, AudioUtterance, SpeechRecognizer
from .errors import AdapterError, OperationCancelled
from .state import AssistantState as S, StateMachine


@dataclass
class Assistant:
    listen: Callable[[], str | AudioUtterance]
    respond: Callable[[str], str | AssistantResponse]
    speak: Callable[[str], None]
    recognizer: SpeechRecognizer | None = None
    report_error: Callable[[str], None] = print
    stream_reply: Callable[[str, TurnToken], None] | None = None
    _machine: StateMachine = field(default_factory=StateMachine, init=False)
    _token: TurnToken | None = field(default=None, init=False)

    @property
    def state(self) -> S:
        return self._machine.state

    def cancel(self) -> None:
        token = self._token
        if token is not None:
            token.cancel()

    def _process(self, token: TurnToken) -> bool:
        source = self.listen()
        token.checkpoint()
        if isinstance(source, str):
            text = source.strip()
            if text.casefold() == "/quit":
                return False
        else:
            self._machine.transition(S.TRANSCRIBING)
            if self.recognizer is None:
                raise AdapterError("Missing recognizer")
            text = self.recognizer.transcribe(source).text.strip()
            token.checkpoint()
        if text:
            self._machine.transition(S.THINKING)
            reply = self.respond(text)
            token.checkpoint()
            if isinstance(reply, str):
                reply = AssistantResponse(reply)
            if reply.should_speak:
                self._machine.transition(S.SPEAKING)
                token.checkpoint()
                if self.stream_reply is None:
                    self.speak(reply.text)
                else:
                    self.stream_reply(reply.text, token)
                token.checkpoint()
        return True

    def turn(self) -> bool:
        """Return False on terminal quit. Recover only known adapter failures."""
        self._machine.transition(S.LISTENING)
        self._token = token = TurnToken()
        running = True
        try:
            running = self._process(token)
        except OperationCancelled:
            self._machine.transition(S.CANCELLING)
        except AdapterError:
            self._machine.transition(S.ERROR)
            self.report_error("Could not complete this turn. Please try again.")
        except (EOFError, KeyboardInterrupt):
            self._machine.transition(S.CANCELLING)
            running = False
        except Exception:
            self._machine.transition(S.ERROR)
            raise
        finally:
            self._token = None
            self._machine.transition(S.IDLE)
        if not running:
            self._machine.transition(S.STOPPED)
        return running


def basic_reply(text: str) -> str:
    if text.casefold() in {"hello", "hi", "namaste", "नमस्ते"}:
        return "Hello, Aditya!"
    return "I can only respond to greetings so far."
