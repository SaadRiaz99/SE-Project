"""FastAPI web edition of the Disaster Resource Allocator & Inventory Engine.

The package is split along the same lines as the rest of the project:

``config``         environment-driven settings
``security``       password hashing, credential checks and lockout
``backend``        the facade over the business services
``dependencies``   session, tenant and CSRF helpers
``routers.pages``  server-rendered HTML screens
``routers.api``    the ``/api/v1`` JSON API
``app``            the application factory
"""

from __future__ import annotations

__all__ = ["app", "create_app"]


def __getattr__(name: str):
    """Import the application factory lazily so submodules stay importable."""
    if name in {"app", "create_app"}:
        from . import app as application

        return getattr(application, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
