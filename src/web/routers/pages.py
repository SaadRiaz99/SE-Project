"""Server-rendered HTML routes for the DRAIE web application.

The pages use the same backend and business rules as the JSON API.  Form
submissions are protected by a signed-session CSRF token, and every mutation
is written to the audit log.
"""

from __future__ import annotations

import csv
import io
import re
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse, StreamingResponse

from ...business import Actor, AuthorizationError, ValidationError, can
from ...business.errors import ValidationError as BusinessValidationError
from ...models.organization import PLANS
from .. import audit
from ..backend import CsvBackend
from ..dependencies import (
    CurrentUser,
    backend_for,
    csrf_token,
    get_settings,
    optional_current_user,
    safe_next,
    session_user,
    verify_csrf,
)
from ..entities import ENTITIES, NAV_SECTIONS, EntityDef, get_entity, option_values
from ..errors import NotAuthenticated
from ..security import authenticate, hash_password

router = APIRouter()

#: Sign-up format checks.  They are intentionally simple and explainable.
_USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]{3,32}$")
_ORG_CODE_RE = re.compile(r"^[A-Z0-9-]{2,12}$")
MIN_PASSWORD_LENGTH = 8


# ---------------------------------------------------------------------------
# Rendering helpers
# ---------------------------------------------------------------------------
def _flash(request: Request, message: str, category: str = "success") -> None:
    request.session["flash"] = {"message": message, "category": category}


def _pop_flash(request: Request) -> dict | None:
    return request.session.pop("flash", None)


def _current_org(backend, user: CurrentUser):
    try:
        return backend.current_organization()
    except Exception:  # pragma: no cover - defensive UI fallback
        return {"id": user.organization_id, "name": "Organization", "code": ""}


def _organizations_for(backend, user: CurrentUser) -> list[dict]:
    try:
        rows = backend.list_organizations()
    except Exception:  # pragma: no cover - defensive UI fallback
        rows = []
    if user.role != "Admin":
        rows = [row for row in rows if str(row.get("id")) == str(user.organization_id)]
    return rows


def render(request: Request, template: str, *, status_code: int = 200, **extra):
    """Render a template with the shared navigation/session context."""
    settings = get_settings(request)
    user = optional_current_user(request)
    backend = None
    if user is not None:
        backend = backend_for(request, user)

    context = {
        "settings": settings,
        "current_user": user,
        "active_section": "",
        "page_title": "Dashboard",
        "page_subtitle": "",
        "flash": _pop_flash(request),
        "csrf_token": csrf_token(request),
        "nav_sections": NAV_SECTIONS,
        "entities": ENTITIES,
        "organizations": [],
        "current_org": {"name": "", "code": ""},
    }
    if backend is not None:
        context["organizations"] = _organizations_for(backend, user)
        context["current_org"] = _current_org(backend, user)
    context.update(extra)
    return request.app.state.templates.TemplateResponse(
        request, template, context, status_code=status_code
    )


def render_error(request: Request, status_code: int, heading: str, message: str):
    return render(
        request,
        "error.html",
        status_code=status_code,
        page_title=str(status_code),
        page_subtitle=heading,
        heading=heading,
        message=message,
    )


def _context_for_page(request: Request, entity: EntityDef | None = None,
                      backend=None, user: CurrentUser | None = None, **extra):
    user = user or session_user(request)
    backend = backend or backend_for(request, user)
    context = {
        "user": user,
        "backend": backend,
        "current_org": _current_org(backend, user),
        "organizations": _organizations_for(backend, user),
    }
    if entity is not None:
        context.update(
            {
                "entity": entity,
                "active_section": entity.section,
                "page_title": entity.title,
                "page_subtitle": entity.subtitle,
                "can_create": can(user.role, entity.entity, "create"),
                "can_edit": can(user.role, entity.entity, "update"),
                "can_delete": can(user.role, entity.entity, "delete"),
                "can_export": bool(entity.export) and user.role in ("Admin", "Manager"),
            }
        )
    context.update(extra)
    return context


def _not_allowed(request: Request, message: str = "You are not allowed to do that."):
    return render_error(request, 403, "Permission denied", message)


def _search(rows: list[dict], query: str) -> list[dict]:
    needle = (query or "").strip().casefold()
    if not needle:
        return rows
    return [
        row
        for row in rows
        if any(needle in str(value).casefold() for value in row.values())
    ]


