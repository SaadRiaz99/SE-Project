"""First-run data preparation for the web edition."""

from __future__ import annotations

from ..business import Actor
from ..data_access import Database
from .backend import CsvBackend
from .config import Settings
from .security import create_user_row, ensure_password_hashes


def seed(settings: Settings) -> None:
    """Make sure the application always has a tenant and an Administrator."""
    settings.data_dir.mkdir(parents=True, exist_ok=True)

    # CsvBackend creates a Default Organization when the tenant table is empty.
    CsvBackend(settings.data_dir, actor=Actor(role="Admin", organization_id=1))

    database = Database(settings.data_dir)
    ensure_password_hashes(settings.data_dir, settings.default_password)

    if database.users.all():
        return

    organizations = database.organizations.all()
    organization_id = int(organizations[0]["id"]) if organizations else 1
    create_user_row(
        settings.data_dir,
        name="Platform Administrator",
        username="admin",
        password=settings.default_password,
        role="Admin",
        organization_id=organization_id,
    )
