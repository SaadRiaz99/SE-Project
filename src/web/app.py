"""Application factory for the DRAIE web edition.

Run the app with::

    uvicorn src.web.app:app --reload

or simply ``python main.py``.  The factory accepts a :class:`Settings`
instance so tests can point the app at a temporary data directory.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from urllib.parse import quote

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware
from starlette.templating import Jinja2Templates

from .config import STATIC_DIR, TEMPLATES_DIR, Settings
from .errors import NotAuthenticated, WebError
from .routers import api, pages
from .seed import seed

SESSION_COOKIE = "draie_session"


def tone(value) -> str:
    """Turn a status label into a CSS class suffix (``In Stock`` → ``in-stock``)."""
    text = str(value or "").strip().lower()
    return text.replace(" ", "-").replace("_", "-") or "neutral"


def _wants_json(request: Request) -> bool:
    path = request.url.path
    if path.startswith("/api"):
        return True
    accept = request.headers.get("accept", "")
    return "application/json" in accept and "text/html" not in accept


def _login_redirect(request: Request) -> RedirectResponse:
    target = request.url.path
    if request.url.query:
        target = f"{target}?{request.url.query}"
    return RedirectResponse(f"/login?next={quote(target, safe='')}", status_code=303)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build a fully configured application instance."""
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        seed(settings)
        yield

    application = FastAPI(
        title="DRAIE · Disaster Resource Allocator & Inventory Engine",
        description=(
            "Multi-tenant disaster-relief inventory, allocation and user "
            "management.  Browser screens live outside ``/api``; this JSON "
            "API mirrors the same business rules."
        ),
        version=settings.version,
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )

    application.state.settings = settings
    templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
    templates.env.filters["tone"] = tone
    application.state.templates = templates

    application.add_middleware(
        SessionMiddleware,
        secret_key=settings.secret_key,
        session_cookie=SESSION_COOKIE,
        max_age=settings.session_max_age,
        same_site="lax",
        https_only=settings.https_only,
    )

    application.mount(
        "/static", StaticFiles(directory=str(STATIC_DIR)), name="static"
    )

    application.include_router(api.router)
    application.include_router(pages.router)

    # ------------------------------------------------------------------
    # Error handling: JSON for the API, friendly pages for the browser.
    # ------------------------------------------------------------------
    @application.exception_handler(NotAuthenticated)
    async def handle_not_authenticated(request: Request, exc: NotAuthenticated):
        if _wants_json(request):
            return JSONResponse(
                {"detail": "Authentication required."},
                status_code=401,
                headers={"WWW-Authenticate": "Session"},
            )
        return _login_redirect(request)

    @application.exception_handler(WebError)
    async def handle_web_error(request: Request, exc: WebError):
        if _wants_json(request):
            return JSONResponse(
                {"detail": exc.message}, status_code=exc.status_code
            )
        return pages.render_error(
            request, exc.status_code, "Request failed", exc.message
        )

    @application.exception_handler(StarletteHTTPException)
    async def handle_http_error(request: Request, exc: StarletteHTTPException):
        if _wants_json(request):
            return JSONResponse(
                {"detail": exc.detail}, status_code=exc.status_code
            )
        headings = {
            400: "Bad request",
            401: "Not signed in",
            403: "Permission denied",
            404: "Page not found",
            405: "Method not allowed",
        }
        return pages.render_error(
            request,
            exc.status_code,
            headings.get(exc.status_code, "Request failed"),
            str(exc.detail),
        )

    @application.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ):
        if _wants_json(request):
            return JSONResponse(
                {
                    "detail": "Invalid request.",
                    "errors": jsonable_encoder(exc.errors()),
                },
                status_code=422,
            )
        return pages.render_error(
            request, 422, "Invalid request", "Check the submitted values."
        )

    return application


app = create_app()
