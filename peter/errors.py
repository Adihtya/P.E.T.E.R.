class PeterError(Exception):
    """Base for assistant-specific failures."""


class InvalidStateError(PeterError):
    """A transition violates the turn lifecycle."""


class OperationCancelled(PeterError):
    """Expected control flow when the current turn is cancelled."""


class AdapterError(PeterError):
    """Recoverable component failure. Do not display raw exception details."""
