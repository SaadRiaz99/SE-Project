"""Organization (tenant) that owns its own relief-operation data."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from .common import as_int, as_text, one_of, require_text

PLANS = ("Basic", "Standard", "Enterprise")
STATUSES = ("Active", "Inactive")


@dataclass
class Organization:
    """A company / relief organization using the multi-tenant platform.

    Every resource, region, allocation and user belongs to exactly one
    organization.  A user only ever sees the data of the organization they
    are signed in to.
    """

    FIELDS: ClassVar[tuple[str, ...]] = (
        "id", "name", "code", "contact", "plan", "status",
    )

    id: int | None = None
    name: str = ""
    code: str = ""
    contact: str = ""
    plan: str = "Standard"
    status: str = "Active"

    def __post_init__(self):
        self.validate()

    def validate(self) -> "Organization":
        """Normalise every field and raise ``ValueError`` when one is wrong."""
        self.name = require_text(self.name, "Organization name")
        self.code = require_text(self.code, "Organization code").upper()
        self.contact = as_text(self.contact, "contact")
        self.plan = one_of(self.plan, "plan", PLANS, default="Standard")
        self.status = one_of(self.status, "status", STATUSES, default="Active")
        return self

    @property
    def is_active(self) -> bool:
        return self.status == "Active"

    # ------------------------------------------------------------------
    # CSV row mapping
    # ------------------------------------------------------------------
    def to_row(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "contact": self.contact,
            "plan": self.plan,
            "status": self.status,
        }

    @classmethod
    def from_row(cls, row: dict) -> "Organization":
        raw_id = row.get("id")
        record_id = None if raw_id in (None, "") else as_int(raw_id, "id")
        return cls(
            id=record_id,
            name=row.get("name", ""),
            code=row.get("code", ""),
            contact=row.get("contact", ""),
            plan=row.get("plan", ""),
            status=row.get("status", ""),
        )
