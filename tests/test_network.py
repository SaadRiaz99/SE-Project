"""Tests for the cross-organization Network Command Centre."""

from __future__ import annotations

import json
import unittest

from src.business import Actor
from src.business.network import build_network_overview, need_label
from src.web.backend import CsvBackend
from tests.test_web import WebTestCase


class NetworkTestCase(WebTestCase):
    """Adds helpers that write data through an Admin backend per tenant."""

    def backend(self, organization_id) -> CsvBackend:
        return CsvBackend(
            self.data_dir,
            actor=Actor(role="Admin", organization_id=organization_id),
            organization_id=organization_id,
        )

    def add_region(self, organization_id, name, risk_level="Low", population=0):
        return self.backend(organization_id).add_region(
            {
                "name": name,
                "district": "Test District",
                "coordinator": "Coordinator",
                "population": population,
                "risk_level": risk_level,
            }
        )

    def add_resource(self, organization_id, name, category, quantity,
                     reorder_level=0, region=""):
        return self.backend(organization_id).add_resource(
            {
                "name": name,
                "category": category,
                "quantity": quantity,
                "unit": "units",
                "region": region,
                "reorder_level": reorder_level,
            }
        )

    def seed_two_tenants(self):
        alpha = self.alpha["id"]
        beta = self.beta["id"]
        self.add_region(alpha, "North Valley", "High", 8000)
        self.add_resource(alpha, "Bottled Water", "Water", 5, 10, "North Valley")
        self.add_resource(alpha, "Tents", "Shelter", 0, 2, "North Valley")
        self.add_region(beta, "South Plain", "Low", 1000)
        self.add_resource(beta, "Rice", "Food", 100, 10, "South Plain")


class NetworkOverviewTests(NetworkTestCase):
    def test_overview_aggregates_every_organization(self):
        self.seed_two_tenants()
        self.login()

        response = self.client.get("/api/v1/network/overview")

        self.assertEqual(response.status_code, 200, response.text)
        overview = response.json()
        totals = overview["totals"]
        self.assertEqual(totals["organizations"], 2)
        self.assertEqual(totals["regions"], 2)
        self.assertEqual(totals["resources"], 3)
        self.assertEqual(totals["units"], 105)
        self.assertEqual(totals["low_stock"], 1)
        self.assertEqual(totals["out_of_stock"], 1)
        self.assertEqual(totals["urgent_regions"], 1)

        # The riskiest region is ranked first across the whole network.
        self.assertEqual(overview["regions"][0]["name"], "North Valley")
        self.assertEqual(overview["regions"][0]["organization"], "Default Organization")
        self.assertEqual(overview["regions"][0]["need_label"], "High")
        self.assertGreater(overview["regions"][0]["need_score"], 0)

        # Out-of-stock items come first in the network watchlist.
        self.assertEqual(
            [row["name"] for row in overview["watchlist"]],
            ["Tents", "Bottled Water"],
        )
        self.assertEqual(
            [row["category"] for row in overview["categories"]],
            ["Food", "Shelter", "Water"],
        )

    def test_region_need_score_prioritises_shortages_and_risk(self):
        alpha = self.alpha["id"]
        self.add_region(alpha, "Critical Town", "Critical", 20000)
        self.add_region(alpha, "Calm Village", "Low", 500)
        self.add_resource(alpha, "Emergency Kits", "Equipment", 0, 5, "Critical Town")
        self.add_resource(alpha, "Blankets", "Shelter", 100, 5, "Calm Village")
        self.login()

        overview = self.client.get("/api/v1/network/overview").json()
        regions = {row["name"]: row for row in overview["regions"]}

        self.assertEqual(regions["Critical Town"]["need_label"], "Critical")
        self.assertEqual(regions["Calm Village"]["need_label"], "Low")
        self.assertGreater(
            regions["Critical Town"]["need_score"],
            regions["Calm Village"]["need_score"],
        )
        self.assertIn("1 out of stock", regions["Critical Town"]["drivers"])

    def test_revision_changes_when_inventory_changes(self):
        self.seed_two_tenants()
        self.login()
        first = self.client.get("/api/v1/network/overview").json()

        water = next(
            row for row in self.backend(self.alpha["id"]).list_resources()
            if row["name"] == "Bottled Water"
        )
        self.backend(self.alpha["id"]).update_resource(
            water["id"], {"quantity": 50}
        )
        second = self.client.get("/api/v1/network/overview").json()

        self.assertNotEqual(first["revision"], second["revision"])
        self.assertEqual(second["totals"]["units"], 150)

    def test_network_page_renders_for_admin(self):
        self.seed_two_tenants()
        self.login()

        response = self.client.get("/network")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Network Command Centre", response.text)
        self.assertIn("Regions needing attention", response.text)
        self.assertIn("North Valley", response.text)
        self.assertIn("Hope Foundation", response.text)

    def test_stream_pushes_an_initial_snapshot(self):
        self.seed_two_tenants()
        self.login()

        response = self.client.get("/api/v1/network/stream?once=1")

        self.assertEqual(response.status_code, 200)
        self.assertIn("text/event-stream", response.headers["content-type"])
        self.assertIn("event: snapshot", response.text)
        payload = [
            line[len("data: "):]
            for line in response.text.splitlines()
            if line.startswith("data: ")
        ][0]
        snapshot = json.loads(payload)
        self.assertEqual(snapshot["totals"]["organizations"], 2)
        self.assertIn("revision", snapshot)


class NetworkAuthorizationTests(NetworkTestCase):
    def test_network_is_admin_only(self):
        self.login("manager")

        page = self.client.get("/network")
        api = self.client.get("/api/v1/network/overview")

        self.assertEqual(page.status_code, 403)
        self.assertIn("Permission denied", page.text)
        self.assertEqual(api.status_code, 403)

    def test_network_requires_authentication(self):
        response = self.client.get("/api/v1/network/overview")

        self.assertEqual(response.status_code, 401)

    def test_second_tenant_admin_sees_the_whole_network(self):
        self.seed_two_tenants()
        self.login("beta_admin")

        overview = self.client.get("/api/v1/network/overview").json()

        self.assertEqual(overview["totals"]["organizations"], 2)
        self.assertEqual(
            {row["name"] for row in overview["organizations"]},
            {"Default Organization", "Hope Foundation"},
        )


class NetworkScoringUnitTests(unittest.TestCase):
    def test_need_labels_follow_the_thresholds(self):
        self.assertEqual(need_label(0), "Low")
        self.assertEqual(need_label(15), "Medium")
        self.assertEqual(need_label(35), "High")
        self.assertEqual(need_label(60), "Critical")
        self.assertEqual(need_label(120), "Critical")

    def test_empty_network_is_safe(self):
        overview = build_network_overview([])

        self.assertEqual(overview["totals"]["organizations"], 0)
        self.assertEqual(overview["regions"], [])
        self.assertEqual(overview["watchlist"], [])
        self.assertTrue(overview["revision"])


if __name__ == "__main__":
    unittest.main()
