"""Business rules for organizations (tenants)."""

from __future__ import annotations

from ..models import Organization
from .errors import ValidationError
from .permissions import Actor, require


class OrganizationService:
    """Register companies that share the DRAIE platform.

    Rules enforced here:
    * only Admins may create, edit or delete organizations;
    * every role may read the organization directory (non-admins only see
      their own organization);
    * organization names and codes are unique (case-insensitive);
    * an Admin cannot delete the organization they are currently using.
    """

    entity = "organization"

    def __init__(self, store, actor: Actor | None = None):
        self.store = store
        self.actor = actor or Actor()

    # ------------------------------------------------------------------
    # Reading
    # ------------------------------------------------------------------
    def list(self) -> list[dict]:
        """Return the organizations visible to the actor.

        Admins (platform administrators) see every tenant; everyone else sees
        only the organization they belong to.
        """
        require(self.actor, self.entity, "read")
        records = self._records()
        if self.actor.role == "Admin":
            return [organization.to_row() for organization in records]
        return [
            organization.to_row()
            for organization in records
            if organization.id == self.actor.organization_id
        ]

    def get(self, organization_id) -> dict:
        require(self.actor, self.entity, "read")
        organization = self._find(organization_id)
        if self.actor.role != "Admin" and organization.id != self.actor.organization_id:
            raise ValidationError(
                f"Organization with id {organization_id} was not found."
            )
        return organization.to_row()

    def find_by_code(self, code: str) -> Organization | None:
        wanted = (code or "").strip().casefold()
        for organization in self._records():
            if organization.code.casefold() == wanted:
                return organization
        return None

    def find_by_name(self, name: str) -> Organization | None:
        wanted = (name or "").strip().casefold()
        for organization in self._records():
            if organization.name.casefold() == wanted:
                return organization
        return None

    def require_by_id(self, organization_id) -> Organization:
        return self._find(organization_id)

    # ------------------------------------------------------------------
    # Writing
    # ------------------------------------------------------------------
    def create(self, data: dict) -> dict:
        require(self.actor, self.entity, "create")
        organization = Organization.from_row(data)
        self._ensure_identity_free(organization)
        organization.id = self.store.next_id()
        self.store.insert(organization.to_row())
        return organization.to_row()

    def update(self, organization_id, data: dict) -> dict:
        require(self.actor, self.entity, "update")
        existing = self._find(organization_id)

        merged = {**existing.to_row(), **{k: v for k, v in data.items() if k != "id"}}
        organization = Organization.from_row(merged)
        organization.id = existing.id
        self._ensure_identity_free(organization, ignore_id=existing.id)

        rows = self.store.all()
        for index, row in enumerate(rows):
            if str(row.get("id")) == str(organization.id):
                rows[index] = organization.to_row()
        self.store.save(rows)
        return organization.to_row()

    def delete(self, organization_id) -> None:
        require(self.actor, self.entity, "delete")
        existing = self._find(organization_id)
        if str(existing.id) == str(self.actor.organization_id):
            raise ValidationError(
                "You cannot delete the organization you are currently using."
            )
        self.store.save(
            [row for row in self.store.all() if str(row.get("id")) != str(existing.id)]
        )

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------
    def _records(self) -> list[Organization]:
        return [Organization.from_row(row) for row in self.store.all()]

    def _find(self, organization_id) -> Organization:
        for organization in self._records():
            if str(organization.id) == str(organization_id):
                return organization
        raise ValidationError(
            f"Organization with id {organization_id} was not found."
        )

    def _ensure_identity_free(self, organization: Organization, ignore_id=None) -> None:
        for other in self._records():
            if ignore_id is not None and str(other.id) == str(ignore_id):
                continue
            if other.name.casefold() == organization.name.casefold():
                raise ValidationError(
                    f"An organization named {organization.name!r} already exists."
                )
            if other.code.casefold() == organization.code.casefold():
                raise ValidationError(
                    f"An organization with code {organization.code!r} already exists."
                )
