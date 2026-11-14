"""Application facade shared by the HTML pages and the JSON API.

The web layer never talks to CSV files directly.  It asks :class:`CsvBackend`
for the records it needs, and the backend wires those calls to the business
services, which in turn enforce validation, permissions and tenant isolation.

Keeping the facade thin means both presentation styles - server-rendered
Jinja pages and the ``/api/v1`` JSON API - exercise exactly the same rules.
"""

from __future__ import annotations

from dataclasses import replace

from ..business import (
    Actor,
    AllocationService,
    InventoryService,
    OrganizationService,
    RegionService,
    UserService,
    build_network_overview,
    build_summary,
)
from ..business.errors import AuthorizationError, ValidationError
from ..data_access import Database
from .security import hash_password

#: Columns that must never leave the server.
_SECRET_USER_FIELDS = ("password_hash",)


def public_user(row: dict) -> dict:
    """Return a user row without credential material."""
    return {key: value for key, value in row.items() if key not in _SECRET_USER_FIELDS}


class Backend:
    """Abstract gateway between the presentation and business layers."""

    # ------------------------------------------------------------------
    # Organizations (tenants)
    # ------------------------------------------------------------------
    def list_organizations(self) -> list[dict]:
        """Return the organizations the current actor may see."""
        raise _todo("Backend.list_organizations()")

    def add_organization(self, data: dict) -> dict:
        raise _todo("Backend.add_organization()")

    def update_organization(self, organization_id, data: dict) -> dict:
        raise _todo("Backend.update_organization()")

    def delete_organization(self, organization_id) -> None:
        raise _todo("Backend.delete_organization()")

    def get_organization(self, organization_id) -> dict:
        raise _todo("Backend.get_organization()")

    def current_organization(self) -> dict:
        raise _todo("Backend.current_organization()")

    def switch_organization(self, organization_id) -> dict:
        raise _todo("Backend.switch_organization()")

    def register_organization(self, data: dict) -> dict:
        """Create a new tenant plus its first Manager account."""
        raise _todo("Backend.register_organization()")

    # ------------------------------------------------------------------
    # Dashboard
    # ------------------------------------------------------------------
    def get_summary(self) -> dict:
        raise _todo("Backend.get_summary()")

    def network_overview(self) -> dict:
        raise _todo("Backend.network_overview()")

    # ------------------------------------------------------------------
    # Inventory (resources)
    # ------------------------------------------------------------------
    def list_resources(self) -> list[dict]:
        raise _todo("Backend.list_resources()")

    def get_resource(self, resource_id) -> dict:
        raise _todo("Backend.get_resource()")

    def add_resource(self, data: dict) -> dict:
        raise _todo("Backend.add_resource()")

    def update_resource(self, resource_id, data: dict) -> dict:
        raise _todo("Backend.update_resource()")

    def delete_resource(self, resource_id) -> None:
        raise _todo("Backend.delete_resource()")

    # ------------------------------------------------------------------
    # Regions
    # ------------------------------------------------------------------
    def list_regions(self) -> list[dict]:
        raise _todo("Backend.list_regions()")

    def get_region(self, region_id) -> dict:
        raise _todo("Backend.get_region()")

    def add_region(self, data: dict) -> dict:
        raise _todo("Backend.add_region()")

    def update_region(self, region_id, data: dict) -> dict:
        raise _todo("Backend.update_region()")

    def delete_region(self, region_id) -> None:
        raise _todo("Backend.delete_region()")

    # ------------------------------------------------------------------
    # Allocations
    # ------------------------------------------------------------------
    def list_allocations(self) -> list[dict]:
        raise _todo("Backend.list_allocations()")

    def get_allocation(self, allocation_id) -> dict:
        raise _todo("Backend.get_allocation()")

    def add_allocation(self, data: dict) -> dict:
        raise _todo("Backend.add_allocation()")

    def update_allocation(self, allocation_id, data: dict) -> dict:
        raise _todo("Backend.update_allocation()")

    def delete_allocation(self, allocation_id) -> None:
        raise _todo("Backend.delete_allocation()")

    # ------------------------------------------------------------------
    # Users & roles
    # ------------------------------------------------------------------
    def list_users(self) -> list[dict]:
        raise _todo("Backend.list_users()")

    def get_user(self, user_id) -> dict:
        raise _todo("Backend.get_user()")

    def add_user(self, data: dict) -> dict:
        raise _todo("Backend.add_user()")

    def update_user(self, user_id, data: dict) -> dict:
        raise _todo("Backend.update_user()")

    def delete_user(self, user_id) -> None:
        raise _todo("Backend.delete_user()")