def _options(request: Request, backend, entity: EntityDef,
             values: dict | None = None) -> dict[str, list[str]]:
    options: dict[str, list[str]] = {}
    for spec in entity.fields:
        if spec.kind == "select":
            choices = option_values(backend, spec)
            if values and values.get(spec.key) and values[spec.key] not in choices:
                choices = [values[spec.key], *choices]
            options[spec.key] = choices
    return options


def _form_values(entity: EntityDef, form) -> dict:
    values: dict = {}
    for spec in entity.fields:
        raw = form.get(spec.key, "")
        values[spec.key] = str(raw).strip() if raw is not None else ""
    return values


def _payload(entity: EntityDef, values: dict, *, editing: bool) -> dict:
    """Convert browser form values into a service payload."""
    data: dict = {}
    for spec in entity.fields:
        value = values.get(spec.key, "")
        if spec.kind == "password":
            continue
        data[spec.key] = value

    if entity.section == "users":
        password = values.get("password", "")
        if password:
            data["password_hash"] = hash_password(password)
        elif not editing:
            raise BusinessValidationError("Password is required for a new account.")
        data.pop("password", None)

    return data


def _record_error_message(exc: Exception) -> str:
    return str(exc) or "The request could not be completed."


def _register_values(form) -> dict:
    """Read the public sign-up form into a template-friendly dictionary."""
    return {
        "name": str(form.get("name", "")).strip(),
        "code": str(form.get("code", "")).strip().upper(),
        "contact": str(form.get("contact", "")).strip(),
        "plan": str(form.get("plan", "Standard")).strip() or "Standard",
        "manager_name": str(form.get("manager_name", "")).strip(),
        "username": str(form.get("username", "")).strip(),
    }


def _registration_error(values: dict, form) -> str:
    """Validate sign-up input before it reaches the business layer."""
    if not values["name"]:
        return "Organization name is required."
    if not _ORG_CODE_RE.fullmatch(values["code"]):
        return (
            "Organization code must be 2-12 letters, digits or hyphens "
            "(for example RELIEF-01)."
        )
    if values["plan"] not in PLANS:
        return "Choose a valid plan."
    if not values["manager_name"]:
        return "Manager name is required."
    if not _USERNAME_RE.fullmatch(values["username"]):
        return (
            "Username must be 3-32 letters, digits, dots, underscores or "
            "hyphens."
        )
    password = str(form.get("password", ""))
    confirmation = str(form.get("confirm_password", ""))
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"Password must be at least {MIN_PASSWORD_LENGTH} characters long."
    if password != confirmation:
        return "The two passwords do not match."
    return ""


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------
@router.get("/login")
def login_form(request: Request):
    if optional_current_user(request) is not None:
        return RedirectResponse("/dashboard", status_code=303)
    return render(
        request,
        "login.html",
        page_title="Sign in",
        page_subtitle="",
        error="",
        notice=(
            "Organization registered. Sign in with the manager account you created."
            if request.query_params.get("registered") == "1"
            else ""
        ),
        username="",
        next_url=safe_next(request.query_params.get("next")),
        active_section="login",
    )


@router.post("/login")
async def login_submit(request: Request):
    form = await request.form()
    await verify_csrf(request)
    username = str(form.get("username", "")).strip()
    password = str(form.get("password", ""))
    next_url = safe_next(str(form.get("next", "")))

    settings = get_settings(request)
    row, error = authenticate(settings.data_dir, username, password)
    if row is None:
        return render(
            request,
            "login.html",
            status_code=401,
            page_title="Sign in",
            page_subtitle="",
            error=error,
            username=username,
            next_url=next_url,
            active_section="login",
        )

    request.session.clear()
    request.session["username"] = row["username"]
    request.session["organization_id"] = int(row.get("organization_id") or 1)
    request.session["csrf"] = csrf_token(request)

    audit.record(
        settings.data_dir,
        user_id=row.get("id"),
        username=row.get("username", ""),
        organization_id=row.get("organization_id", 1),
        action="login",
        entity="session",
        entity_id=row.get("id"),
        details="Signed in through the web interface.",
    )
    return RedirectResponse(next_url, status_code=303)


@router.get("/register")
def register_form(request: Request):
    if optional_current_user(request) is not None:
        return RedirectResponse("/dashboard", status_code=303)
    return render(
        request,
        "register.html",
        page_title="Register organization",
        page_subtitle="",
        error="",
        values={"plan": "Standard"},
        plans=PLANS,
        active_section="register",
    )


