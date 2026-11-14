"""FastAPI dependencies shared by the HTML pages and the JSON API."""

from __future__ import annotations

import secrets
from dataclasses import dataclass

from fastapi import HTTPException, Request

from ..business import Actor
from ..data_access import Database
from .backend import CsvBackend
from .config import Settings
from .errors import NotAuthenticated


@dataclass(frozen=True)
class CurrentUser:
    """The signed-in account plus the tenant that is active for this request."""

    id: int
    name: str
    username: str
    role: str
    region: str
    organization_id: int

    @property
    def actor(self) -> Actor:
        return Actor(
            role=self.role,
            region=self.region,
            organization_id=self.organization_id,
        )


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def _user_from_session(request: Request) -> CurrentUser | None:
    username = request.session.get("username") if hasattr(request, "session") else None
    if not username:
        return None

    settings = get_settings(request)
    row = None
    for candidate in Database(settings.data_dir).users.all():
        if str(candidate.get("username", "")).strip().casefold() == str(username).casefold():
            row = candidate
            break
    if row is None or str(row.get("status", "")).strip() != "Active":
        return None

    try:
        user_id = int(row.get("id") or 0)
    except (TypeError, ValueError):
        return None
    return CurrentUser(
        id=user_id,
        name=str(row.get("name", "")),
        username=str(row.get("username", "")),
        role=str(row.get("role", "Viewer")),
        region=str(row.get("region", "")),
        organization_id=int(row.get("organization_id") or 1),
    )


def optional_current_user(request: Request) -> CurrentUser | None:
    """Return the signed-in user, or ``None`` for anonymous visitors."""
    return _user_from_session(request)


def current_user(request: Request) -> CurrentUser:
    """Require a signed-in user; page routes are redirected to the login form."""
    user = _user_from_session(request)
    if user is None:
        raise NotAuthenticated()
    return user


def active_organization_id(request: Request, user: CurrentUser) -> int:
    """Derive the tenant from the session, never from client input.

    Non-admins are locked to their own organization.  A platform Admin may
    have an active tenant stored in the signed session.
    """
    if user.role != "Admin":
        return user.organization_id
    try:
        selected = int(request.session.get("organization_id") or user.organization_id)
    except (TypeError, ValueError):
        selected = user.organization_id
    return selected


def session_user(request: Request) -> CurrentUser:
    """Return the current user with the session's active tenant applied."""
    user = current_user(request)
    organization_id = active_organization_id(request, user)
    if organization_id == user.organization_id and user.role != "Admin":
        return user
    return CurrentUser(
        id=user.id,
        name=user.name,
        username=user.username,
        role=user.role,
        region=user.region,
        organization_id=organization_id,
    )


def backend_for(request: Request, user: CurrentUser | None = None) -> CsvBackend:
    """Build a backend scoped to the current user and active tenant."""
    user = user or session_user(request)
    settings = get_settings(request)
    return CsvBackend(
        settings.data_dir,
        actor=user.actor,
        organization_id=user.organization_id,
    )


def get_backend_dependency(request: Request) -> CsvBackend:
    return backend_for(request)


# ---------------------------------------------------------------------------
# CSRF protection
# ---------------------------------------------------------------------------
def csrf_token(request: Request) -> str:
    """Return the session's CSRF token, creating it on first use."""
    token = request.session.get("csrf")
    if not token:
        token = secrets.token_urlsafe(32)
        request.session["csrf"] = token
    return token


async def verify_csrf(request: Request) -> None:
    """Reject state-changing requests without the session's CSRF token."""
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return

    expected = request.session.get("csrf")
    provided = request.headers.get("x-csrf-token")
    if not provided:
        content_type = request.headers.get("content-type", "")
        if "form" in content_type:
            form = await request.form()
            provided = form.get("csrf_token")
    if not expected or not provided or not secrets.compare_digest(
        str(expected), str(provided)
    ):
        raise HTTPException(status_code=400, detail="Invalid or missing CSRF token.")


def require_role(user: CurrentUser, *roles: str) -> None:
    """Raise a 403 when the user's role is not in ``roles``."""
    if user.role not in roles:
        raise HTTPException(status_code=403, detail="You are not allowed to do that.")


def safe_next(value: str | None) -> str:
    """Only allow local redirect targets."""
    if not value or not value.startswith("/") or value.startswith("//"):
        return "/dashboard"
    return value
