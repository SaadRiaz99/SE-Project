"""Console script behind the ``softwarre`` command.

Starts the DRAIE FastAPI application with Uvicorn.
"""

from __future__ import annotations


def main() -> None:
    """Run the DRAIE web server using the environment's configuration."""
    import uvicorn

    try:
        # Installed layout: the top-level packages sit on sys.path.
        from web.app import create_app
        from web.config import Settings
    except ImportError:
        # Running from the project root: imports go through ``src``.
        from src.web.app import create_app
        from src.web.config import Settings

    settings = Settings.from_env()
    uvicorn.run(
        create_app(settings),
        host=settings.host,
        port=settings.port,
    )


__all__ = ["main"]