class CsvBackend(Backend):
    """CSV tables in ``data/`` wired to the business services.

    ``actor`` decides which role and organization the request acts as.  All
    five tables are scoped by ``organization_id`` and
    :meth:`switch_organization` rebuilds the services for another tenant.
    """

    def __init__(self, data_dir=None, actor: Actor | None = None,
                 organization_id=None):
        self.database = Database(data_dir)
        base_actor = actor or Actor(role="Admin")
        requested_org = (
            organization_id
            if organization_id is not None
            else base_actor.organization_id
        )

        # Bootstrap the tenant register on a fresh installation.
        bootstrap = OrganizationService(self.database.organizations, base_actor)
        if not self.database.organizations.all():
            bootstrap.create(
                {
                    "name": "Default Organization",
                    "code": "DEFAULT",
                    "contact": "",
                    "plan": "Standard",
                    "status": "Active",
                }
            )

        rows = self.database.organizations.all()
        if not any(str(row.get("id")) == str(requested_org) for row in rows):
            requested_org = int(rows[0]["id"])

        self.actor = replace(base_actor, organization_id=int(requested_org))
        self._rebuild_services()

    def _rebuild_services(self) -> None:
        """Recreate every service for the actor's current organization."""
        self.organizations = OrganizationService(
            self.database.organizations, self.actor
        )
        self.inventory = InventoryService(self.database.resources, self.actor)
        self.regions = RegionService(self.database.regions, self.actor)
        self.allocations = AllocationService(
            self.database.allocations, self.inventory, self.regions, self.actor
        )
        self.users = UserService(self.database.users, self.actor)

    # ------------------------------------------------------------------
    # Organizations (tenants)
    # ------------------------------------------------------------------
    def list_organizations(self) -> list[dict]:
        return self.organizations.list()

    def get_organization(self, organization_id) -> dict:
        return self.organizations.get(organization_id)

    def add_organization(self, data: dict) -> dict:
        return self.organizations.create(data)

    def update_organization(self, organization_id, data: dict) -> dict:
        return self.organizations.update(organization_id, data)

    def delete_organization(self, organization_id) -> None:
        self.organizations.delete(organization_id)

    def current_organization(self) -> dict:
        return self.organizations.get(self.actor.organization_id)

    def switch_organization(self, organization_id) -> dict:
        if self.actor.role != "Admin":
            raise AuthorizationError(
                "Only an Admin can switch to another organization."
            )
        organization = self.organizations.require_by_id(organization_id)
        if not organization.is_active:
            raise ValidationError("That organization is inactive.")
        self.actor = replace(
            self.actor, organization_id=int(organization.id)
        )
        self._rebuild_services()
        return organization.to_row()

    def register_organization(self, data: dict) -> dict:
        """Create a new organization and its first Manager in one operation.

        Registration happens before anyone is signed in, so the work is done
        with a platform-admin actor.  The organization is rolled back if the
        Manager account cannot be created, which keeps the tenant register
        free of half-registered organizations.
        """
        name = str(data.get("name") or "").strip()
        code = str(data.get("code") or "").strip().upper()
        contact = str(data.get("contact") or "").strip()
        plan = str(data.get("plan") or "Standard").strip() or "Standard"
        manager_name = str(data.get("manager_name") or "").strip()
        username = str(data.get("username") or "").strip()
        password = str(data.get("password") or "")

        if len(password) < 8:
            raise ValidationError(
                "The manager password must be at least 8 characters long."
            )

        platform_admin = Actor(role="Admin", organization_id=0)
        organizations = OrganizationService(
            self.database.organizations, platform_admin
        )
        users = UserService(self.database.users, platform_admin)
        if users.username_taken(username):
            raise ValidationError(f"The username {username!r} is already taken.")

        organization = organizations.create(
            {
                "name": name,
                "code": code,
                "contact": contact,
                "plan": plan,
                "status": "Active",
            }
        )

        try:
            manager = UserService(
                self.database.users,
                replace(platform_admin, organization_id=int(organization["id"])),
            ).create(
                {
                    "name": manager_name or f"{organization['name']} Manager",
                    "username": username,
                    "password_hash": hash_password(password),
                    "role": "Manager",
                    "region": "",
                    "status": "Active",
                    "organization_id": organization["id"],
                }
            )
        except Exception:
            organizations.delete(organization["id"])
            raise

        return {
            "organization": organization,
            "user": public_user(manager),
        }

    # ------------------------------------------------------------------
    # Dashboard
    # ------------------------------------------------------------------
    def get_summary(self) -> dict:
        return build_summary(
            self.inventory,
            self.regions,
            self.allocations,
            self.users,
            self.organizations,
        )

    def network_overview(self) -> dict:
        """Aggregate every tenant into one read-only command-centre view.

        The caller must be a platform Admin.  Each organization is loaded
        through its own services and actor, so tenant isolation (and the
        region rules for coordinators) is still enforced while the numbers
        are gathered.
        """
        if self.actor.role != "Admin":
            raise AuthorizationError(
                "Only an Admin can open the network command centre."
            )

        snapshots = []
        for organization in self.organizations.list():
            organization_id = int(organization["id"])
            actor = replace(self.actor, organization_id=organization_id)
            inventory = InventoryService(self.database.resources, actor)
            regions = RegionService(self.database.regions, actor)
            allocations = AllocationService(
                self.database.allocations, inventory, regions, actor
            )
            snapshots.append(
                {
                    "organization": organization,
                    "resources": inventory.list(),
                    "regions": regions.list(),
                    "allocations": allocations.list(),
                }
            )
        return build_network_overview(snapshots)

    # ------------------------------------------------------------------
    # Inventory (resources)
    # ------------------------------------------------------------------
    def list_resources(self) -> list[dict]:
        return self.inventory.list()

    def get_resource(self, resource_id) -> dict:
        return self.inventory.get(resource_id)

    def add_resource(self, data: dict) -> dict:
        return self.inventory.create(data)

    def update_resource(self, resource_id, data: dict) -> dict:
        return self.inventory.update(resource_id, data)

    def delete_resource(self, resource_id) -> None:
        self.inventory.delete(resource_id)

    # ------------------------------------------------------------------
    # Regions
    # ------------------------------------------------------------------
    def list_regions(self) -> list[dict]:
        return self.regions.list()

    def get_region(self, region_id) -> dict:
        return self.regions.get(region_id)

    def add_region(self, data: dict) -> dict:
        return self.regions.create(data)

    def update_region(self, region_id, data: dict) -> dict:
        return self.regions.update(region_id, data)

    def delete_region(self, region_id) -> None:
        self.regions.delete(region_id)

    # ------------------------------------------------------------------
    # Allocations
    # ------------------------------------------------------------------
    def list_allocations(self) -> list[dict]:
        return self.allocations.list()

    def get_allocation(self, allocation_id) -> dict:
        return self.allocations.get(allocation_id)

    def add_allocation(self, data: dict) -> dict:
        return self.allocations.create(data)

    def update_allocation(self, allocation_id, data: dict) -> dict:
        return self.allocations.update(allocation_id, data)

    def delete_allocation(self, allocation_id) -> None:
        self.allocations.delete(allocation_id)

    # ------------------------------------------------------------------
    # Users & roles
    # ------------------------------------------------------------------
    def list_users(self) -> list[dict]:
        return [public_user(row) for row in self.users.list()]

    def get_user(self, user_id) -> dict:
        return public_user(self.users.get(user_id))

    def add_user(self, data: dict) -> dict:
        return public_user(self.users.create(data))

    def update_user(self, user_id, data: dict) -> dict:
        return public_user(self.users.update(user_id, data))

    def delete_user(self, user_id) -> None:
        self.users.delete(user_id)


def _todo(what: str) -> NotImplementedError:
    return NotImplementedError(
        f"{what} is not implemented yet.\n\n"
        "Implement it in your Backend subclass and return it from "
        "src.web.backend.get_backend()."
    )


def get_backend() -> Backend:
    """Return the default backend used outside a web request (tests, scripts)."""
    return CsvBackend()
