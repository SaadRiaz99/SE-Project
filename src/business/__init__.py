"""Business layer: the rules the application lives by.

The presentation layer never talks to CSV files directly - it goes through
a backend that is built from the services exported here.
"""

from __future__ import annotations

from .allocations import AllocationService
from .dashboard import build_summary
from .errors import AuthorizationError, ValidationError
from .inventory import InventoryService
from .network import build_network_overview, need_label
from .organizations import OrganizationService
from .permissions import (
    ACTIONS,
    Actor,
    can,
    ensure_tenant,
    in_scope,
    in_tenant,
    require,
)
from .regions import RegionService
from .users import UserService

__all__ = [
    "ACTIONS",
    "Actor",
    "AllocationService",
    "AuthorizationError",
    "InventoryService",
    "OrganizationService",
    "RegionService",
    "UserService",
    "ValidationError",
    "build_network_overview",
    "build_summary",
    "can",
    "ensure_tenant",
    "in_scope",
    "in_tenant",
    "need_label",
    "require",
]