@router.post("/register")
async def register_submit(request: Request):
    form = await request.form()
    await verify_csrf(request)
    values = _register_values(form)
    error = _registration_error(values, form)

    if not error:
        settings = get_settings(request)
        backend = CsvBackend(
            settings.data_dir, actor=Actor(role="Admin", organization_id=0)
        )
        try:
            result = backend.register_organization(
                {**values, "password": str(form.get("password", ""))}
            )
        except (ValidationError, BusinessValidationError) as exc:
            error = _record_error_message(exc)
        else:
            organization = result["organization"]
            manager = result["user"]
            audit.record(
                settings.data_dir,
                user_id=manager.get("id"),
                username=manager.get("username", ""),
                organization_id=organization.get("id"),
                action="register",
                entity="organization",
                entity_id=organization.get("id"),
                details=(
                    f"Self-registered {organization.get('name')} "
                    f"({organization.get('code')}) with manager account "
                    f"{manager.get('username')}."
                ),
            )
            return RedirectResponse("/login?registered=1", status_code=303)

    return render(
        request,
        "register.html",
        status_code=400,
        page_title="Register organization",
        page_subtitle="",
        error=error,
        values=values,
        plans=PLANS,
        active_section="register",
    )


@router.post("/logout")
async def logout(request: Request):
    await verify_csrf(request)
    user = optional_current_user(request)
    if user is not None:
        audit.record(
            get_settings(request).data_dir,
            user_id=user.id,
            username=user.username,
            organization_id=user.organization_id,
            action="logout",
            entity="session",
            entity_id=user.id,
            details="Signed out.",
        )
    request.session.clear()
    return RedirectResponse("/login", status_code=303)


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
@router.get("/")
def index(request: Request):
    if optional_current_user(request) is None:
        return RedirectResponse("/login", status_code=303)
    return RedirectResponse("/dashboard", status_code=303)


@router.get("/dashboard")
def dashboard(request: Request):
    user = session_user(request)
    backend = backend_for(request, user)
    summary = backend.get_summary()
    resources = backend.list_resources()
    low_stock = [
        row for row in resources
        if row.get("status") in ("Low", "Out of Stock")
    ]
    recent_allocations = sorted(
        backend.list_allocations(),
        key=lambda row: str(row.get("date") or ""),
        reverse=True,
    )[:5]
    regions = backend.list_regions()
    cards = [
        {"key": "resources", "label": "Resources", "tone": "blue"},
        {"key": "regions", "label": "Regions", "tone": "cyan"},
        {"key": "allocations", "label": "Allocations", "tone": "purple"},
        {"key": "users", "label": "Users", "tone": "green"},
        {"key": "low_stock", "label": "Low Stock Items", "tone": "red"},
        {"key": "organizations", "label": "Organizations", "tone": "teal"},
    ]
    return render(
        request,
        "dashboard.html",
        active_section="dashboard",
        page_title="Operations Dashboard",
        page_subtitle="Overview of resources, regions, allocations and users.",
        summary=summary,
        cards=cards,
        low_stock=low_stock,
        recent_allocations=recent_allocations,
        regions=regions,
        **_context_for_page(request, backend=backend, user=user),
    )


# ---------------------------------------------------------------------------
# Network command centre
# ---------------------------------------------------------------------------
@router.get("/network")
def network_page(request: Request):
    user = session_user(request)
    if user.role != "Admin":
        return _not_allowed(
            request, "Only an Admin can open the network command centre."
        )

    backend = backend_for(request, user)
    overview = backend.network_overview()
    cards = [
        {"key": "organizations", "label": "Organizations", "tone": "blue"},
        {"key": "regions", "label": "Regions", "tone": "cyan"},
        {"key": "resources", "label": "Stock Items", "tone": "purple"},
        {"key": "units", "label": "Available Units", "tone": "green"},
        {"key": "low_stock", "label": "Low Stock", "tone": "red"},
        {"key": "out_of_stock", "label": "Out of Stock", "tone": "red"},
        {"key": "open_allocations", "label": "Open Dispatches", "tone": "teal"},
        {"key": "urgent_regions", "label": "Urgent Regions", "tone": "red"},
    ]
    return render(
        request,
        "network.html",
        active_section="network",
        page_title="Network Command Centre",
        page_subtitle=(
            "Every organization, every region, one live inventory picture. "
            "Need scores combine risk, stock shortages and open dispatches."
        ),
        overview=overview,
        cards=cards,
        **_context_for_page(request, backend=backend, user=user),
    )


