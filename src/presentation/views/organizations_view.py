"""Organization (tenant) management view."""

from __future__ import annotations

from ..widgets import BaseView, Column, FieldSpec


class OrganizationsView(BaseView):
    title = "Organizations"
    subtitle = (
        "Companies sharing this platform. Each organization sees only its own "
        "resources, regions, allocations and users."
    )
    entity_name = "organization"

    columns = (
        Column("id", "ID", 60),
        Column("name", "Organization", 200),
        Column("code", "Code", 90),
        Column("contact", "Contact", 190),
        Column("plan", "Plan", 100),
        Column("status", "Status", 100),
    )

    form_fields = (
        FieldSpec("name", "Organization Name"),
        FieldSpec("code", "Code"),
        FieldSpec("contact", "Contact", required=False),
        FieldSpec(
            "plan",
            "Plan",
            kind="combo",
            options=("Basic", "Standard", "Enterprise"),
        ),
        FieldSpec(
            "status",
            "Status",
            kind="combo",
            options=("Active", "Inactive"),
        ),
    )

    def fetch_rows(self):
        return self.backend.list_organizations()

    def create_record(self, data):
        return self.backend.add_organization(data)

    def update_record(self, record_id, data):
        return self.backend.update_organization(record_id, data)

    def delete_record(self, record_id):
        return self.backend.delete_organization(record_id)
