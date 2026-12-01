# DRAIE - Disaster Resource Allocator & Inventory Engine

A multi-tenant web application for tracking disaster-relief resources, the
regions you serve, the allocations you dispatch, and the people who manage
them.

Version **2.1.0** pairs the original multi-tenant engine with a modern,
responsive interface. The domain model, business rules, role-based access
control and CSV storage from the earlier releases are unchanged - the
presentation layer has been refreshed end to end.

- Server-rendered screens with Jinja2 (no JavaScript build step).
- A documented JSON API at `/api/v1` (OpenAPI/Swagger at `/api/docs`).
- A live **Network Command Centre** that aggregates every organization's
  inventory, ranks the regions that need help, and streams updates over
  Server-Sent Events.
- Signed-cookie sessions, PBKDF2 password hashing and CSRF protection.
- An append-only audit log of sign-ins and record changes.
- Plain CSV files still hold the whole database.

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

DRAIE ships with exactly two sign-in accounts, both using the demo password
`draie123` (configurable with `DRAIE_DEFAULT_PASSWORD`):

| Username  | Role        | Purpose                                   |
|-----------|-------------|-------------------------------------------|
| `admin`   | Admin       | Platform administrator, sees every tenant |
| `manager` | Manager     | Runs the default organization's operations |

On a fresh data directory the application creates a `Default Organization`
plus those two accounts. The CSV tables are runtime data and are **ignored by
Git**, so a fresh clone starts empty. Additional organizations register
themselves through the public sign-up page at `/register`: registration creates
an Active organization and its first **Manager** account, then sends the
Manager to `/login`.

### Configuration

Every setting can be supplied through an environment variable:

| Variable                | Default        | Meaning                                      |
|-------------------------|----------------|----------------------------------------------|
| `DRAIE_DATA_DIR`        | `./data`       | Folder holding the CSV tables                |
| `DRAIE_SECRET_KEY`      | dev fallback   | Signs session cookies - **set in production** |
| `DRAIE_SESSION_MAX_AGE` | `1800`         | Session lifetime in seconds                  |
| `DRAIE_HTTPS_ONLY`      | `false`        | Mark cookies `Secure` (enable behind HTTPS)  |
| `DRAIE_DEFAULT_PASSWORD`| `draie123`     | Password given to sample/blank-hash accounts |
| `DRAIE_NETWORK_REFRESH` | `3`            | Seconds between live network snapshots       |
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
`tests/test_network.py` covers the cross-organization aggregation, need
scoring, access control and the live snapshot stream.

## Project layout

```
data/                    CSV tables (the whole database)
docs/                    UI guide and generated diagrams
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
    seed.py              First-run tenant and two-account bootstrap
    audit.py             Append-only audit log
    routers/
      pages.py           Server-rendered HTML routes
      api.py             /api/v1 JSON API
    templates/           Jinja2 templates and inline icon macro
    static/              CSS design system, app.js and icons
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

## Interface highlights

The 2.1.0 interface is built on a small, dependency-free design system in
`src/web/static/`.

- **Light and dark themes** - colour tokens on `:root`, a one-click toggle in
  the top bar and sidebar, remembered in `localStorage` and applied before the
  first paint so there is no flash.
- **Responsive by default** - the sidebar becomes an off-canvas drawer under
  900px, stat grids reflow, and data tables collapse into labelled cards on
  phones.
- **Custom SVG icon set** - inline icons (`templates/_icons.html`), so there
  are no icon-font or CDN dependencies.
- **Richer dashboard** - greeting hero, animated counters, a stock-health ring,
  quick actions, recent dispatches and a region-risk list.
- **Faster data triage** - search fields, status/action filter chips,
  stock-level meters and need-score bars.
- **Thoughtful auth screens** - split layout, password reveal, a live password
  strength meter and one-click demo account fill.
- **Accessible** - skip link, focus rings, `aria-current`, labelled controls,
  `prefers-reduced-motion` support and keyboard-friendly menus.
- **Live network view** - reconnecting indicator, manual refresh and streaming
  tables that keep the same visual language.

No asset pipeline is required: `app.css` and `app.js` are served directly by
FastAPI. The design tokens, component catalogue, accessibility checklist and
extension rules are documented in [`docs/UI_GUIDE.md`](docs/UI_GUIDE.md).

## Web interface

| Screen            | Path                | Notes                                    |
|-------------------|---------------------|------------------------------------------|
| Sign in           | `/login`            | Session cookie + CSRF token              |
| Register org      | `/register`         | Public sign-up: organization + Manager   |
| Dashboard         | `/dashboard`        | Counts, low-stock table, tenant switcher |
| Network Command   | `/network`          | Live cross-organization view (Admin)     |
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
the `X-CSRF-Token` header. The public `/register` form uses the same CSRF token
and validates organization code, username uniqueness and password strength
before creating anything.

## Network Command Centre (live)

`/network` is the "one platform, all organizations" view. Only an Admin can
open it, and each tenant is still loaded through its own services and actor,
so tenant isolation is enforced while the numbers are aggregated.

- **Organization inventory** - stock items, available units, low/out counts and
  open dispatches per tenant.
- **Regions needing attention** - every region ranked by a 0-100 need score.
- **Network watchlist** - every item at or below its reorder level anywhere in
  the network, out-of-stock first.
- **Stock by category** - available units across all tenants.

The score is deliberately explainable (weights live in
`src/business/network.py`): risk level, out-of-stock items, low-stock items,
coverage of open dispatch demand, population and critical-priority dispatches.
Bands: **Low** `<15`, **Medium** `15-34`, **High** `35-59`, **Critical** `60+`.

The page subscribes to **Server-Sent Events** at
`/api/v1/network/stream`; the server checks the CSV data every few seconds and
pushes a new snapshot only when the numbers change. If the stream cannot
connect, the browser falls back to polling `/api/v1/network/overview` every
five seconds. `DRAIE_NETWORK_REFRESH` controls the server-side check interval
(default `3` seconds).

## JSON API

Every endpoint lives under `/api/v1` and reuses the signed session cookie.
Log in through the API to obtain a CSRF token:

```bash
curl -c cookies.txt -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"draie123"}'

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
| `GET`               | `/api/v1/network/overview`        | Cross-organization snapshot (Admin) |
| `GET`               | `/api/v1/network/stream`          | Live SSE snapshots (Admin, `?once=1` for one event) |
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
- The Admin-only **Network Command Centre** reads every tenant through its own
  scoped services to build one aggregated, read-only operational picture.
- Resource and region names are unique **per organization**; usernames stay
  unique across the whole platform so sign-in is unambiguous.
- You cannot delete the organization you are currently using.

## Roles and permissions

| Action                   | Admin | Manager | Coordinator | Viewer |
|--------------------------|:-----:|:-------:|:-----------:|:------:|
| View own organization    |  yes  |   yes   |     yes     |  yes   |
| View all organizations   |  yes  |    -    |      -      |   -    |
| View network command     |  yes  |    -    |      -      |   -    |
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

The CSV tables are runtime state and are **ignored by Git** (see
`.gitignore`). On first run the application creates them with headers; on a
completely empty database it also creates the `Default Organization` and the
`admin` and `manager` accounts. Restore or import a dataset to populate it.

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
also creates a `Default Organization` plus the `admin` and `manager` accounts.
