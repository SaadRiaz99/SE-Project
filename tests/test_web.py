"""Tests for the FastAPI web edition: pages, sessions, RBAC and the JSON API."""

from __future__ import annotations

import pathlib
import re
import tempfile
import unittest
from html import unescape

from fastapi.testclient import TestClient

from src.web.app import create_app
from src.web import audit
from src.web.backend import CsvBackend
from src.web.config import Settings
from src.web.security import create_user_row

from src.business import Actor

PASSWORD = "draie123"
CSRF_RE = re.compile(r'name="csrf_token" value="([^"]+)"')


class WebTestCase(unittest.TestCase):
    """Shared fixture: a temporary database with two tenants and four roles."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.data_dir = pathlib.Path(self._tmp.name)

        settings = Settings(
            data_dir=self.data_dir,
            secret_key="test-secret-key",
            default_password=PASSWORD,
            https_only=False,
        )
        self.app = create_app(settings)
        self.client = TestClient(self.app)
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)

        # The lifespan seeded a Default Organization plus the admin and
        # manager accounts.
        admin = CsvBackend(self.data_dir)
        self.alpha = admin.current_organization()
        self.beta = admin.add_organization(
            {
                "name": "Hope Foundation",
                "code": "HOPE",
                "contact": "hope@example.org",
                "plan": "Standard",
                "status": "Active",
            }
        )

        create_user_row(
            self.data_dir,
            name="Alpha Viewer",
            username="viewer",
            password=PASSWORD,
            role="Viewer",
            organization_id=self.alpha["id"],
        )
        create_user_row(
            self.data_dir,
            name="Beta Admin",
            username="beta_admin",
            password=PASSWORD,
            role="Admin",
            organization_id=self.beta["id"],
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def page_csrf(self, path: str = "/login") -> str:
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, response.text)
        match = CSRF_RE.search(response.text)
        self.assertIsNotNone(match, "no CSRF token on the page")
        return unescape(match.group(1))

    def login(self, username: str = "admin", password: str = PASSWORD) -> None:
        self.client.cookies.clear()
        token = self.page_csrf("/login")
        response = self.client.post(
            "/login",
            data={
                "username": username,
                "password": password,
                "csrf_token": token,
                "next": "/dashboard",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303, response.text)

    def api_login(self, username: str = "admin") -> str:
        self.client.cookies.clear()
        response = self.client.post(
            "/api/v1/auth/login",
            json={"username": username, "password": PASSWORD},
        )
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()["csrf_token"]

    def api(self, method: str, url: str, token: str | None = None, **kwargs):
        headers = kwargs.pop("headers", {})
        if token:
            headers["X-CSRF-Token"] = token
        return self.client.request(method, url, headers=headers, **kwargs)


class AuthenticationTests(WebTestCase):
    def test_protected_page_redirects_to_login(self):
        response = self.client.get("/dashboard", follow_redirects=False)

        self.assertEqual(response.status_code, 303)
        self.assertTrue(response.headers["location"].startswith("/login"))

    def test_login_page_renders(self):
        response = self.client.get("/login")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Sign in", response.text)
        self.assertIn("Register your organization", response.text)

    def test_login_with_valid_credentials(self):
        self.login()

        dashboard = self.client.get("/dashboard")
        self.assertEqual(dashboard.status_code, 200)
        self.assertIn("Operations Dashboard", dashboard.text)
        self.assertIn("Platform Administrator", dashboard.text)

    def test_login_with_wrong_password_is_rejected(self):
        token = self.page_csrf("/login")
        response = self.client.post(
            "/login",
            data={"username": "admin", "password": "nope", "csrf_token": token},
        )

        self.assertEqual(response.status_code, 401)
        self.assertIn("Invalid username or password", response.text)

    def test_login_requires_csrf_token(self):
        response = self.client.post(
            "/login", data={"username": "admin", "password": PASSWORD}
        )

        self.assertEqual(response.status_code, 400)

    def test_account_locks_after_repeated_failures(self):
        token = self.page_csrf("/login")
        for _ in range(5):
            self.client.post(
                "/login",
                data={"username": "admin", "password": "wrong", "csrf_token": token},
            )

        response = self.client.post(
            "/login",
            data={"username": "admin", "password": PASSWORD, "csrf_token": token},
        )
        self.assertEqual(response.status_code, 401)
        self.assertIn("temporarily locked", response.text)

    def test_logout_clears_the_session(self):
        self.login()
        token = self.page_csrf("/dashboard")

        response = self.client.post(
            "/logout", data={"csrf_token": token}, follow_redirects=False
        )

        self.assertEqual(response.status_code, 303)
        self.assertEqual(self.client.get("/dashboard", follow_redirects=False).status_code, 303)


class RegistrationTests(WebTestCase):
    """Public sign-up: an organization plus its first Manager account."""

    def registration_data(self, **overrides) -> dict:
        data = {
            "name": "New Relief Trust",
            "code": "NEW-01",
            "contact": "hello@newrelief.org",
            "plan": "Standard",
            "manager_name": "New Manager",
            "username": "newmanager",
            "password": "secret123",
            "confirm_password": "secret123",
        }
        data.update(overrides)
        return data

    def register(self, **overrides):
        token = self.page_csrf("/register")
        return self.client.post(
            "/register",
            data={"csrf_token": token, **self.registration_data(**overrides)},
            follow_redirects=False,
        )

    def test_registration_page_renders(self):
        response = self.client.get("/register")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Register your organization", response.text)
        self.assertIn("Manager account", response.text)

    def test_registration_creates_organization_and_manager(self):
        response = self.register()

        self.assertEqual(response.status_code, 303, response.text)
        self.assertEqual(response.headers["location"], "/login?registered=1")

        organizations = CsvBackend(self.data_dir).list_organizations()
        created = next(row for row in organizations if row["code"] == "NEW-01")
        self.assertEqual(created["name"], "New Relief Trust")
        self.assertEqual(created["status"], "Active")

        users = CsvBackend(
            self.data_dir,
            actor=Actor(role="Admin", organization_id=created["id"]),
            organization_id=created["id"],
        ).list_users()
        manager = next(row for row in users if row["username"] == "newmanager")
        self.assertEqual(manager["role"], "Manager")
        self.assertEqual(manager["organization_id"], created["id"])
        self.assertNotIn("password_hash", manager)

        # The new manager can sign in straight away.
        self.login("newmanager", "secret123")
        self.assertIn("New Manager", self.client.get("/dashboard").text)

    def test_registered_manager_only_sees_their_own_organization(self):
        self.register()
        created = next(
            row
            for row in CsvBackend(self.data_dir).list_organizations()
            if row["code"] == "NEW-01"
        )

        organizations = CsvBackend(
            self.data_dir,
            actor=Actor(role="Manager", organization_id=created["id"]),
        ).list_organizations()

        self.assertEqual([row["code"] for row in organizations], ["NEW-01"])

    def test_duplicate_username_is_rejected(self):
        response = self.register(username="admin")

        self.assertEqual(response.status_code, 400)
        self.assertIn("already taken", response.text)
        self.assertFalse(
            any(row["code"] == "NEW-01" for row in CsvBackend(self.data_dir).list_organizations())
        )

    def test_duplicate_organization_code_is_rejected(self):
        self.assertEqual(self.register().status_code, 303)
        response = self.register(username="anothermanager", name="Another Relief")

        self.assertEqual(response.status_code, 400)
        self.assertIn("already exists", response.text)

    def test_password_confirmation_must_match(self):
        response = self.register(confirm_password="different123")

        self.assertEqual(response.status_code, 400)
        self.assertIn("do not match", response.text)

    def test_short_password_is_rejected(self):
        response = self.register(password="short", confirm_password="short")

        self.assertEqual(response.status_code, 400)
        self.assertIn("at least 8 characters", response.text)

    def test_registration_requires_csrf_token(self):
        response = self.client.post("/register", data=self.registration_data())

        self.assertEqual(response.status_code, 400)

    def test_registration_is_recorded_in_the_audit_log(self):
        self.register()

        entries = audit.list_entries(self.data_dir)
        self.assertEqual(entries[0]["action"], "register")
        self.assertEqual(entries[0]["username"], "newmanager")
        self.assertIn("New Relief Trust", entries[0]["details"])

    def test_signed_in_users_are_sent_to_the_dashboard(self):
        self.login()

        response = self.client.get("/register", follow_redirects=False)

        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["location"], "/dashboard")


class SeedTests(unittest.TestCase):
    def test_fresh_database_has_exactly_two_accounts(self):
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = pathlib.Path(tmp)
            settings = Settings(
                data_dir=data_dir,
                secret_key="seed-test",
                default_password=PASSWORD,
                https_only=False,
            )
            with TestClient(create_app(settings)):
                pass

            users = CsvBackend(data_dir).list_users()

        self.assertEqual(
            [(row["username"], row["role"]) for row in users],
            [("admin", "Admin"), ("manager", "Manager")],
        )


class PageCrudTests(WebTestCase):
    def setUp(self):
        super().setUp()
        self.login()

    def create_via_form(self, section: str, data: dict) -> None:
        token = self.page_csrf(f"/{section}/new")
        response = self.client.post(
            f"/{section}/new",
            data={"csrf_token": token, **data},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303, response.text)

    def test_create_region_and_resource_through_the_ui(self):
        self.create_via_form("regions", {"name": "North Valley", "risk_level": "High"})
        self.create_via_form(
            "inventory",
            {
                "name": "Bottled Water",
                "category": "Water",
                "quantity": "120",
                "unit": "packs",
                "region": "North Valley",
                "reorder_level": "20",
            },
        )

        inventory = self.client.get("/inventory")
        self.assertIn("Bottled Water", inventory.text)
        self.assertIn("In Stock", inventory.text)

        regions = self.client.get("/regions")
        self.assertIn("North Valley", regions.text)

    def test_invalid_form_shows_validation_error(self):
        token = self.page_csrf("/inventory/new")
        response = self.client.post(
            "/inventory/new",
            data={
                "csrf_token": token,
                "name": "",
                "category": "Water",
                "quantity": "1",
                "unit": "pcs",
                "reorder_level": "0",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("cannot be empty", response.text)

    def test_form_post_without_csrf_is_rejected(self):
        response = self.client.post(
            "/regions/new", data={"name": "No Token", "risk_level": "Low"}
        )

        self.assertEqual(response.status_code, 400)

    def test_viewer_cannot_open_the_create_form(self):
        self.login("viewer")

        response = self.client.get("/inventory/new")

        self.assertEqual(response.status_code, 403)
        self.assertIn("Permission denied", response.text)

    def test_dashboard_summary_reflects_the_new_resource(self):
        self.create_via_form(
            "inventory",
            {
                "name": "Blankets",
                "category": "Shelter",
                "quantity": "0",
                "unit": "units",
                "reorder_level": "5",
            },
        )

        dashboard = self.client.get("/dashboard")
        self.assertIn("Low Stock Items", dashboard.text)
        self.assertIn("Blankets", dashboard.text)
        self.assertIn("Out of Stock", dashboard.text)

    def test_admin_can_view_the_audit_log(self):
        self.create_via_form("regions", {"name": "Audit Region", "risk_level": "Low"})

        response = self.client.get("/audit")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Audit Region", response.text)
        self.assertIn("create", response.text)

    def test_viewer_cannot_view_the_audit_log(self):
        self.login("viewer")

        response = self.client.get("/audit")

        self.assertEqual(response.status_code, 403)

    def test_admin_can_export_inventory(self):
        self.create_via_form(
            "inventory",
            {
                "name": "Gauze",
                "category": "Medicine",
                "quantity": "10",
                "unit": "boxes",
                "reorder_level": "2",
            },
        )

        response = self.client.get("/exports/inventory.csv")

        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response.headers["content-type"])
        self.assertIn("Gauze", response.text)


class TenantIsolationTests(WebTestCase):
    def test_admin_switching_organizations_changes_visible_data(self):
        self.login()

        token = self.page_csrf("/inventory/new")
        self.client.post(
            "/inventory/new",
            data={
                "csrf_token": token,
                "name": "Alpha Tent",
                "category": "Shelter",
                "quantity": "5",
                "unit": "units",
                "reorder_level": "1",
            },
        )

        switch_token = self.page_csrf("/dashboard")
        response = self.client.post(
            "/organizations/switch",
            data={"organization_id": self.beta["id"], "csrf_token": switch_token},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)

        inventory = self.client.get("/inventory")
        self.assertNotIn("Alpha Tent", inventory.text)
        self.assertIn("Hope Foundation", inventory.text)

    def test_non_admin_cannot_switch_organizations(self):
        self.login("manager")

        token = self.page_csrf("/dashboard")
        response = self.client.post(
            "/organizations/switch",
            data={"organization_id": self.beta["id"], "csrf_token": token},
        )

        self.assertEqual(response.status_code, 403)

    def test_tenant_scope_comes_from_the_session_not_the_request(self):
        token = self.api_login("beta_admin")

        created = self.api(
            "POST",
            "/api/v1/inventory",
            token,
            json={"name": "Hope Water", "category": "Water", "quantity": 3, "unit": "packs"},
        )
        self.assertEqual(created.status_code, 201, created.text)
        self.assertEqual(created.json()["organization_id"], self.beta["id"])

        # A second tenant cannot see the record even if it guesses the id.
        admin_token = self.api_login("admin")
        listing = self.api("GET", "/api/v1/inventory", admin_token)
        self.assertEqual(
            [row["name"] for row in listing.json()["items"]], []
        )
        fetched = self.api("GET", f"/api/v1/inventory/{created.json()['id']}", admin_token)
        self.assertEqual(fetched.status_code, 403)


class ApiTests(WebTestCase):
    def test_api_requires_authentication(self):
        response = self.client.get("/api/v1/inventory")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["detail"], "Authentication required.")

    def test_api_login_and_me(self):
        token = self.api_login("manager")

        me = self.client.get("/api/v1/auth/me")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["user"]["username"], "manager")
        self.assertEqual(me.json()["csrf_token"], token)

    def test_api_crud_round_trip(self):
        token = self.api_login()

        created = self.api(
            "POST",
            "/api/v1/regions",
            token,
            json={
                "name": "Coastal Plain",
                "district": "South",
                "coordinator": "Ayesha",
                "population": 4200,
                "risk_level": "High",
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        region_id = created.json()["id"]

        updated = self.api(
            "PATCH",
            f"/api/v1/regions/{region_id}",
            token,
            json={"risk_level": "Critical"},
        )
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["risk_level"], "Critical")

        replaced = self.api(
            "PUT",
            f"/api/v1/regions/{region_id}",
            token,
            json={
                "name": "Coastal Plain",
                "district": "South",
                "coordinator": "Ayesha",
                "population": 4200,
                "risk_level": "Medium",
            },
        )
        self.assertEqual(replaced.status_code, 200, replaced.text)
        self.assertEqual(replaced.json()["risk_level"], "Medium")

        listed = self.api("GET", "/api/v1/regions", token)
        self.assertEqual(listed.json()["count"], 1)

        deleted = self.api("DELETE", f"/api/v1/regions/{region_id}", token)
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(self.api("GET", "/api/v1/regions", token).json()["count"], 0)

    def test_api_mutations_require_csrf_header(self):
        token = self.api_login()

        response = self.api(
            "POST",
            "/api/v1/inventory",
            None,
            json={"name": "No Token", "quantity": 1},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("CSRF", response.json()["detail"])

    def test_api_rejects_cross_site_form_content_type(self):
        self.api_login()

        response = self.client.post("/api/v1/auth/login", data={"username": "admin"})

        self.assertEqual(response.status_code, 415)

    def test_api_rbac_is_enforced(self):
        token = self.api_login("viewer")

        response = self.api(
            "POST",
            "/api/v1/inventory",
            token,
            json={"name": "Forbidden", "quantity": 1},
        )

        self.assertEqual(response.status_code, 403)

    def test_api_never_exposes_password_hashes(self):
        token = self.api_login()

        response = self.api("GET", "/api/v1/users", token)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["items"])
        for row in response.json()["items"]:
            self.assertNotIn("password_hash", row)

    def test_api_create_user_hashes_the_password(self):
        token = self.api_login()

        created = self.api(
            "POST",
            "/api/v1/users",
            token,
            json={
                "name": "New Coordinator",
                "username": "coord",
                "password": "s3cret-pass",
                "role": "Coordinator",
                "region": "",
                "status": "Active",
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        self.assertNotIn("password_hash", created.json())

        self.client.cookies.clear()
        response = self.client.post(
            "/api/v1/auth/login",
            json={"username": "coord", "password": "s3cret-pass"},
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["user"]["role"], "Coordinator")

    def test_api_dashboard_and_export(self):
        token = self.api_login()

        dashboard = self.api("GET", "/api/v1/dashboard", token)
        self.assertEqual(dashboard.status_code, 200)
        self.assertIn("summary", dashboard.json())

        export = self.api("GET", "/api/v1/exports/inventory.csv", token)
        self.assertEqual(export.status_code, 200)
        self.assertIn("text/csv", export.headers["content-type"])

    def test_api_can_switch_active_organization(self):
        token = self.api_login()

        response = self.api(
            "POST",
            f"/api/v1/organizations/{self.beta['id']}/activate",
            token,
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["active_organization_id"], self.beta["id"])

        me = self.api("GET", "/api/v1/auth/me", token)
        self.assertEqual(me.json()["user"]["organization_id"], self.beta["id"])

    def test_api_audit_log_is_admin_only(self):
        viewer_token = self.api_login("viewer")
        self.assertEqual(
            self.api("GET", "/api/v1/audit", viewer_token).status_code, 403
        )

        admin_token = self.api_login("admin")
        response = self.api("GET", "/api/v1/audit", admin_token)
        self.assertEqual(response.status_code, 200)
        self.assertIn("login", [row["action"] for row in response.json()["items"]])

    def test_health_is_public(self):
        response = self.client.get("/api/v1/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})


if __name__ == "__main__":
    unittest.main()