# ---------------------------------------------------------------------------
# Organizations: switching the active tenant
# ---------------------------------------------------------------------------
@router.post("/organizations/switch")
async def switch_organization(request: Request):
    await verify_csrf(request)
    user = session_user(request)
    if user.role != "Admin":
        return _not_allowed(request, "Only an Admin can switch organizations.")

    form = await request.form()
    organization_id = str(form.get("organization_id", "")).strip()
    backend = backend_for(request, user)
    try:
        switched = backend.switch_organization(organization_id)
    except (AuthorizationError, ValidationError) as exc:
        _flash(request, _record_error_message(exc), "error")
        return RedirectResponse("/dashboard", status_code=303)

    request.session["organization_id"] = int(switched["id"])
    audit.record(
        get_settings(request).data_dir,
        user_id=user.id,
        username=user.username,
        organization_id=switched["id"],
        action="update",
        entity="organization",
        entity_id=switched["id"],
        details=f"Switched active organization to {switched['name']}.",
    )
    _flash(request, f"Switched to {switched['name']}.", "success")
    return RedirectResponse("/dashboard", status_code=303)


# ---------------------------------------------------------------------------
# Audit log
# ---------------------------------------------------------------------------
@router.get("/audit")
def audit_page(request: Request):
    user = session_user(request)
    if user.role != "Admin":
        return _not_allowed(request, "Only an Admin can view the audit log.")
    backend = backend_for(request, user)
    entries = audit.list_entries(get_settings(request).data_dir)
    return render(
        request,
        "audit.html",
        active_section="audit",
        page_title="Audit Log",
        page_subtitle="Who changed what, and when.",
        entries=entries,
        **_context_for_page(request, backend=backend, user=user),
    )


# ---------------------------------------------------------------------------
# CSV exports
# ---------------------------------------------------------------------------
@router.get("/exports/{filename}")
def export_csv(filename: str, request: Request):
    user = session_user(request)
    if user.role not in ("Admin", "Manager"):
        return _not_allowed(request, "Only an Admin or Manager can export data.")

    backend = backend_for(request, user)
    if filename == "inventory.csv":
        rows = backend.list_resources()
        fields = ["id", "name", "category", "quantity", "unit", "region",
                  "reorder_level", "status", "organization_id"]
    elif filename == "allocations.csv":
        rows = backend.list_allocations()
        fields = ["id", "resource", "region", "quantity", "priority", "date",
                  "status", "organization_id"]
    else:
        raise HTTPException(status_code=404, detail="Unknown export.")

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


# ---------------------------------------------------------------------------
# Generic CRUD screens
# ---------------------------------------------------------------------------
@router.get("/{section}")
def list_page(section: str, request: Request, q: str = ""):
    entity = get_entity(section)
    if entity is None:
        raise HTTPException(status_code=404, detail="Unknown section.")

    user = session_user(request)
    backend = backend_for(request, user)
    rows = getattr(backend, entity.list_method)()
    rows = _search(rows, q)
    return render(
        request,
        "list.html",
        query=q,
        rows=rows,
        **_context_for_page(request, entity=entity, backend=backend, user=user),
    )


@router.get("/{section}/new")
def new_record_page(section: str, request: Request):
    entity = get_entity(section)
    if entity is None:
        raise HTTPException(status_code=404, detail="Unknown section.")
    user = session_user(request)
    backend = backend_for(request, user)
    if not can(user.role, entity.entity, "create"):
        return _not_allowed(request)

    return render(
        request,
        "form.html",
        mode="create",
        record_id=None,
        values={},
        error="",
        field_options=_options(request, backend, entity),
        **_context_for_page(request, entity=entity, backend=backend, user=user),
    )


