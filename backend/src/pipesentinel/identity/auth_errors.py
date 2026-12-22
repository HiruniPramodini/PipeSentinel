"""Sanitized failures for human authentication."""


class AuthenticationError(Exception):
    """An authentication credential is absent, malformed, or invalid."""

    def __init__(self, code: str = "authentication_failed") -> None:
        super().__init__(code)
        self.code = code


class AuthenticationUnavailable(Exception):
    """A trusted identity provider key could not be obtained safely."""


__all__ = ["AuthenticationError", "AuthenticationUnavailable"]
