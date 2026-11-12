"""Business rules for regions."""

from __future__ import annotations

from ..models import Region
from .errors import ValidationError
<<<<<<< HEAD
from .permissions import Actor, ensure_tenant, in_tenant, require
=======
from .permissions import Actor, require
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac


class RegionService:
    """Create, read, update and delete regions.

    Rules enforced here:
    * only the allowed roles may act (see :mod:`business.permissions`);
<<<<<<< HEAD
    * every request is limited to the actor's organization;
    * region names are unique within an organization, because resources and
      allocations refer to regions by name;
=======
    * region names are unique, because resources and allocations refer to
      regions by name;
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
    * coordinators have read-only access to regions.
    """

    entity = "region"

    def __init__(self, store, actor: Actor | None = None):
        self.store = store
        self.actor = actor or Actor()

    # ------------------------------------------------------------------
    # Reading
    # ------------------------------------------------------------------
    def list(self) -> list[dict]:
<<<<<<< HEAD
        """Every region in the actor's organization."""
        require(self.actor, self.entity, "read")
        return [
            region.to_row()
            for region in self._records()
            if in_tenant(self.actor, region.organization_id)
        ]

    def get(self, region_id) -> dict:
        require(self.actor, self.entity, "read")
        region = self._find(region_id)
        ensure_tenant(self.actor, region.organization_id)
        return region.to_row()

    def find_by_name(self, name: str) -> Region | None:
        """Look a region up by its (per-organization unique) name."""
        wanted = (name or "").strip().casefold()
        for region in self._records():
            if not in_tenant(self.actor, region.organization_id):
                continue
=======
        """Every region (coordinators see all of them - they need the map)."""
        require(self.actor, self.entity, "read")
        return [region.to_row() for region in self._records()]

    def get(self, region_id) -> dict:
        require(self.actor, self.entity, "read")
        return self._find(region_id).to_row()

    def find_by_name(self, name: str) -> Region | None:
        """Look a region up by its (unique) name."""
        wanted = (name or "").strip().casefold()
        for region in self._records():
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
            if region.name.casefold() == wanted:
                return region
        return None

    def require_by_name(self, name: str) -> Region:
        """Same as :meth:`find_by_name` but raises when it does not exist."""
        region = self.find_by_name(name)
        if region is None:
            raise ValidationError(f"Unknown region: {name!r}.")
        return region

    # ------------------------------------------------------------------
    # Writing
    # ------------------------------------------------------------------
    def create(self, data: dict) -> dict:
        require(self.actor, self.entity, "create")
        region = Region.from_row(data)
<<<<<<< HEAD
        region.organization_id = self.actor.organization_id
        self._ensure_name_free(region.name, region.organization_id)
=======
        self._ensure_name_free(region.name)
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
        region.id = self.store.next_id()
        self.store.insert(region.to_row())
        return region.to_row()

    def update(self, region_id, data: dict) -> dict:
        require(self.actor, self.entity, "update")
        existing = self._find(region_id)
<<<<<<< HEAD
        ensure_tenant(self.actor, existing.organization_id)

        merged = {
            **existing.to_row(),
            **{k: v for k, v in data.items() if k not in ("id", "organization_id")},
        }
        region = Region.from_row(merged)
        region.id = existing.id
        region.organization_id = existing.organization_id
        if region.name.casefold() != existing.name.casefold():
            self._ensure_name_free(region.name, region.organization_id)
=======

        merged = {**existing.to_row(), **{k: v for k, v in data.items() if k != "id"}}
        region = Region.from_row(merged)
        region.id = existing.id
        if region.name.casefold() != existing.name.casefold():
            self._ensure_name_free(region.name)
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac

        rows = self.store.all()
        for index, row in enumerate(rows):
            if str(row.get("id")) == str(region.id):
                rows[index] = region.to_row()
        self.store.save(rows)
        return region.to_row()

    def delete(self, region_id) -> None:
        require(self.actor, self.entity, "delete")
        existing = self._find(region_id)
<<<<<<< HEAD
        ensure_tenant(self.actor, existing.organization_id)
=======
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
        self.store.save(
            [row for row in self.store.all() if str(row.get("id")) != str(existing.id)]
        )

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------
    def _records(self) -> list[Region]:
        return [Region.from_row(row) for row in self.store.all()]

    def _find(self, region_id) -> Region:
        for region in self._records():
            if str(region.id) == str(region_id):
                return region
        raise ValidationError(f"Region with id {region_id} was not found.")

<<<<<<< HEAD
    def _ensure_name_free(self, name: str, organization_id=None) -> None:
        wanted = (name or "").strip().casefold()
        tenant = organization_id or self.actor.organization_id
        for region in self._records():
            if str(region.organization_id) != str(tenant):
                continue
            if region.name.casefold() == wanted:
                raise ValidationError(
                    f"A region named {name!r} already exists in this organization."
                )
=======
    def _ensure_name_free(self, name: str) -> None:
        if self.find_by_name(name) is not None:
            raise ValidationError(f"A region named {name!r} already exists.")
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
