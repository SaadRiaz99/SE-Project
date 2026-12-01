"""Runtime configuration for the DRAIE web application.

Every setting can be supplied through an environment variable, which keeps
secrets out of the repository and makes the same code runnable locally, in a
container and in a hosted environment.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from ..data_access.database import DEFAULT_DATA_DIR

WEB_ROOT = Path(__file__).resolve().parent
TEMPLATES_DIR = WEB_ROOT / "templates"
STATIC_DIR = WEB_ROOT / "static"

#: Development-only fallback.  Always set ``DRAIE_SECRET_KEY`` in production.
DEV_SECRET_KEY = "draie-development-secret-change-me"


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    """Everything the web layer needs to know about its environment."""

    data_dir: Path = DEFAULT_DATA_DIR
    secret_key: str = DEV_SECRET_KEY
    session_max_age: int = 30 * 60
    https_only: bool = False
    default_password: str = "draie123"
    host: str = "127.0.0.1"
    port: int = 8000
    network_refresh_seconds: int = 3
    app_name: str = "DRAIE"
    version: str = "2.1.0"

    @property
    def is_development_secret(self) -> bool:
        return self.secret_key == DEV_SECRET_KEY

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            data_dir=Path(os.getenv("DRAIE_DATA_DIR", str(DEFAULT_DATA_DIR))),
            secret_key=os.getenv("DRAIE_SECRET_KEY", DEV_SECRET_KEY),
            session_max_age=int(os.getenv("DRAIE_SESSION_MAX_AGE", 30 * 60)),
            https_only=_env_bool("DRAIE_HTTPS_ONLY", False),
            default_password=os.getenv("DRAIE_DEFAULT_PASSWORD", "draie123"),
            host=os.getenv("DRAIE_HOST", "127.0.0.1"),
            port=int(os.getenv("DRAIE_PORT", "8000")),
            network_refresh_seconds=max(
                1, int(os.getenv("DRAIE_NETWORK_REFRESH", "3"))
            ),
        )