@router.post("/{section}/new")
async def new_record_submit(section: str, request: Request):
    entity = get_entity(section)
    if entity is None:
        raise HTTPException(status_code=404, detail="Unknown section.")
    await verify_csrf(request)
    user = session_user(request)
    backend = backend_for(request, user)
    if not can(user.role, entity.entity, "create"):
        return _not_allowed(request)

    form = await request.form()
    values = _form_values(entity, form)
    try:
        data = _payload(entity, values, editing=False)
        created = getattr(backend, entity.create_method)(data)
    except (AuthorizationError, ValueError) as exc:
        return render(
            request,
            "form.html",
            status_code=400,
            mode="create",
            record_id=None,
            values=values,
            error=_record_error_message(exc),
            field_options=_options(request, backend, entity, values),
            **_context_for_page(request, entity=entity, backend=backend, user=user),
        )

    audit.record(
        get_settings(request).data_dir,
        user_id=user.id,
        username=user.username,
        organization_id=user.organization_id,
        action="create",
        entity=entity.entity,
        entity_id=created.get("id"),
        details=f"Created {entity.entity} {created.get('name') or created.get('resource') or ''}".strip(),
    )
    _flash(request, f"{entity.entity.capitalize()} created successfully.")
    return RedirectResponse(f"/{entity.section}", status_code=303)


@router.get("/{section}/{record_id}/edit")
def edit_record_page(section: str, record_id: str, request: Request):
    entity = get_entity(section)
    if entity is None:
        raise HTTPException(status_code=404, detail="Unknown section.")
    user = session_user(request)
    backend = backend_for(request, user)
    if not can(user.role, entity.entity, "update"):
        return _not_allowed(request)

    try:
        record = getattr(backend, entity.get_method)(record_id)
    except (AuthorizationError, ValueError) as exc:
        return render_error(request, 404, "Record not found", _record_error_message(exc))

    return render(
        request,
        "form.html",
        mode="edit",
        record_id=record_id,
        values=record,
        error="",
        field_options=_options(request, backend, entity, record),
        **_context_for_page(request, entity=entity, backend=backend, user=user),
    )


@router.post("/{section}/{record_id}/edit")
async def edit_record_submit(section: str, record_id: str, request: Request):
    entity = get_entity(section)
    if entity is None:
        raise HTTPException(status_code=404, detail="Unknown section.")
    await verify_csrf(request)
    user = session_user(request)
    backend = backend_for(request, user)
    if not can(user.role, entity.entity, "update"):
        return _not_allowed(request)

    form = await request.form()
    values = _form_values(entity, form)
    try:
        data = _payload(entity, values, editing=True)
        updated = getattr(backend, entity.update_method)(record_id, data)
    except (AuthorizationError, ValueError) as exc:
        return render(
            request,
            "form.html",
            status_code=400,
            mode="edit",
            record_id=record_id,
            values=values,
            error=_record_error_message(exc),
            field_options=_options(request, backend, entity, values),
            **_context_for_page(request, entity=entity, backend=backend, user=user),
        )

    audit.record(
        get_settings(request).data_dir,
        user_id=user.id,
        username=user.username,
        organization_id=user.organization_id,
        action="update",
        entity=entity.entity,
        entity_id=updated.get("id", record_id),
        details=f"Updated {entity.entity} {updated.get('name') or updated.get('resource') or ''}".strip(),
    )
    _flash(request, f"{entity.entity.capitalize()} updated successfully.")
    return RedirectResponse(f"/{entity.section}", status_code=303)


@router.post("/{section}/{record_id}/delete")
async def delete_record(section: str, record_id: str, request: Request):
    entity = get_entity(section)
    if entity is None:
        raise HTTPException(status_code=404, detail="Unknown section.")
    await verify_csrf(request)
    user = session_user(request)
    backend = backend_for(request, user)
    if not can(user.role, entity.entity, "delete"):
        return _not_allowed(request)

    label = ""
    try:
        existing = getattr(backend, entity.get_method)(record_id)
        label = existing.get("name") or existing.get("resource") or ""
        getattr(backend, entity.delete_method)(record_id)
    except (AuthorizationError, ValueError) as exc:
        _flash(request, _record_error_message(exc), "error")
        return RedirectResponse(f"/{entity.section}", status_code=303)

    audit.record(
        get_settings(request).data_dir,
        user_id=user.id,
        username=user.username,
        organization_id=user.organization_id,
        action="delete",
        entity=entity.entity,
        entity_id=record_id,
        details=f"Deleted {entity.entity} {label}".strip(),
    )
    _flash(request, f"{entity.entity.capitalize()} deleted.")
    return RedirectResponse(f"/{entity.section}", status_code=303)
