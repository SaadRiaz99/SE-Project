<<<<<<< HEAD
"""Role based access control and tenant scoping for the business services.

Every service receives an :class:`Actor` (who is asking) and calls
:func:`require` before doing any work.  Two kinds of scoping are applied:

* **Tenant isolation** - a user only sees the organization they belong to
  (:func:`in_tenant` / :func:`ensure_tenant`).
* **Region scoping** - coordinators are further limited to their own region
  (:func:`in_scope` / :func:`ensure_in_scope`).
=======
"""Role based access control for the business services.

Every service receives an :class:`Actor` (who is asking) and calls
:func:`require` before doing any work.  Region scoping for coordinators is
handled by :func:`in_scope` / :func:`ensure_in_scope`.
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
"""

from __future__ import annotations

from dataclasses import dataclass

from .errors import AuthorizationError

ACTIONS = ("read", "create", "update", "delete")

_READ_ONLY = frozenset({"read"})
_EVERYTHING = frozenset(ACTIONS)

#: role -> entity -> set of actions that role may perform on that entity.
CAPABILITIES: dict[str, dict[str, frozenset]] = {
    "Admin": {
<<<<<<< HEAD
        "organization": _EVERYTHING,
=======
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
        "resource": _EVERYTHING,
        "region": _EVERYTHING,
        "allocation": _EVERYTHING,
        "user": _EVERYTHING,
    },
    "Manager": {
<<<<<<< HEAD
        "organization": _READ_ONLY,
=======
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
        "resource": _EVERYTHING,
        "region": frozenset({"read", "create", "update"}),
        "allocation": _EVERYTHING,
        "user": _READ_ONLY,
    },
    "Coordinator": {
<<<<<<< HEAD
        "organization": _READ_ONLY,
=======
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
        "resource": frozenset({"read", "update"}),
        "region": _READ_ONLY,
        "allocation": frozenset({"read", "create", "update"}),
        "user": _READ_ONLY,
    },
    "Viewer": {
<<<<<<< HEAD
        "organization": _READ_ONLY,
=======
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
        "resource": _READ_ONLY,
        "region": _READ_ONLY,
        "allocation": _READ_ONLY,
        "user": _READ_ONLY,
    },
}


@dataclass(frozen=True)
class Actor:
    """Who a business request is being made on behalf of.

<<<<<<< HEAD
    ``organization_id`` selects the tenant.  ``region`` matters for
    coordinators: it is the one region they are allowed to see and touch
    inside that tenant.
=======
    ``region`` matters for coordinators: it is the one region they are
    allowed to see and touch.
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
    """

    role: str = "Admin"
    region: str = ""
<<<<<<< HEAD
    organization_id: int = 1
=======
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac


def can(role: str, entity: str, action: str) -> bool:
    """Check whether ``role`` may perform ``action`` on ``entity``."""
    return action in CAPABILITIES.get(role, {}).get(entity, frozenset())


def require(actor: Actor, entity: str, action: str) -> None:
    """Raise :class:`AuthorizationError` unless the actor may act."""
    if not can(actor.role, entity, action):
        raise AuthorizationError(
            f"{actor.role} is not allowed to {action} {entity}s."
        )


<<<<<<< HEAD
def in_tenant(actor: Actor, organization_id) -> bool:
    """True when ``organization_id`` is the actor's own tenant."""
    try:
        return int(organization_id or 1) == int(actor.organization_id or 1)
    except (TypeError, ValueError):
        return False


def ensure_tenant(actor: Actor, organization_id) -> None:
    """Raise :class:`AuthorizationError` for cross-tenant access."""
    if not in_tenant(actor, organization_id):
        raise AuthorizationError(
            "This record belongs to a different organization."
        )


def in_scope(actor: Actor, region: str, organization_id=None) -> bool:
    """Check tenant and region scope for a record.

    ``organization_id`` is optional so existing callers can still pass only a
    region; when it is supplied the tenant check is applied first.
    """
    if organization_id is not None and not in_tenant(actor, organization_id):
        return False
=======
def in_scope(actor: Actor, region: str) -> bool:
    """Coordinators only see their own region; every other role sees all."""
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
    if actor.role != "Coordinator":
        return True
    return (region or "").strip().casefold() == (actor.region or "").strip().casefold()


<<<<<<< HEAD
def ensure_in_scope(actor: Actor, region: str, organization_id=None) -> None:
    """Raise :class:`AuthorizationError` when a record is out of scope."""
    if not in_scope(actor, region, organization_id):
        if organization_id is not None and not in_tenant(actor, organization_id):
            raise AuthorizationError(
                "This record belongs to a different organization."
            )
=======
def ensure_in_scope(actor: Actor, region: str) -> None:
    """Raise :class:`AuthorizationError` if ``region`` is outside the actor's scope."""
    if not in_scope(actor, region):
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
        raise AuthorizationError(
            f"Coordinators can only work within their own region "
            f"({actor.region or 'not set'})."
        )
