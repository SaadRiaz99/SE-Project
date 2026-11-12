"""Business rules for inventory resources."""

from __future__ import annotations

from ..models import Resource
from .errors import ValidationError
<<<<<<< HEAD
from .permissions import (
    Actor,
    ensure_in_scope,
    ensure_tenant,
    in_scope,
    in_tenant,
    require,
)
=======
from .permissions import Actor, ensure_in_scope, in_scope, require
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac


class InventoryService:
    """Create, read, update and delete resources - and move their stock.

    Rules enforced here:
    * only the allowed roles may act (see :mod:`business.permissions`);
<<<<<<< HEAD
    * every request is limited to the actor's organization;
    * coordinators only see and touch resources in their own region;
    * resource names are unique within an organization, so allocations can
      refer to them by name;
=======
    * coordinators only see and touch resources in their own region;
    * resource names are unique, so allocations can refer to them by name;
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
    * ``status`` is always derived from the stock numbers.
    """

    entity = "resource"

    def __init__(self, store, actor: Actor | None = None):
        self.store = store
        self.actor = actor or Actor()

    # ------------------------------------------------------------------
    # Reading
    # ------------------------------------------------------------------
    def list(self) -> list[dict]:
        """Every resource the actor is allowed to see."""
        require(self.actor, self.entity, "read")
        return [
            resource.to_row()
            for resource in self._records()
<<<<<<< HEAD
            if in_tenant(self.actor, resource.organization_id)
            and in_scope(self.actor, resource.region)
=======
            if in_scope(self.actor, resource.region)
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
        ]

    def get(self, resource_id) -> dict:
        """One resource by id, or raise if it is missing / out of scope."""
        require(self.actor, self.entity, "read")
        resource = self._find(resource_id)
<<<<<<< HEAD
        ensure_tenant(self.actor, resource.organization_id)
=======
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
        ensure_in_scope(self.actor, resource.region)
        return resource.to_row()

    def find_by_name(self, name: str) -> Resource | None:
<<<<<<< HEAD
        """Look a resource up by its (per-organization unique) name."""
        wanted = (name or "").strip().casefold()
        for resource in self._records():
            if not in_tenant(self.actor, resource.organization_id):
                continue
=======
        """Look a resource up by its (unique) name."""
        wanted = (name or "").strip().casefold()
        for resource in self._records():
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
            if resource.name.casefold() == wanted:
                return resource
        return None

    # ------------------------------------------------------------------
    # Writing
    # ------------------------------------------------------------------
    def create(self, data: dict) -> dict:
        require(self.actor, self.entity, "create")
        resource = Resource.from_row(data)
<<<<<<< HEAD
        resource.organization_id = self.actor.organization_id
        ensure_in_scope(self.actor, resource.region, resource.organization_id)
        self._ensure_name_free(resource.name, resource.organization_id)
=======
        ensure_in_scope(self.actor, resource.region)
        self._ensure_name_free(resource.name)
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
        resource.id = self.store.next_id()
        self.store.insert(resource.to_row())
        return resource.to_row()

    def update(self, resource_id, data: dict) -> dict:
        require(self.actor, self.entity, "update")
        existing = self._find(resource_id)
<<<<<<< HEAD
        ensure_tenant(self.actor, existing.organization_id)
        ensure_in_scope(self.actor, existing.region)

        merged = {
            **existing.to_row(),
            **{k: v for k, v in data.items() if k not in ("id", "organization_id")},
        }
        resource = Resource.from_row(merged)
        resource.id = existing.id
        resource.organization_id = existing.organization_id
        ensure_in_scope(self.actor, resource.region, resource.organization_id)
        if resource.name.casefold() != existing.name.casefold():
            self._ensure_name_free(resource.name, resource.organization_id)
=======
        ensure_in_scope(self.actor, existing.region)

        merged = {**existing.to_row(), **{k: v for k, v in data.items() if k != "id"}}
        resource = Resource.from_row(merged)
        resource.id = existing.id
        ensure_in_scope(self.actor, resource.region)
        if resource.name.casefold() != existing.name.casefold():
            self._ensure_name_free(resource.name)
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac

        self._replace(resource)
        return resource.to_row()

    def delete(self, resource_id) -> None:
        require(self.actor, self.entity, "delete")
        existing = self._find(resource_id)
<<<<<<< HEAD
        ensure_tenant(self.actor, existing.organization_id)
=======
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
        ensure_in_scope(self.actor, existing.region)
        self._write_all(
            row for row in self.store.all() if str(row.get("id")) != str(existing.id)
        )

    # ------------------------------------------------------------------
    # Stock movements (used by the allocation service)
    # ------------------------------------------------------------------
    def reserve(self, resource_name: str, amount: int) -> None:
        """Take stock out because an allocation now holds it."""
        resource = self._require_by_name(resource_name)
        resource.use_stock(amount)
        self._replace(resource)

    def release(self, resource_name: str, amount: int) -> None:
        """Give stock back because an allocation was cancelled or removed."""
        resource = self._require_by_name(resource_name)
        resource.add_stock(amount)
        self._replace(resource)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------
    def _records(self) -> list[Resource]:
        return [Resource.from_row(row) for row in self.store.all()]

    def _find(self, resource_id) -> Resource:
        for resource in self._records():
            if str(resource.id) == str(resource_id):
                return resource
        raise ValidationError(f"Resource with id {resource_id} was not found.")

    def _require_by_name(self, name: str) -> Resource:
        resource = self.find_by_name(name)
        if resource is None:
            raise ValidationError(f"Unknown resource: {name!r}.")
        return resource

<<<<<<< HEAD
    def _ensure_name_free(self, name: str, organization_id=None) -> None:
        wanted = (name or "").strip().casefold()
        tenant = organization_id or self.actor.organization_id
        for resource in self._records():
            if str(resource.organization_id) != str(tenant):
                continue
            if resource.name.casefold() == wanted:
                raise ValidationError(
                    f"A resource named {name!r} already exists in this organization."
                )
=======
    def _ensure_name_free(self, name: str) -> None:
        if self.find_by_name(name) is not None:
            raise ValidationError(f"A resource named {name!r} already exists.")
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac

    def _replace(self, resource: Resource) -> None:
        rows = self.store.all()
        for index, row in enumerate(rows):
            if str(row.get("id")) == str(resource.id):
                rows[index] = resource.to_row()
                break
        else:
            rows.append(resource.to_row())
        self._write_all(rows)

    def _write_all(self, rows) -> None:
        self.store.save(list(rows))
