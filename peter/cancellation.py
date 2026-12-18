"""A fresh token per turn prevents old cancellation signals leaking forward."""
from threading import Event

from .errors import OperationCancelled


class TurnToken:
    def __init__(self) -> None:
        self._cancelled = Event()

    def cancel(self) -> None:
        self._cancelled.set()

    def checkpoint(self) -> None:
        if self._cancelled.is_set():
            raise OperationCancelled()
