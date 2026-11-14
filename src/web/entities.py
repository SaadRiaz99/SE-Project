"""Screen metadata that drives the generic list and form pages.

Adding a field to a form or a column to a table is a one-line change here;
the templates and route handlers stay generic.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Column:
    key: str
    label: str
    align: str = "left"


@dataclass(frozen=True)
class Field:
    key: str
    label: str
    kind: str = "text"  # text | number | select | date | password
    required: bool = True
    options: tuple[str, ...] = ()
    options_from: str = ""  # "regions" | "resources"
    help_text: str = ""
    placeholder: str = ""


@dataclass(frozen=True)
class EntityDef:
    section: str
    title: str
    subtitle: str
    entity: str
    columns: tuple[Column, ...]
    fields: tuple[Field, ...]
    list_method: str
    get_method: str
    create_method: str
    update_method: str
    delete_method: str = "delete"
    icon: str = "•"
    export: str = ""

    @property
    def id_key(self) -> str:
        return "id"


CATEGORIES = ("Medicine", "Food", "Water", "Shelter", "Equipment", "Clothing", "Other")
UNITS = ("pcs", "boxes", "kg", "liters", "packs", "units")
PRIORITIES = ("Low", "Medium", "High", "Critical")
RISK_LEVELS = ("Low", "Medium", "High", "Critical")
ROLES = ("Admin", "Manager", "Coordinator", "Viewer")
USER_STATUSES = ("Active", "Inactive")
ALLOCATION_STATUSES = ("Pending", "Approved", "In Transit", "Delivered", "Cancelled")
PLANS = ("Basic", "Standard", "Enterprise")
ORG_STATUSES = ("Active", "Inactive")

ENTITIES: dict[str, EntityDef] = {
    "inventory": EntityDef(
        section="inventory",
        title="Inventory Management",
        subtitle="Track disaster-relief resources and stock levels. Status is derived from stock.",
        entity="resource",
        icon="▦",
        export="inventory.csv",
        columns=(
            Column("id", "ID"),
            Column("name", "Name"),
            Column("category", "Category"),
            Column("quantity", "Quantity", "right"),
            Column("unit", "Unit"),
            Column("region", "Region"),
            Column("reorder_level", "Reorder", "right"),
            Column("status", "Status"),
        ),
        fields=(
            Field("name", "Name", placeholder="e.g. Bottled Water"),
            Field("category", "Category", kind="select", options=CATEGORIES),
            Field("quantity", "Quantity", kind="number"),
            Field("unit", "Unit", kind="select", options=UNITS),
            Field(
                "region", "Region", kind="select", required=False,
                options_from="regions",
                help_text="The region that currently holds this stock.",
            ),
            Field("reorder_level", "Reorder Level", kind="number", required=False),
        ),
        list_method="list_resources",
        get_method="get_resource",
        create_method="add_resource",
        update_method="update_resource",
        delete_method="delete_resource",
    ),
    "regions": EntityDef(
        section="regions",
        title="Regional Management",
        subtitle="Maintain the regions served and their risk profiles.",
        entity="region",
        icon="◈",
        columns=(
            Column("id", "ID"),
            Column("name", "Region"),
            Column("district", "District"),
            Column("coordinator", "Coordinator"),
            Column("population", "Population", "right"),
            Column("risk_level", "Risk Level"),
        ),
        fields=(
            Field("name", "Region Name"),
            Field("district", "District", required=False),
            Field("coordinator", "Coordinator", required=False),
            Field("population", "Population", kind="number", required=False),
            Field("risk_level", "Risk Level", kind="select", options=RISK_LEVELS),
        ),
        list_method="list_regions",
        get_method="get_region",
        create_method="add_region",
        update_method="update_region",
        delete_method="delete_region",
    ),
    "allocations": EntityDef(
        section="allocations",
        title="Resource Allocation",
        subtitle="Dispatch resources to regions and track delivery. Active allocations hold stock.",
        entity="allocation",
        icon="⇄",
        export="allocations.csv",
        columns=(
            Column("id", "ID"),
            Column("resource", "Resource"),
            Column("region", "Region"),
            Column("quantity", "Quantity", "right"),
            Column("priority", "Priority"),
            Column("date", "Date"),
            Column("status", "Status"),
        ),
        fields=(
            Field("resource", "Resource", kind="select", options_from="resources"),
            Field("region", "Region", kind="select", options_from="regions"),
            Field("quantity", "Quantity", kind="number"),
            Field("priority", "Priority", kind="select", options=PRIORITIES),
            Field("date", "Date", kind="date", placeholder="YYYY-MM-DD"),
            Field("status", "Status", kind="select", options=ALLOCATION_STATUSES),
        ),
        list_method="list_allocations",
        get_method="get_allocation",
        create_method="add_allocation",
        update_method="update_allocation",
        delete_method="delete_allocation",
    ),
    "users": EntityDef(
        section="users",
        title="Users & Roles",
        subtitle="Manage system accounts and their access levels.",
        entity="user",
        icon="☺",
        columns=(
            Column("id", "ID"),
            Column("name", "Name"),
            Column("username", "Username"),
            Column("role", "Role"),
            Column("region", "Region"),
            Column("status", "Status"),
        ),
        fields=(
            Field("name", "Full Name"),
            Field("username", "Username"),
            Field(
                "password", "Password", kind="password", required=False,
                help_text="Leave blank when editing to keep the current password.",
            ),
            Field("role", "Role", kind="select", options=ROLES),
            Field("region", "Region", kind="select", required=False,
                  options_from="regions"),
            Field("status", "Status", kind="select", options=USER_STATUSES),
        ),
        list_method="list_users",
        get_method="get_user",
        create_method="add_user",
        update_method="update_user",
        delete_method="delete_user",
    ),
    "organizations": EntityDef(
        section="organizations",
        title="Organizations",
        subtitle=(
            "Companies sharing this platform. Each organization sees only its "
            "own resources, regions, allocations and users."
        ),
        entity="organization",
        icon="⌂",
        columns=(
            Column("id", "ID"),
            Column("name", "Organization"),
            Column("code", "Code"),
            Column("contact", "Contact"),
            Column("plan", "Plan"),
            Column("status", "Status"),
        ),
        fields=(
            Field("name", "Organization Name"),
            Field("code", "Code", placeholder="Short code, e.g. GRN"),
            Field("contact", "Contact", required=False),
            Field("plan", "Plan", kind="select", options=PLANS),
            Field("status", "Status", kind="select", options=ORG_STATUSES),
        ),
        list_method="list_organizations",
        get_method="get_organization",
        create_method="add_organization",
        update_method="update_organization",
        delete_method="delete_organization",
    ),
}

NAV_SECTIONS = ("inventory", "regions", "allocations", "users", "organizations")


def get_entity(section: str) -> EntityDef | None:
    return ENTITIES.get(section)


def option_values(backend, spec: Field) -> list[str]:
    """Load the live choices for a select field."""
    if spec.options_from == "regions":
        return [row["name"] for row in backend.list_regions()]
    if spec.options_from == "resources":
        return [row["name"] for row in backend.list_resources()]
    return list(spec.options)
