"""Geographic region that receives relief resources."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from .common import as_int, as_text, one_of, require_text

RISK_LEVELS = ("Low", "Medium", "High", "Critical")


@dataclass
class Region:
    """An area served by the relief operation."""

    FIELDS: ClassVar[tuple[str, ...]] = (
        "id", "name", "district", "coordinator", "population", "risk_level",
<<<<<<< HEAD
        "organization_id",
=======
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
    )

    id: int | None = None
    name: str = ""
    district: str = ""
    coordinator: str = ""
    population: int = 0
    risk_level: str = "Low"
<<<<<<< HEAD
    organization_id: int = 1
=======
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac

    def __post_init__(self):
        self.validate()

    def validate(self) -> "Region":
        """Normalise every field and raise ``ValueError`` when one is wrong."""
        self.name = require_text(self.name, "Region name")
        self.district = as_text(self.district, "district")
        self.coordinator = as_text(self.coordinator, "coordinator")
        self.population = as_int(self.population, "population", default=0)
        self.risk_level = one_of(self.risk_level, "risk_level", RISK_LEVELS, default="Low")
<<<<<<< HEAD
        self.organization_id = as_int(
            self.organization_id, "organization_id", default=1
        )

        if self.population < 0:
            raise ValueError("population cannot be negative.")
        if self.organization_id <= 0:
            raise ValueError("organization_id must be a positive number.")
=======

        if self.population < 0:
            raise ValueError("population cannot be negative.")
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
        return self

    # ------------------------------------------------------------------
    # CSV row mapping
    # ------------------------------------------------------------------
    def to_row(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "district": self.district,
            "coordinator": self.coordinator,
            "population": self.population,
            "risk_level": self.risk_level,
<<<<<<< HEAD
            "organization_id": self.organization_id,
=======
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
        }

    @classmethod
    def from_row(cls, row: dict) -> "Region":
        raw_id = row.get("id")
        record_id = None if raw_id in (None, "") else as_int(raw_id, "id")
<<<<<<< HEAD
        raw_org = row.get("organization_id")
        organization_id = 1 if raw_org in (None, "") else as_int(raw_org, "organization_id")
=======
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
        return cls(
            id=record_id,
            name=row.get("name", ""),
            district=row.get("district", ""),
            coordinator=row.get("coordinator", ""),
            population=row.get("population", 0),
            risk_level=row.get("risk_level", ""),
<<<<<<< HEAD
            organization_id=organization_id,
=======
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
        )
