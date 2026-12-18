"""Single-owner lifecycle. Execution states are reserved until policy exists."""
from enum import Enum, auto

from .errors import InvalidStateError


class AssistantState(Enum):
    IDLE = auto()
    LISTENING = auto()
    TRANSCRIBING = auto()
    THINKING = auto()
    CONFIRMING = auto()
    EXECUTING = auto()
    SPEAKING = auto()
    CANCELLING = auto()
    ERROR = auto()
    STOPPED = auto()


S = AssistantState
_NEXT = {
    S.IDLE: (S.LISTENING, S.STOPPED),
    S.LISTENING: (S.TRANSCRIBING, S.THINKING, S.IDLE),
    S.TRANSCRIBING: (S.THINKING, S.IDLE),
    S.THINKING: (S.SPEAKING, S.IDLE),
    S.SPEAKING: (S.IDLE,),
    S.CANCELLING: (S.IDLE, S.STOPPED, S.ERROR),
    S.ERROR: (S.IDLE, S.STOPPED),
    S.STOPPED: (),
}
_ACTIVE = (S.LISTENING, S.TRANSCRIBING, S.THINKING, S.SPEAKING)


class StateMachine:
    def __init__(self) -> None:
        self._state = S.IDLE

    @property
    def state(self) -> AssistantState:
        return self._state

    def transition(self, target: AssistantState) -> None:
        recovery = self.state in _ACTIVE and target in (S.CANCELLING, S.ERROR)
        if not recovery and target not in _NEXT[self.state]:
            raise InvalidStateError(f"Cannot transition from {self.state} to {target}")
        self._state = target
