class PeterError(Exception):
    """Base for assistant-specific failures."""


class InvalidStateError(PeterError):
    """A transition violates the turn lifecycle."""
