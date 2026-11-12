"""Tests for multi-tenant organization isolation."""

from __future__ import annotations

import tempfile
import unittest

from src.business import (
    Actor,
    AllocationService,
    InventoryService,
    OrganizationService,
    RegionService,
    UserService,
    ValidationError,
    build_summary,
)
from src.business.errors import AuthorizationError
from src.data_access import Database
from src.presentation.backend import CsvBackend


class MultiTenancyTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)

        self.database = Database(self._tmp.name)
        self.platform_admin = Actor(role="Admin", organization_id=1)
        self.organizations = OrganizationService(
            self.database.organizations, self.platform_admin
        )
        self.alpha = self.organizations.create(
            {"name": "Alpha Relief", "code": "ALPHA", "plan": "Enterprise"}
        )
        self.beta = self.organizations.create(
            {"name": "Beta Aid", "code": "BETA", "plan": "Standard"}
        )

    def services_for(self, organization_id, role="Admin", region=""):
        actor = Actor(role=role, region=region, organization_id=organization_id)
        inventory = InventoryService(self.database.resources, actor)
        regions = RegionService(self.database.regions, actor)
        allocations = AllocationService(
            self.database.allocations, inventory, regions, actor
        )
        return {
            "actor": actor,
            "inventory": inventory,
            "regions": regions,
            "allocations": allocations,
            "users": UserService(self.database.users, actor),
            "organizations": OrganizationService(
                self.database.organizations, actor
            ),
        }

    def seed_region(self, organization_id, name="North Valley"):
        return self.services_for(organization_id)["regions"].create(
            {"name": name}
        )

    # ------------------------------------------------------------------
    # Organization register
    # ------------------------------------------------------------------
    def test_admin_sees_all_organizations(self):
        rows = self.organizations.list()

        self.assertEqual([row["code"] for row in rows], ["ALPHA", "BETA"])

    def test_duplicate_organization_name_or_code_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.organizations.create({"name": "Alpha Relief", "code": "OTHER"})
        with self.assertRaises(ValidationError):
            self.organizations.create({"name": "Other", "code": "beta"})

    def test_current_organization_cannot_be_deleted(self):
        with self.assertRaises(ValidationError):
            self.organizations.delete(self.alpha["id"])

    # ------------------------------------------------------------------
    # Resource isolation
    # ------------------------------------------------------------------
    def test_resources_are_isolated_by_organization(self):
        alpha = self.services_for(self.alpha["id"])
        beta = self.services_for(self.beta["id"])
        alpha["inventory"].create(
            {"name": "Tent", "quantity": 50, "region": "North Valley"}
        )

        self.assertEqual(len(alpha["inventory"].list()), 1)
        self.assertEqual(beta["inventory"].list(), [])

    def test_same_resource_name_is_allowed_in_different_organizations(self):
        alpha = self.services_for(self.alpha["id"])
        beta = self.services_for(self.beta["id"])

        alpha["inventory"].create({"name": "Water", "quantity": 10})
        beta["inventory"].create({"name": "Water", "quantity": 20})

        self.assertEqual(alpha["inventory"].list()[0]["quantity"], 10)
        self.assertEqual(beta["inventory"].list()[0]["quantity"], 20)

    def test_cross_tenant_resource_access_is_blocked(self):
        alpha = self.services_for(self.alpha["id"])
        beta = self.services_for(self.beta["id"])
        resource = alpha["inventory"].create({"name": "Tent", "quantity": 50})

        with self.assertRaises(AuthorizationError):
            beta["inventory"].get(resource["id"])
        with self.assertRaises(AuthorizationError):
            beta["inventory"].update(resource["id"], {"quantity": 1})
        with self.assertRaises(AuthorizationError):
            beta["inventory"].delete(resource["id"])

    # ------------------------------------------------------------------
    # Region isolation
    # ------------------------------------------------------------------
    def test_regions_are_isolated_by_organization(self):
        alpha = self.services_for(self.alpha["id"])
        beta = self.services_for(self.beta["id"])
        self.seed_region(self.alpha["id"], "Alpha Camp")
        self.seed_region(self.beta["id"], "Beta Camp")

        self.assertEqual(
            [row["name"] for row in alpha["regions"].list()], ["Alpha Camp"]
        )
        self.assertEqual(
            [row["name"] for row in beta["regions"].list()], ["Beta Camp"]
        )

    # ------------------------------------------------------------------
    # Allocation isolation
    # ------------------------------------------------------------------
    def test_allocation_cannot_reference_another_tenants_resource(self):
        alpha = self.services_for(self.alpha["id"])
        beta = self.services_for(self.beta["id"])
        self.seed_region(self.alpha["id"], "Alpha Camp")
        self.seed_region(self.beta["id"], "Beta Camp")
        alpha["inventory"].create(
            {"name": "Tent", "quantity": 50, "region": "Alpha Camp"}
        )

        with self.assertRaises(ValidationError):
            beta["allocations"].create(
                {
                    "resource": "Tent",
                    "region": "Beta Camp",
                    "quantity": 1,
                    "date": "2026-10-16",
                }
            )

    def test_allocation_cannot_reference_another_tenants_region(self):
        alpha = self.services_for(self.alpha["id"])
        beta = self.services_for(self.beta["id"])
        self.seed_region(self.alpha["id"], "Alpha Camp")
        self.seed_region(self.beta["id"], "Beta Camp")
        beta["inventory"].create(
            {"name": "Tent", "quantity": 50, "region": "Beta Camp"}
        )

        with self.assertRaises(ValidationError):
            beta["allocations"].create(
                {
                    "resource": "Tent",
                    "region": "Alpha Camp",
                    "quantity": 1,
                    "date": "2026-10-16",
                }
            )

    def test_stock_is_tracked_per_organization(self):
        alpha = self.services_for(self.alpha["id"])
        beta = self.services_for(self.beta["id"])
        self.seed_region(self.alpha["id"], "Alpha Camp")
        self.seed_region(self.beta["id"], "Beta Camp")
        alpha["inventory"].create(
            {"name": "Water", "quantity": 100, "region": "Alpha Camp"}
        )
        beta["inventory"].create(
            {"name": "Water", "quantity": 100, "region": "Beta Camp"}
        )

        alpha["allocations"].create(
            {
                "resource": "Water",
                "region": "Alpha Camp",
                "quantity": 30,
                "date": "2026-10-16",
            }
        )

        self.assertEqual(alpha["inventory"].find_by_name("Water").quantity, 70)
        self.assertEqual(beta["inventory"].find_by_name("Water").quantity, 100)

    # ------------------------------------------------------------------
    # Users
    # ------------------------------------------------------------------
    def test_users_are_isolated_by_organization(self):
        alpha = self.services_for(self.alpha["id"])
        beta = self.services_for(self.beta["id"])
        alpha["users"].create({"name": "Alpha User", "username": "alpha_user"})
        beta["users"].create({"name": "Beta User", "username": "beta_user"})

        self.assertEqual(
            [row["username"] for row in alpha["users"].list()], ["alpha_user"]
        )
        self.assertEqual(
            [row["username"] for row in beta["users"].list()], ["beta_user"]
        )

    def test_usernames_are_unique_across_the_platform(self):
        alpha = self.services_for(self.alpha["id"])
        beta = self.services_for(self.beta["id"])
        alpha["users"].create({"name": "Same Person", "username": "shared"})

        with self.assertRaises(ValidationError):
            beta["users"].create({"name": "Other Person", "username": "shared"})

    # ------------------------------------------------------------------
    # Dashboard and coordinator scope
    # ------------------------------------------------------------------
    def test_dashboard_counts_are_per_organization(self):
        alpha = self.services_for(self.alpha["id"])
        self.seed_region(self.alpha["id"], "Alpha Camp")
        alpha["inventory"].create(
            {"name": "Tent", "quantity": 50, "region": "Alpha Camp"}
        )

        summary = build_summary(
            alpha["inventory"],
            alpha["regions"],
            alpha["allocations"],
            alpha["users"],
            alpha["organizations"],
        )

        self.assertEqual(summary["resources"], 1)
        self.assertEqual(summary["regions"], 1)
        self.assertEqual(summary["allocations"], 0)

    def test_coordinator_is_scoped_to_region_inside_their_tenant(self):
        alpha = self.services_for(self.alpha["id"])
        self.seed_region(self.alpha["id"], "Alpha Camp")
        alpha["inventory"].create(
            {"name": "Tent", "quantity": 50, "region": "Alpha Camp"}
        )

        coordinator = self.services_for(
            self.alpha["id"], role="Coordinator", region="Alpha Camp"
        )

        self.assertEqual(len(coordinator["inventory"].list()), 1)
        self.assertEqual(coordinator["inventory"].list()[0]["name"], "Tent")

    # ------------------------------------------------------------------
    # Backend tenant switching
    # ------------------------------------------------------------------
    def test_backend_switch_changes_the_visible_data(self):
        self.seed_region(self.alpha["id"], "Alpha Camp")
        self.services_for(self.alpha["id"])["inventory"].create(
            {"name": "Tent", "quantity": 50, "region": "Alpha Camp"}
        )

        backend = CsvBackend(self._tmp.name)
        self.assertEqual(len(backend.list_resources()), 1)

        backend.switch_organization(self.beta["id"])
        self.assertEqual(backend.list_resources(), [])
        self.assertEqual(backend.current_organization()["code"], "BETA")

        backend.switch_organization(self.alpha["id"])
        self.assertEqual(len(backend.list_resources()), 1)

    def test_non_admin_cannot_switch_organization(self):
        actor = Actor(role="Manager", organization_id=self.alpha["id"])
        backend = CsvBackend(self._tmp.name, actor=actor)

        with self.assertRaises(AuthorizationError):
            backend.switch_organization(self.beta["id"])


if __name__ == "__main__":
    unittest.main()
