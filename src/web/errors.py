"""Exceptions raised by the web layer."""

from __future__ import annotations


class NotAuthenticated(Exception):
    """No valid session exists for a protected page or API endpoint."""


class WebError(Exception):
    """A user-facing error that can be rendered as a page or JSON response."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class NotFound(WebError):
    def __init__(self, message: str = "The requested record was not found."):
        super().__init__(message, 404)
