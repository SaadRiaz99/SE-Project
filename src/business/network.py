"""Cross-organization analytics behind the Network Command Centre.

DRAIE isolates every tenant, but a platform operator still needs one place to
watch the whole relief network.  This module turns per-organization snapshots
into a single deterministic overview:

* organization totals (stock, low/out items, open dispatches),
* a need score for every region, and
* a watchlist of items that need replenishing anywhere in the network.

The need score is intentionally simple and explainable, which matters for a
university project: risk level, stock shortages, outstanding demand and
population contribute points, and the total is capped at 100.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

#: Allocation statuses that still represent outstanding demand.
OPEN_ALLOCATION_STATUSES = ("Pending", "Approved", "In Transit")

#: Points contributed by the region's declared risk level.
RISK_POINTS = {"Low": 0, "Medium": 8, "High": 16, "Critical": 26}

#: Score thresholds, highest first.
NEED_BANDS = ((60, "Critical"), (35, "High"), (15, "Medium"), (0, "Low"))


def _int(value) -> int:
    """Parse an int from CSV text without ever raising."""
    try:
        return int(float(str(value).strip() or 0))
    except (TypeError, ValueError):
        return 0


def _key(value) -> str:
    return str(value or "").strip().casefold()


def need_label(score) -> str:
    """Map a 0-100 need score onto a human label."""
    value = _int(score)
    for threshold, label in NEED_BANDS:
        if value >= threshold:
            return label
    return "Low"


def _revision(payload: dict) -> str:
    """Stable fingerprint of the numbers, used by the live stream."""
    body = json.dumps(payload, sort_keys=True, default=str, separators=(",", ":"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:12]


def _region_metrics(region: dict, items: list[dict], open_demand: dict) -> dict:
    """Score one region from its risk, stock and outstanding dispatches."""
    risk_level = str(region.get("risk_level") or "Low")
    population = _int(region.get("population"))
    units = sum(_int(item.get("quantity")) for item in items)
    low_stock = sum(1 for item in items if item.get("status") == "Low")
    out_of_stock = sum(1 for item in items if item.get("status") == "Out of Stock")
    demand = _int(open_demand.get("quantity"))
    critical_dispatches = _int(open_demand.get("critical"))

    denominator = units + demand
    coverage = (units / denominator) if denominator else 1.0
    shortage_points = round((1.0 - coverage) * 25)
    population_points = min(15.0, population / 2000)
    no_stock_points = 10 if items and units == 0 else 0

    score = round(
        RISK_POINTS.get(risk_level, 0)
        + out_of_stock * 18
        + low_stock * 10
        + shortage_points
        + population_points
        + critical_dispatches * 8
        + no_stock_points
    )
    score = max(0, min(100, score))

    drivers: list[str] = []
    if out_of_stock:
        drivers.append(f"{out_of_stock} out of stock")
    if low_stock:
        drivers.append(f"{low_stock} low stock")
    if no_stock_points:
        drivers.append("no stock on hand")
    if demand:
        drivers.append(f"{demand} units on open dispatches")
    if critical_dispatches:
        drivers.append(f"{critical_dispatches} critical dispatch")
    if risk_level in ("High", "Critical"):
        drivers.append(f"{risk_level} risk")
    if population:
        drivers.append(f"{population:,} people")

    return {
        "name": str(region.get("name") or ""),
        "district": str(region.get("district") or ""),
        "coordinator": str(region.get("coordinator") or ""),
        "risk_level": risk_level,
        "population": population,
        "resources": len(items),
        "units": units,
        "low_stock": low_stock,
        "out_of_stock": out_of_stock,
        "open_allocations": _int(open_demand.get("count")),
        "open_quantity": demand,
        "coverage": round(coverage, 2),
        "need_score": score,
        "need_label": need_label(score),
        "drivers": drivers,
    }


def _organization_snapshot(snapshot: dict) -> tuple[dict, list[dict], list[dict]]:
    """Aggregate one tenant and return its row, region rows and watchlist."""
    organization = snapshot.get("organization") or {}
    organization_id = _int(organization.get("id"))
    organization_name = str(organization.get("name") or "")
    organization_code = str(organization.get("code") or "")

    resources = list(snapshot.get("resources") or [])
    regions = list(snapshot.get("regions") or [])
    allocations = list(snapshot.get("allocations") or [])

    items_by_region: dict[str, list[dict]] = {}
    for resource in resources:
        items_by_region.setdefault(_key(resource.get("region")), []).append(resource)

    demand_by_region: dict[str, dict] = {}
    open_allocations = 0
    open_quantity = 0
    for allocation in allocations:
        if allocation.get("status") not in OPEN_ALLOCATION_STATUSES:
            continue
        open_allocations += 1
        quantity = _int(allocation.get("quantity"))
        open_quantity += quantity
        bucket = demand_by_region.setdefault(
            _key(allocation.get("region")),
            {"count": 0, "quantity": 0, "critical": 0},
        )
        bucket["count"] += 1
        bucket["quantity"] += quantity
        if allocation.get("priority") == "Critical":
            bucket["critical"] += 1

    region_rows = []
    for region in regions:
        row = _region_metrics(
            region,
            items_by_region.get(_key(region.get("name")), []),
            demand_by_region.get(_key(region.get("name")), {}),
        )
        row.update(
            {
                "organization_id": organization_id,
                "organization": organization_name,
                "organization_code": organization_code,
            }
        )
        region_rows.append(row)

    need_scores = [row["need_score"] for row in region_rows]
    organization_row = {
        "id": organization_id,
        "name": organization_name,
        "code": organization_code,
        "plan": str(organization.get("plan") or ""),
        "status": str(organization.get("status") or ""),
        "regions": len(regions),
        "resources": len(resources),
        "units": sum(_int(item.get("quantity")) for item in resources),
        "population": sum(_int(region.get("population")) for region in regions),
        "low_stock": sum(1 for item in resources if item.get("status") == "Low"),
        "out_of_stock": sum(
            1 for item in resources if item.get("status") == "Out of Stock"
        ),
        "open_allocations": open_allocations,
        "open_quantity": open_quantity,
        "urgent_regions": sum(
            1 for row in region_rows if row["need_label"] in ("Critical", "High")
        ),
        "need_score": max(need_scores) if need_scores else 0,
    }
    organization_row["need_label"] = need_label(organization_row["need_score"])

    watchlist = []
    for resource in resources:
        if resource.get("status") not in ("Low", "Out of Stock"):
            continue
        watchlist.append(
            {
                **resource,
                "organization": organization_name,
                "organization_code": organization_code,
            }
        )

    return organization_row, region_rows, watchlist


def build_network_overview(snapshots: list[dict]) -> dict:
    """Combine per-organization snapshots into one live network picture."""
    organizations = []
    regions = []
    watchlist = []
    categories: dict[str, dict] = {}

    for snapshot in snapshots:
        organization_row, region_rows, low_items = _organization_snapshot(snapshot)
        organizations.append(organization_row)
        regions.extend(region_rows)
        watchlist.extend(low_items)

        for resource in snapshot.get("resources") or []:
            category = str(resource.get("category") or "Other")
            bucket = categories.setdefault(
                category,
                {
                    "category": category,
                    "items": 0,
                    "units": 0,
                    "low_stock": 0,
                    "out_of_stock": 0,
                },
            )
            bucket["items"] += 1
            bucket["units"] += _int(resource.get("quantity"))
            if resource.get("status") == "Low":
                bucket["low_stock"] += 1
            elif resource.get("status") == "Out of Stock":
                bucket["out_of_stock"] += 1

    organizations.sort(key=lambda row: (-row["need_score"], row["name"].casefold()))
    regions.sort(
        key=lambda row: (
            -row["need_score"],
            row["organization"].casefold(),
            row["name"].casefold(),
        )
    )
    watchlist.sort(
        key=lambda row: (
            0 if row.get("status") == "Out of Stock" else 1,
            str(row.get("organization", "")).casefold(),
            str(row.get("name", "")).casefold(),
        )
    )
    category_rows = sorted(
        categories.values(), key=lambda row: row["category"].casefold()
    )

    totals = {
        "organizations": len(organizations),
        "active_organizations": sum(
            1 for row in organizations if row["status"] == "Active"
        ),
        "regions": sum(row["regions"] for row in organizations),
        "resources": sum(row["resources"] for row in organizations),
        "units": sum(row["units"] for row in organizations),
        "population": sum(row["population"] for row in organizations),
        "low_stock": sum(row["low_stock"] for row in organizations),
        "out_of_stock": sum(row["out_of_stock"] for row in organizations),
        "open_allocations": sum(row["open_allocations"] for row in organizations),
        "open_quantity": sum(row["open_quantity"] for row in organizations),
        "urgent_regions": sum(row["urgent_regions"] for row in organizations),
    }

    overview = {
        "totals": totals,
        "organizations": organizations,
        "regions": regions,
        "watchlist": watchlist,
        "categories": category_rows,
    }
    overview["revision"] = _revision(overview)
    overview["generated_at"] = (
        datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    )
    return overview


__all__ = [
    "NEED_BANDS",
    "OPEN_ALLOCATION_STATUSES",
    "RISK_POINTS",
    "build_network_overview",
    "need_label",
]
