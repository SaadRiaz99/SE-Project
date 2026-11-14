# DRAIE - Disaster Resource Allocator & Inventory Engine

A multi-tenant web application for tracking disaster-relief resources, the
regions you serve, the allocations you dispatch, and the people who manage
them.

Version **2.0.0** replaces the original tkinter desktop interface with a
[FastAPI](https://fastapi.tiangolo.com/) web application. The domain model,
business rules, role-based access control and CSV storage from the earlier
releases are unchanged - only the presentation layer is new.

- Server-rendered screens with Jinja2 (no JavaScript build step).
- A documented JSON API at `/api/v1` (OpenAPI/Swagger at `/api/docs`).
- Signed-cookie sessions, PBKDF2 password hashing and CSRF protection.
- An append-only audit log of sign-ins and record changes.
- Plain CSV files still hold the whole database.

## Documentation

- [`SRS.md`](SRS.md) - Software Requirements Specification for the DRAIE web
  application (functional requirements, non-functional requirements, data
  model, API and acceptance criteria).
- [`SRS.docx`](SRS.docx) - Word-formatted version of the SRS, ready for
  submission or printing.
- `build_srs_docx.py` - regenerates the Word file from `SRS.md` after edits
  (`python build_srs_docx.py SRS.docx`).

## Getting started

Requires Python 3.14 or newer.

```bash
pip install -e ".[dev]"     # or: uv sync --extra dev
python main.py              # http://127.0.0.1:8000
```

Other ways to start the server:

```bash
uvicorn src.web.app:app --reload
python dashboard.py
softwarre                   # console script installed with the package
```

Sign in with one of the sample accounts (all use the demo password
`draie123`):

| Username | Role        | Organization            |
|----------|-------------|-------------------------|
| `saad`   | Admin       | Global Relief Network   |
| `ayesha` | Manager     | Global Relief Network   |
| `ali`    | Coordinator | Global Relief Network   |
| `sara`   | Coordinator | Global Relief Network   |
| `bilal`  | Viewer      | Global Relief Network   |
| `nadia`  | Manager     | Hope Foundation         |
| `umair`  | Coordinator | Hope Foundation         |
| `syed`   | Viewer      | Hope Foundation         |

On a completely empty data directory the application creates a
`Default Organization` and an `admin` account with the same demo password.

### Configuration

Every setting can be supplied through an environment variable:

| Variable                | Default        | Meaning                                      |
|-------------------------|----------------|----------------------------------------------|
| `DRAIE_DATA_DIR`        | `./data`       | Folder holding the CSV tables                |
| `DRAIE_SECRET_KEY`      | dev fallback   | Signs session cookies - **set in production** |
| `DRAIE_SESSION_MAX_AGE` | `1800`         | Session lifetime in seconds                  |
| `DRAIE_HTTPS_ONLY`      | `false`        | Mark cookies `Secure` (enable behind HTTPS)  |
| `DRAIE_DEFAULT_PASSWORD`| `draie123`     | Password given to sample/blank-hash accounts |
| `DRAIE_HOST`            | `127.0.0.1`    | Bind address                                 |
| `DRAIE_PORT`            | `8000`         | Bind port                                    |

Example:

```bash
export DRAIE_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
export DRAIE_HTTPS_ONLY=true
uvicorn src.web.app:app --host 0.0.0.0 --port 8000
```

## Running the tests

The tests use `unittest` from the standard library:

```bash
python -m unittest discover -v
```

`tests/test_web.py` exercises the web layer with FastAPI's `TestClient`:
sign-in, CSRF, role checks, tenant isolation, HTML CRUD and the JSON API.

## Project layout

```
data/                    CSV tables (the whole database)
src/
  models/                Domain objects + validation
  data_access/           CSV reading/writing
  business/              Business rules and permissions
  web/
    app.py               FastAPI application factory
    config.py            Environment-driven settings
    security.py          Password hashing, authentication and lockout
    dependencies.py      Session, tenant and CSRF helpers
    backend.py           Facade over the business services
    entities.py          List/form metadata driving the generic screens
    seed.py              First-run tenant and admin bootstrap
    audit.py             Append-only audit log
    routers/
      pages.py           Server-rendered HTML routes
      api.py             /api/v1 JSON API
    templates/           Jinja2 templates
    static/              CSS and icons
  presentation/
    backend.py           Compatibility shim re-exporting src.web.backend
tests/                   unittest test suite
main.py                  App entry point
```

Data flows in one direction: **web -> backend -> business -> data access ->
CSV**. The HTML pages and JSON API both call the same `CsvBackend`, so they
can never disagree about permissions or validation.

- `src/models` - `Organization`, `Resource`, `Region`, `Allocation`, `User`.
  Each model validates itself and maps to/from a CSV row. A resource's
  `status` (`In Stock` / `Low` / `Out of Stock`) is always derived from its
  quantity and reorder level.
- `src/data_access` - `CsvStore` reads and writes one CSV file, `Database`
  bundles the tables. Writes are atomic (temp file + rename).
- `src/business` - the services that enforce the rules: unique names, existing
  references, valid dates, permissions, tenant isolation and stock movements.
- `src/web` - authentication, session handling, the HTML screens, the JSON API
  and the audit log.

## Web interface

| Screen            | Path                | Notes                                    |
|-------------------|---------------------|------------------------------------------|
| Sign in           | `/login`            | Session cookie + CSRF token              |
| Dashboard         | `/dashboard`        | Counts, low-stock table, tenant switcher |
| Inventory         | `/inventory`        | Create/edit/delete resources             |
| Regions           | `/regions`          | Create/edit/delete regions               |
| Allocations       | `/allocations`      | Dispatch stock to regions                |
| Users & Roles     | `/users`            | Manage accounts and passwords            |
| Organizations     | `/organizations`    | Tenant register (Admin only)             |
| Audit log         | `/audit`            | Admin only, newest first                 |
| CSV exports       | `/exports/<file>`   | Admin and Manager                        |
| REST API docs     | `/api/docs`         | Swagger UI                               |

All state-changing requests require the CSRF token from the signed session.
Browser forms carry it in a hidden `csrf_token` field; API clients send it in
the `X-CSRF-Token` header.

## JSON API

Every endpoint lives under `/api/v1` and reuses the signed session cookie.
Log in through the API to obtain a CSRF token:

```bash
curl -c cookies.txt -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"saad","password":"draie123"}'

curl -b cookies.txt http://127.0.0.1:8000/api/v1/inventory
curl -b cookies.txt -X POST http://127.0.0.1:8000/api/v1/inventory \
  -H "Content-Type: application/json" \
  -H "X-CSRF-Token: <csrf_token from login>" \
  -d '{"name":"Bottled Water","category":"Water","quantity":100,"unit":"packs","region":"North Valley","reorder_level":20}'
```

| Method              | Path                              | Purpose                         |
|---------------------|-----------------------------------|---------------------------------|
| `GET`               | `/api/v1/health`                  | Liveness probe (public)         |
| `POST`              | `/api/v1/auth/login`              | Start a session                 |
| `POST`              | `/api/v1/auth/logout`             | End the session                 |
| `GET`               | `/api/v1/auth/me`                 | Current user, tenant and CSRF   |
| `GET`               | `/api/v1/dashboard`               | Summary counts and low stock    |
| `GET/POST`          | `/api/v1/{entity}`                | List or create records          |
| `GET/PATCH/DELETE`  | `/api/v1/{entity}/{id}`           | Read, update or delete a record |
| `POST`              | `/api/v1/organizations/{id}/activate` | Switch active tenant (Admin) |
| `GET`               | `/api/v1/audit`                   | Audit log (Admin)               |
| `GET`               | `/api/v1/exports/{file}`          | CSV export (Admin/Manager)      |

`{entity}` is one of `inventory`, `regions`, `allocations`, `users`,
`organizations`. Unknown fields in a request body are ignored. User records
never include `password_hash`.

## Security

- Passwords are stored as salted **PBKDF2-HMAC-SHA256** hashes
  (`pbkdf2_sha256$iterations$salt$digest`, 600,000 iterations). Plaintext is
  never written to disk or logs.
- Sessions are signed cookies (`SameSite=Lax`, `HttpOnly`, optional `Secure`)
  with a 30-minute default lifetime.
- Five failed sign-ins lock the account for 15 minutes. The counter lives in
  `data/auth_state.json`, not in the cookie.
- All mutations are CSRF-protected.
- Tenant scope always comes from the server-side user and signed session; a
  client cannot select another organization by changing a form field.
- Sign-ins, sign-outs and record changes are appended to
  `data/audit_log.csv` without credentials.

## Multi-tenant organizations

- An **Organization** is a tenant with a unique name and code, a plan
  (`Basic`, `Standard`, `Enterprise`) and a status.
- Every resource, region, allocation and user stores an `organization_id`.
- All list and get operations return only the active organization's records;
  reads, updates and deletes of another tenant's record raise an authorization
  error.
- The sidebar selector lets an Admin switch the active tenant; every screen
  reloads with that tenant's data.
- Only an `Admin` can switch organizations and manage the tenant register.
  Other roles always see just their own organization.
- Resource and region names are unique **per organization**; usernames stay
  unique across the whole platform so sign-in is unambiguous.
- You cannot delete the organization you are currently using.

## Roles and permissions

| Action                   | Admin | Manager | Coordinator | Viewer |
|--------------------------|:-----:|:-------:|:-----------:|:------:|
| View own organization    |  yes  |   yes   |     yes     |  yes   |
| View all organizations   |  yes  |    -    |      -      |   -    |
| Manage organizations     |  yes  |    -    |      -      |   -    |
| Switch organization      |  yes  |    -    |      -      |   -    |
| Manage inventory         |  yes  |   yes   | own region  |   -    |
| Manage regions           |  yes  | create/edit |   -    |   -    |
| Manage allocations       |  yes  |   yes   | own region  |   -    |
| Manage users             |  yes  |    -    |      -      |   -    |
| View audit log           |  yes  |    -    |      -      |   -    |
| Export CSV               |  yes  |   yes   |      -      |   -    |

Coordinators are limited to their own region inside their organization: they
only see resources and allocations for the region named on their user record.

## Business rules worth knowing

- Resource names and region names are unique per organization
  (case-insensitive), so allocations can refer to them by name.
- An allocation can only reference a resource and a region from its own
  organization.
- An allocation holds stock while it is active (`Pending`, `Approved`,
  `In Transit`, `Delivered`). Creating one deducts stock; cancelling or
  deleting it gives the stock back; editing the quantity moves the
  difference.
- Stock status is derived: `quantity <= 0` is *Out of Stock*,
  `quantity <= reorder_level` is *Low*, otherwise *In Stock*.
- Dates must be `YYYY-MM-DD`.

## Data

The tables in `data/` ship with sample data for two organizations:
**Global Relief Network** (`GRN`, organization 1) and **Hope Foundation**
(`HOPE`, organization 2).

| File                 | Columns                                                                       |
|----------------------|-------------------------------------------------------------------------------|
| `organizations.csv`  | id, name, code, contact, plan, status                                         |
| `resources.csv`      | id, name, category, quantity, unit, region, reorder_level, status, organization_id |
| `regions.csv`        | id, name, district, coordinator, population, risk_level, organization_id      |
| `allocations.csv`    | id, resource, region, quantity, priority, date, status, organization_id       |
| `users.csv`          | id, name, username, password_hash, role, region, status, organization_id      |
| `audit_log.csv`      | id, organization_id, user_id, username, action, entity, entity_id, timestamp, details |

`data/auth_state.json` holds failed sign-in counters and is created on demand.
Delete the CSV files to start from scratch - they are recreated with headers
the next time the app runs. On a completely empty database the application
also creates a single `Default Organization` and an `admin` account.
