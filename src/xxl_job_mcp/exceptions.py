"""Custom exceptions for XXL-Job MCP server."""

from typing import Any


class XXLJobError(Exception):
    """Base exception for all XXL-Job errors."""

    pass


class AuthenticationError(XXLJobError):
    """Authentication failed."""

    pass


class APIError(XXLJobError):
    """API call failed."""

    def __init__(self, code: int, message: str, details: dict[str, Any] | None = None) -> None:
        self.code = code
        self.message = message
        self.details = details or {}
        super().__init__(f"[{code}] {message}")


class ValidationError(XXLJobError):
    """Parameter validation failed."""

    pass


class ConnectionError(XXLJobError):
    """Connection to XXL-Job failed."""

    pass


class TimeoutError(XXLJobError):
    """Request timeout."""

    pass


class ConfirmationError(XXLJobError):
    """Confirmation token invalid or expired."""

    pass
