"""Backward-compatible import for the application backend.

The presentation layer is now the FastAPI web application in :mod:`src.web`.
Older tests and scripts imported ``CsvBackend`` from this module, so it stays
as a thin re-export of the canonical implementation.
"""

from __future__ import annotations

from ..web.backend import Backend, CsvBackend, get_backend, public_user

__all__ = ["Backend", "CsvBackend", "get_backend", "public_user"]
