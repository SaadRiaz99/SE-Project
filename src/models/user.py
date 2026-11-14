"""System user and their role."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from .common import as_int, as_text, one_of, require_text

ROLES = ("Admin", "Manager", "Coordinator", "Viewer")
STATUSES = ("Active", "Inactive")


@dataclass
class User:
    """An account that can sign in to the application.

    ``region`` is only meaningful for coordinators: it is the region their
    work is limited to.
    """

    FIELDS: ClassVar[tuple[str, ...]] = (
        "id", "name", "username", "password_hash", "role", "region", "status",
        "organization_id",
    )

    id: int | None = None
    name: str = ""
    username: str = ""
    #: Password hash written by the web authentication layer.  It is never
    #: returned to a browser or the JSON API.
    password_hash: str = ""
    role: str = "Viewer"
    region: str = ""
    status: str = "Active"
    organization_id: int = 1

    def __post_init__(self):
        self.validate()

    def validate(self) -> "User":
        """Normalise every field and raise ``ValueError`` when one is wrong."""
        self.name = require_text(self.name, "Full name")
        self.username = require_text(self.username, "Username")
        self.role = one_of(self.role, "role", ROLES, default="Viewer")
        self.region = as_text(self.region, "region")
        self.status = one_of(self.status, "status", STATUSES, default="Active")
        self.organization_id = as_int(
            self.organization_id, "organization_id", default=1
        )
        if self.organization_id <= 0:
            raise ValueError("organization_id must be a positive number.")
        return self

    # ------------------------------------------------------------------
    # CSV row mapping
    # ------------------------------------------------------------------
    def to_row(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "username": self.username,
            "password_hash": self.password_hash,
            "role": self.role,
            "region": self.region,
            "status": self.status,
            "organization_id": self.organization_id,
        }

    @classmethod
    def from_row(cls, row: dict) -> "User":
        raw_id = row.get("id")
        record_id = None if raw_id in (None, "") else as_int(raw_id, "id")
        raw_org = row.get("organization_id")
        organization_id = 1 if raw_org in (None, "") else as_int(raw_org, "organization_id")
        return cls(
            id=record_id,
            name=row.get("name", ""),
            username=row.get("username", ""),
            password_hash=row.get("password_hash", ""),
            role=row.get("role", ""),
            region=row.get("region", ""),
            status=row.get("status", ""),
            organization_id=organization_id,
        )
