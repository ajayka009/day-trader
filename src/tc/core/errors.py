"""Domain errors (TECH-DESIGN 13). Core logic raises; only the engine loop, command handlers, and the API
layer catch."""

from __future__ import annotations


class TcError(Exception):
    """Base class of every domain error."""


class ConfigError(TcError):
    """Configuration is missing, malformed, or would widen a spec limit."""


class InvalidTimeError(TcError, ValueError):
    """A naive datetime or a time that cannot be placed on the session calendar."""


class CalendarError(TcError):
    """A date outside the calendar's range or a lookup that cannot be satisfied."""


class AuditChainError(TcError):
    """The audit hash chain is broken."""


class StorageError(TcError):
    """A blob-store path or file problem."""
