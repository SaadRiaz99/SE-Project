"""The ``/api/v1`` JSON API.

The API is deliberately thin: every operation is delegated to the same
:class:`~src.web.backend.CsvBackend` the HTML pages use, so permissions,
validation, stock movements and tenant isolation behave identically in both
presentation styles.

Authentication uses the same signed session cookie as the pages.  Mutating
requests must also send the session's CSRF token in ``X-CSRF-Token``.
"""

from __future__ import annotations

import asyncio
import csv
import io
import json

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import StreamingResponse

from ...business import AuthorizationError, can
from .. import audit
from ..backend import CsvBackend
from ..dependencies import (
    CurrentUser,
    backend_for,
    csrf_token,
    get_settings,
    optional_current_user,
    require_role,
    session_user,
    verify_csrf,
)
from ..entities import ENTITIES, EntityDef
from ..security import authenticate, hash_password

router = APIRouter(prefix="/api/v1", tags=["api"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _user_payload(user: CurrentUser) -> dict:
    return {
        "id": user.id,
        "name": user.name,
        "username": user.username,
        "role": user.role,
        "region": user.region,
        "organization_id": user.organization_id,
    }


def _organization_payload(backend: CsvBackend) -> dict:
    try:
        return backend.current_organization()
    except Exception:  # pragma: no cover - defensive
        return {}


async def _json_body(request: Request) -> dict:
    content_type = request.headers.get("content-type", "")
    if "application/json" not in content_type:
        raise HTTPException(
            status_code=415,
            detail="Send JSON with Content-Type: application/json.",
        )
    try:
        body = await request.json()
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid JSON body.") from None
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="Expected a JSON object.")
    return body


async def protected(request: Request) -> None:
    """Dependency that enforces the CSRF header on mutations."""
    await verify_csrf(request)


def _authorize(user: CurrentUser, entity: str, action: str) -> None:
    if not can(user.role, entity, action):
        raise HTTPException(
            status_code=403,
            detail=f"{user.role} is not allowed to {action} {entity}s.",
        )


def _payload(entity: EntityDef, body: dict, *, editing: bool) -> dict:
    """Keep only known fields and prepare credential changes."""
    data = {
        spec.key: body[spec.key]
        for spec in entity.fields
        if spec.kind != "password" and spec.key in body
    }

    if entity.section == "users":
        password = body.get("password", "")
        if password:
            data["password_hash"] = hash_password(str(password))
        elif not editing:
            raise HTTPException(
                status_code=400,
                detail="Password is required for a new account.",
            )
    return data


def _call(func, *args, **kwargs):
    """Run a service call and translate domain errors into HTTP errors."""
    try:
        return func(*args, **kwargs)
    except AuthorizationError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from None
    except ValueError as exc:  # includes business.ValidationError
        raise HTTPException(status_code=400, detail=str(exc)) from None


def _audit(request: Request, user: CurrentUser, action: str, entity: str,
           entity_id, details: str) -> None:
    audit.record(
        get_settings(request).data_dir,
        user_id=user.id,
        username=user.username,
        organization_id=user.organization_id,
        action=action,
        entity=entity,
        entity_id=entity_id,
        details=details,
    )


# ---------------------------------------------------------------------------
# Public endpoints
# ---------------------------------------------------------------------------
@router.get("/health", tags=["meta"])
def health() -> dict:
    """Liveness probe that needs no session."""
    return {"status": "ok"}


@router.post("/auth/login", tags=["auth"])
async def login(request: Request) -> dict:
    """Exchange a username and password for a signed session cookie.

    Login is exempt from CSRF checks because it creates the session that
    carries the CSRF token; the cookie is ``SameSite=Lax``.
    """
    body = await _json_body(request)
    username = str(body.get("username", "")).strip()
    password = str(body.get("password", ""))
    settings = get_settings(request)

    row, error = authenticate(settings.data_dir, username, password)
    if row is None:
        raise HTTPException(status_code=401, detail=error)

    request.session.clear()
    request.session["username"] = row["username"]
    request.session["organization_id"] = int(row.get("organization_id") or 1)
    token = csrf_token(request)

    audit.record(
        settings.data_dir,
        user_id=row.get("id"),
        username=row.get("username", ""),
        organization_id=row.get("organization_id", 1),
        action="login",
        entity="session",
        entity_id=row.get("id"),
        details="Signed in through the JSON API.",
    )

    user = optional_current_user(request)
    return {
        "user": _user_payload(user) if user else {},
        "csrf_token": token,
        "organization": _organization_payload(backend_for(request, user)),
    }


@router.post("/auth/logout", dependencies=[Depends(protected)], tags=["auth"])
def logout(request: Request) -> dict:
    user = session_user(request)
    _audit(request, user, "logout", "session", user.id, "Signed out.")
    request.session.clear()
    return {"signed_out": True}


@router.get("/auth/me", tags=["auth"])
def me(request: Request) -> dict:
    user = session_user(request)
    backend = backend_for(request, user)
    return {
        "user": _user_payload(user),
        "csrf_token": csrf_token(request),
        "organization": _organization_payload(backend),
        "organizations": backend.list_organizations(),
    }


# ---------------------------------------------------------------------------
# Dashboard and audit
# ---------------------------------------------------------------------------
@router.get("/dashboard", tags=["dashboard"])
def dashboard(request: Request) -> dict:
    user = session_user(request)
    backend = backend_for(request, user)
    resources = backend.list_resources()
    return {
        "summary": backend.get_summary(),
        "low_stock": [
            row for row in resources if row.get("status") in ("Low", "Out of Stock")
        ],
        "organization": _organization_payload(backend),
    }


# ---------------------------------------------------------------------------
# Network command centre (all tenants, Admin only)
# ---------------------------------------------------------------------------
@router.get("/network/overview", tags=["network"])
def network_overview(request: Request) -> dict:
    """Aggregate inventory, regions and demand across every organization."""
    user = session_user(request)
    require_role(user, "Admin")
    return backend_for(request, user).network_overview()


@router.get("/network/stream", tags=["network"])
async def network_stream(request: Request):
    """Server-Sent Events stream that pushes a snapshot whenever data changes.

    The browser subscribes with ``EventSource``; the connection is read-only
    and carries the same signed session cookie as the rest of the app.
    """
    user = session_user(request)
    require_role(user, "Admin")
    settings = get_settings(request)
    once = request.query_params.get("once") in {"1", "true", "yes"}

    async def snapshots():
        last_revision = None
        while True:
            if await request.is_disconnected():
                break

            overview = CsvBackend(
                settings.data_dir, actor=user.actor
            ).network_overview()
            if overview["revision"] != last_revision:
                last_revision = overview["revision"]
                payload = json.dumps(overview, separators=(",", ":"))
                yield f"event: snapshot\ndata: {payload}\n\n"
                if once:
                    break
            else:
                yield ": keep-alive\n\n"

            await asyncio.sleep(settings.network_refresh_seconds)

    return StreamingResponse(
        snapshots(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/audit", tags=["audit"])
def audit_log(request: Request) -> dict:
    user = session_user(request)
    require_role(user, "Admin")
    return {"items": audit.list_entries(get_settings(request).data_dir)}


# ---------------------------------------------------------------------------
# Organizations: switching the active tenant
# ---------------------------------------------------------------------------
@router.post(
    "/organizations/{organization_id}/activate",
    dependencies=[Depends(protected)],
    tags=["organizations"],
)
def activate_organization(organization_id: int, request: Request) -> dict:
    user = session_user(request)
    require_role(user, "Admin")
    backend = backend_for(request, user)
    switched = _call(backend.switch_organization, organization_id)

    request.session["organization_id"] = int(switched["id"])
    _audit(
        request, user, "update", "organization", switched["id"],
        f"Switched active organization to {switched['name']}.",
    )
    return {"organization": switched, "active_organization_id": switched["id"]}


# ---------------------------------------------------------------------------
# CSV exports
# ---------------------------------------------------------------------------
_EXPORTS = {
    "inventory.csv": (
        "list_resources",
        ["id", "name", "category", "quantity", "unit", "region",
         "reorder_level", "status", "organization_id"],
    ),
    "allocations.csv": (
        "list_allocations",
        ["id", "resource", "region", "quantity", "priority", "date",
         "status", "organization_id"],
    ),
}


@router.get("/exports/{filename}", tags=["exports"])
def export_csv(filename: str, request: Request) -> Response:
    user = session_user(request)
    require_role(user, "Admin", "Manager")
    if filename not in _EXPORTS:
        raise HTTPException(status_code=404, detail="Unknown export.")

    method, fields = _EXPORTS[filename]
    rows = getattr(backend_for(request, user), method)()

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ---------------------------------------------------------------------------
# Generic CRUD endpoints, one set per entity
# ---------------------------------------------------------------------------
def _register_routes(entity: EntityDef) -> None:
    base = f"/{entity.section}"
    tag = entity.section

    @router.get(base, name=f"list_{entity.section}", tags=[tag])
    def list_records(request: Request) -> dict:
        user = session_user(request)
        backend = backend_for(request, user)
        rows = _call(getattr(backend, entity.list_method))
        return {"items": rows, "count": len(rows)}

    @router.post(
        base, status_code=201, dependencies=[Depends(protected)],
        name=f"create_{entity.section}", tags=[tag],
    )
    async def create_record(request: Request) -> dict:
        body = await _json_body(request)
        user = session_user(request)
        _authorize(user, entity.entity, "create")
        backend = backend_for(request, user)
        created = _call(
            getattr(backend, entity.create_method),
            _payload(entity, body, editing=False),
        )
        _audit(
            request, user, "create", entity.entity, created.get("id"),
            f"Created {entity.entity} via API.",
        )
        return created

    @router.get(base + "/{record_id}", name=f"get_{entity.section}", tags=[tag])
    def get_record(record_id: str, request: Request) -> dict:
        user = session_user(request)
        backend = backend_for(request, user)
        return _call(getattr(backend, entity.get_method), record_id)

    @router.put(
        base + "/{record_id}",
        dependencies=[Depends(protected)],
        name=f"update_{entity.section}",
        operation_id=f"update_{entity.section}",
        tags=[tag],
    )
    @router.patch(
        base + "/{record_id}",
        dependencies=[Depends(protected)],
        name=f"patch_{entity.section}",
        operation_id=f"patch_{entity.section}",
        tags=[tag],
    )
    async def update_record(record_id: str, request: Request) -> dict:
        body = await _json_body(request)
        user = session_user(request)
        _authorize(user, entity.entity, "update")
        backend = backend_for(request, user)
        updated = _call(
            getattr(backend, entity.update_method),
            record_id,
            _payload(entity, body, editing=True),
        )
        _audit(
            request, user, "update", entity.entity, updated.get("id", record_id),
            f"Updated {entity.entity} via API.",
        )
        return updated

    @router.delete(
        base + "/{record_id}", dependencies=[Depends(protected)],
        name=f"delete_{entity.section}", tags=[tag],
    )
    def delete_record(record_id: str, request: Request) -> dict:
        user = session_user(request)
        _authorize(user, entity.entity, "delete")
        backend = backend_for(request, user)
        _call(getattr(backend, entity.delete_method), record_id)
        _audit(
            request, user, "delete", entity.entity, record_id,
            f"Deleted {entity.entity} via API.",
        )
        return {"deleted": True, "id": record_id}


for _entity in ENTITIES.values():
    _register_routes(_entity)
