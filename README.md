# DRAIE - Disaster Resource Allocator & Inventory Engine

A desktop application for tracking disaster-relief resources, the regions you
serve, and the allocations you dispatch to them.

<<<<<<< HEAD
Version **0.2.0** adds a **multi-tenant organization system**: several relief
companies can share one installation while each sees only its own resources,
regions, allocations and users.

=======
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
The UI is built with tkinter (no extra dependencies), the data lives in
plain CSV files, and the code is split into classic layers so each one stays
small and easy to read.

<<<<<<< HEAD
## Documentation

- [`SRS.md`](SRS.md) - Software Requirements Specification for the DRAIE web
  application (project title page, functional requirements, non-functional
  requirements, data model, API and acceptance criteria).
- [`SRS.docx`](SRS.docx) - Word-formatted version of the SRS, ready for
  submission or printing.
- [`SRS_v1.1.docx`](SRS_v1.1.docx) - Word version adding the software
  development process model, the democratic decentralized team structure and
  the merged team/instructor details.
- [`SRS_v1.2.docx`](SRS_v1.2.docx) - current Word version, documenting the
  multi-tenant organization system (v0.2.0) and describing the selected process
  model without a comparison table.
- `build_srs_docx.py` - regenerates the Word file from `SRS.md` after edits
  (optionally pass an output name, e.g. `python build_srs_docx.py SRS.docx`).

=======
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
## Getting started

```bash
uv sync                 # or just use any Python 3.14 interpreter
python main.py          # launch the desktop app
```

Other ways to start it:

```bash
python -m src.presentation.app
python dashboard.py
softwarre               # console script installed by uv
```

## Running the tests

The tests use `unittest` from the standard library:

```bash
python -m unittest discover -v
```

## Project layout

```
data/                    CSV tables (the whole database)
src/
  models/                Domain objects + validation
  data_access/           CSV reading/writing
  business/              Business rules and permissions
  presentation/          tkinter UI (app shell, views, widgets, backend)
tests/                   unittest test suite
main.py                  App entry point
```

Data flows in one direction: **presentation → business → data access → CSV**.

<<<<<<< HEAD
- `src/models` - `Organization`, `Resource`, `Region`, `Allocation`, `User`.
  Each model knows how to validate itself and how to map to/from a CSV row. A
  resource's `status` (`In Stock` / `Low` / `Out of Stock`) is always derived
  from its quantity and reorder level, never typed in by hand.
- `src/data_access` - `CsvStore` reads and writes one CSV file, `Database`
  bundles the five tables. Writes are atomic (temp file + rename).
- `src/business` - the services that enforce the rules: unique names, existing
  references, valid dates, permissions, tenant isolation and stock movements.
- `src/presentation` - `app.py` is the window with the sidebar and
  organization selector, `views/` are the six screens, `widgets.py` holds the
  reusable table/dialog/base view, and `backend.py` is the single place where
  the UI is wired to the services.
=======
- `src/models` - `Resource`, `Region`, `Allocation`, `User`. Each model knows
  how to validate itself and how to map to/from a CSV row. A resource's
  `status` (`In Stock` / `Low` / `Out of Stock`) is always derived from its
  quantity and reorder level, never typed in by hand.
- `src/data_access` - `CsvStore` reads and writes one CSV file, `Database`
  bundles the four tables. Writes are atomic (temp file + rename).
- `src/business` - the services that enforce the rules: unique names,
  existing references, valid dates, permissions, and stock movements.
- `src/presentation` - `app.py` is the window with the sidebar, `views/` are
  the five screens, `widgets.py` holds the reusable table/dialog/base view,
  and `backend.py` is the single place where the UI is wired to the services.
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac

## The backend

The UI only talks to the interface declared in `src/presentation/backend.py`.
`get_backend()` returns a `CsvBackend`, which connects the CSV tables to the
business services. To use a different storage engine, subclass `Backend`,
implement the same methods, and return your class from `get_backend()`.

<<<<<<< HEAD
`CsvBackend(data_dir, actor, organization_id)` scopes every service to one
organization. `switch_organization(id)` rebuilds the services for another
tenant, so the same window can move between companies without restarting.

## Multi-tenant organizations

- An **Organization** is a tenant with a unique name and code, a plan
  (`Basic`, `Standard`, `Enterprise`) and a status.
- Every resource, region, allocation and user stores an `organization_id`.
- All list and get operations return only the signed-in actor's organization;
  reads, updates and deletes of another tenant's record raise an authorization
  error.
- The **Organizations** screen lets an Admin create and edit tenants. The
  sidebar selector switches the active tenant, and every screen reloads.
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

Coordinators are limited to their own region inside their organization: they
only see resources and allocations for the region named on their user record.

## Business rules worth knowing

- Resource names and region names are unique per organization
  (case-insensitive), so allocations can refer to them by name.
- An allocation can only reference a resource and a region from its own
  organization.
=======
## Roles and permissions

| Action            | Admin | Manager | Coordinator | Viewer |
|-------------------|:-----:|:-------:|:-----------:|:------:|
| View everything   |  yes  |   yes   |     yes     |  yes   |
| Manage inventory  |  yes  |   yes   | own region  |   -    |
| Manage regions    |  yes  | create/edit |   -    |   -    |
| Manage allocations|  yes  |   yes   | own region  |   -    |
| Manage users      |  yes  |    -    |      -      |   -    |

Coordinators are limited to their own region: they only see resources and
allocations for the region named on their user record.

## Business rules worth knowing

- Resource names and region names are unique (case-insensitive), so
  allocations can refer to them by name.
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
- An allocation holds stock while it is active (`Pending`, `Approved`,
  `In Transit`, `Delivered`). Creating one deducts stock; cancelling or
  deleting it gives the stock back; editing the quantity moves the
  difference.
- Stock status is derived: `quantity <= 0` is *Out of Stock*,
  `quantity <= reorder_level` is *Low*, otherwise *In Stock*.
- Dates must be `YYYY-MM-DD`.

## Data

<<<<<<< HEAD
The five tables in `data/` ship with sample data for two organizations:
**Global Relief Network** (`GRN`, organization 1) and **Hope Foundation**
(`HOPE`, organization 2).

| File                 | Columns                                                                       |
|----------------------|-------------------------------------------------------------------------------|
| `organizations.csv`  | id, name, code, contact, plan, status                                         |
| `resources.csv`      | id, name, category, quantity, unit, region, reorder_level, status, organization_id |
| `regions.csv`        | id, name, district, coordinator, population, risk_level, organization_id      |
| `allocations.csv`    | id, resource, region, quantity, priority, date, status, organization_id       |
| `users.csv`          | id, name, username, role, region, status, organization_id                     |

Delete the files to start from scratch - they are recreated with headers the
next time the app runs. On a completely empty database the backend also creates
a single `Default Organization` so the app can start.
=======
The four tables in `data/` ship with sample data:

| File               | Columns                                                    |
|--------------------|------------------------------------------------------------|
| `resources.csv`    | id, name, category, quantity, unit, region, reorder_level, status |
| `regions.csv`      | id, name, district, coordinator, population, risk_level    |
| `allocations.csv`  | id, resource, region, quantity, priority, date, status     |
| `users.csv`        | id, name, username, role, region, status                   |

Delete the files to start from scratch - they are recreated with headers the
next time the app runs.
>>>>>>> 6ec5418115a36a814bdd35c551df4cc57c8bebac
