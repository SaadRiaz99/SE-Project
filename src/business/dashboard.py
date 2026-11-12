"""Dashboard figures, assembled from the four entity services."""

from __future__ import annotations

from .permissions import require


<<<<<<< HEAD
def build_summary(inventory, regions, allocations, users, organizations=None) -> dict:
    """Return the headline numbers shown on the dashboard.

    Keys: ``resources``, ``regions``, ``allocations``, ``users``, ``low_stock``
    and (when the organization service is supplied) ``organizations``.
=======
def build_summary(inventory, regions, allocations, users) -> dict:
    """Return the headline numbers shown on the dashboard.

    Keys: ``resources``, ``regions``, ``allocations``, ``users``,
    ``low_stock``.
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
    """
    require(inventory.actor, "resource", "read")
    require(regions.actor, "region", "read")
    require(allocations.actor, "allocation", "read")
    require(users.actor, "user", "read")
<<<<<<< HEAD
    if organizations is not None:
        require(organizations.actor, "organization", "read")

    resources = inventory.list()
    summary = {
=======

    resources = inventory.list()
    return {
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
        "resources": len(resources),
        "regions": len(regions.list()),
        "allocations": len(allocations.list()),
        "users": len(users.list()),
        "low_stock": sum(
            1 for row in resources if row.get("status") in ("Low", "Out of Stock")
        ),
    }
<<<<<<< HEAD
    if organizations is not None:
        summary["organizations"] = len(organizations.list())
    return summary
=======
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
