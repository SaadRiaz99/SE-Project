# DRAIE

## Disaster Resource Allocator & Inventory Engine

### Software Requirements Specification (SRS)

**Web Application Edition**

**Version 1.1**

---

| | |
|---|---|
| **Project Title** | DRAIE — Disaster Resource Allocator & Inventory Engine |
| **Document Type** | Software Requirements Specification (SRS) |
| **Application Type** | Web-based Disaster Relief Resource Management System |
| **Course** | Software Engineering |
| **Submitted By** | Saad Bin Riaz |
| **Roll / Registration No.** | ______________________________ |
| **Instructor** | ______________________________ |
| **Department** | ______________________________ |
| **University / Institute** | ______________________________ |
| **Semester / Session** | ______________________________ |
| **Submission Date** | ______________________________ |
| **Document Version** | 1.1 |

---

## Document Information

| Item | Detail |
|---|---|
| **Document Title** | Software Requirements Specification — DRAIE Web Application |
| **Prepared By** | Saad Bin Riaz, Umair Hayat |
| **Prepared For** | Software Engineering Course Project |
| **Status** | Final Draft for Review |
| **Version** | 1.1 |
| **Prototype Version** | 0.2.0 |
| **Date** | ______________________________ |
| **Related Project Files** | `README.md`, `main.py`, `src/`, `tests/`, `data/` |

> **Note on the implementation:** This SRS specifies the **web edition** of DRAIE. The
> current repository contains a working desktop prototype built with Python and
> tkinter, using CSV files for storage. That prototype is the functional baseline
> for this document: every core feature described in Section 3 already exists in
> the prototype, while the web-specific requirements (authentication, REST API,
> concurrent access, audit logging and browser UI) describe the target web
> product. Prototype version **0.2.0** adds the multi-tenant organization system
> described in Sections 2, 3, 5 and 6.

---

## Revision History

| Version | Date | Author | Description |
|---|---|---|---|
| 0.1 | — | Saad Bin Riaz | Initial project idea and feature list |
| 0.9 | — | Saad Bin Riaz | Draft functional and non-functional requirements |
| 1.0 | — | Saad Bin Riaz | Complete SRS for the DRAIE web application |
| 1.1 | — | Saad Bin Riaz, Umair Hayat | Added the multi-tenant organization system (v0.2.0 of the prototype) and documented the selected process model |

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [Overall Description](#2-overall-description)
3. [Functional Requirements](#3-functional-requirements)
4. [Non-Functional Requirements](#4-non-functional-requirements)
5. [Data Requirements](#5-data-requirements)
6. [External Interface Requirements](#6-external-interface-requirements)
7. [System Constraints](#7-system-constraints)
8. [Acceptance Criteria](#8-acceptance-criteria)
9. [Traceability Matrix](#9-traceability-matrix)
10. [Future Enhancements](#10-future-enhancements)

---

# 1. Introduction

## 1.1 Purpose

This Software Requirements Specification (SRS) defines the requirements for
**DRAIE — Disaster Resource Allocator & Inventory Engine**, a web-based
application that helps disaster-relief organizations track relief resources,
the regions they serve, and the allocations dispatched to those regions.

The purpose of this document is to:

- Provide a single, agreed description of what the system must do.
- Serve as a contract between the project stakeholders and the development team.
- Give designers, developers and testers a basis for design, implementation and
  verification.
- Record the functional and non-functional requirements in a measurable form.

## 1.2 Project Overview

During a disaster, relief teams must answer three questions quickly:

1. **What resources do we have?** (medicine, food, water, shelter, equipment, clothing)
2. **Where are they needed?** (which region, how urgent, how many people affected)
3. **What have we already dispatched?** (which allocation is pending, approved, in transit or delivered)

DRAIE answers these questions in one place. It maintains an inventory of
resources, a register of served regions, a record of allocations, and a list of
system users with role-based permissions. A dashboard summarizes the operation
and highlights low-stock items so that relief teams can act before stock runs
out.

## 1.3 Scope

### In Scope

- Web-based user registration and secure login.
- **Multi-tenant organization management:** several relief organizations share
  one installation while their data stays completely isolated.
- Role-based access control for **Admin**, **Manager**, **Coordinator** and **Viewer**.
- Dashboard with resource, region, allocation, user and organization counts plus
  low-stock alerts.
- Inventory management: create, view, update, delete and search resources.
- Region management: create, view, update, delete and search regions.
- Allocation management: create, view, update, cancel and delete allocations.
- Automatic stock reservation and release when allocations change.
- User and role management.
- Server-side validation of all input.
- Audit logging of important actions.
- Export of inventory and allocation data to CSV.
- Responsive browser interface for desktop and tablet use.

### Out of Scope

- Physical logistics, vehicle tracking or GPS routing.
- Financial accounting, budgeting or procurement.
- Payroll or HR management.
- Donor management and fundraising.
- Native Android or iOS applications.
- Automatic integration with external government databases.
- Real-time chat or video communication.

## 1.4 Intended Audience and Reading Suggestions

| Audience | Sections to Read |
|---|---|
| Course instructor / evaluator | All sections, especially 3–5 and 8 |
| Project owner / stakeholder | 1, 2, 3, 8, 10 |
| UI/UX designer | 2, 3, 4 (usability), 6.1 |
| Backend developer | 3, 4, 5, 6.3, 7 |
| Frontend developer | 3, 4 (usability/accessibility), 6.1, 6.4 |
| Tester / QA | 3, 4, 8, 9 |
| Database administrator | 4 (reliability/backup), 5, 7 |

## 1.5 Definitions, Acronyms and Abbreviations

| Term | Meaning |
|---|---|
| **DRAIE** | Disaster Resource Allocator & Inventory Engine |
| **SRS** | Software Requirements Specification |
| **CRUD** | Create, Read, Update, Delete |
| **RBAC** | Role-Based Access Control |
| **UI** | User Interface |
| **API** | Application Programming Interface |
| **REST** | Representational State Transfer |
| **HTTPS** | Hypertext Transfer Protocol Secure |
| **CSV** | Comma-Separated Values |
| **JWT** | JSON Web Token |
| **Organization (tenant)** | A relief company using the platform; it owns its own resources, regions, allocations and users |
| **Tenant isolation** | The rule that one organization's data is never visible to another organization |
| **Organization ID** | The identifier stored on every operational record that ties it to one organization |
| **Platform Admin** | An Admin who may see the full organization register and switch between organizations |
| **Resource** | A relief item held in stock (medicine, food, water, etc.) |
| **Region** | A geographic area served by the relief operation |
| **Allocation** | A dispatch of a resource to a region |
| **Active allocation** | An allocation with status Pending, Approved, In Transit or Delivered; it holds stock |
| **Low stock** | A resource whose quantity is at or below its reorder level |
| **Actor** | A user or system component that interacts with the application |

## 1.6 References

- IEEE Std 830-1998, *IEEE Recommended Practice for Software Requirements Specifications*.
- ISO/IEC 25010, *Systems and software Quality Requirements and Evaluation (SQuaRE) — Product quality model*.
- OWASP Top 10, *Web Application Security Risks*.
- World Wide Web Consortium (W3C), *Web Content Accessibility Guidelines (WCAG) 2.2*.
- DRAIE project repository: `README.md`, `main.py`, `src/`, `tests/`, `data/`.

---

# 2. Overall Description

## 2.1 Product Perspective

DRAIE is a new, self-contained web application. It replaces manual spreadsheets
and paper registers with a central database and a browser interface. It is not a
replacement for a full ERP system; it is a focused operations tool for disaster
relief resource coordination.

The system follows a classic three-tier architecture:

```
Browser (HTML/CSS/JavaScript)
        |
        v
Web/API Server (application logic + RBAC + tenant isolation)
        |
        v
Database (organizations, resources, regions, allocations, users, audit log)
```

Each operational table carries an `organization_id` column, and every request
is filtered by the organization of the signed-in user. The organization register
(`organizations`) is the tenant directory that also carries each company's plan
and status.

The current desktop prototype uses the same layered design
(**presentation → business → data access → storage**) and can be treated as a
reference implementation of the business rules.

## 2.2 Product Functions

The major functions of DRAIE are:

1. **Authentication** — users sign in, sign out and maintain a secure session.
2. **Authorization** — every action is checked against the user's role, their
   organization and, for coordinators, against their assigned region.
3. **Organization management** — register companies (tenants), track their
   plan and status, and switch the active organization as a platform Admin.
4. **Tenant isolation** — every resource, region, allocation and user belongs
   to exactly one organization and is invisible to the others.
5. **Dashboard** — headline counts (including organizations) and a low-stock table.
6. **Inventory management** — manage relief resources and their stock levels.
7. **Region management** — manage the regions served and their risk profiles.
8. **Allocation management** — dispatch resources to regions and track status.
9. **User and role management** — manage accounts, roles and status per organization.
10. **Search and filtering** — find records quickly in every list.
11. **Validation** — reject invalid data with clear messages.
12. **Audit logging** — record who changed what and when.
13. **Export** — download inventory and allocation data as CSV.
14. **Low-stock alerts** — highlight resources that need restocking.

## 2.3 User Classes and Characteristics

| User Class | Description | Technical Skill | Key Permissions |
|---|---|---|---|
| **Admin** | System owner or IT administrator; acts as the platform administrator across organizations | High | Full access to organizations, resources, regions, allocations and users |
| **Manager** | Relief operations manager, scoped to one organization | Medium | Full resource and allocation access; create/edit regions; read users |
| **Coordinator** | Regional relief coordinator, scoped to one organization and one region | Medium | Read/update resources in own region; read regions; create/update allocations for own region; read users |
| **Viewer** | Auditor, volunteer or observer, scoped to one organization | Low | Read-only access to all modules |

All roles except the platform Admin operate **inside a single organization**.
Only an Admin can see the full organization register and switch the active
organization.

### Permission Matrix

| Action | Admin | Manager | Coordinator | Viewer |
|---|:---:|:---:|:---:|:---:|
| View dashboard | Yes | Yes | Yes | Yes |
| View inventory | Yes | Yes | Own region | Yes |
| Create resource | Yes | Yes | No | No |
| Update resource | Yes | Yes | Own region | No |
| Delete resource | Yes | Yes | No | No |
| View regions | Yes | Yes | Yes | Yes |
| Create region | Yes | Yes | No | No |
| Update region | Yes | Yes | No | No |
| Delete region | Yes | No | No | No |
| View allocations | Yes | Yes | Own region | Yes |
| Create allocation | Yes | Yes | Own region | No |
| Update allocation | Yes | Yes | Own region | No |
| Delete allocation | Yes | Yes | No | No |
| View users | Yes | Yes | Yes | Yes |
| Create/update/delete user | Yes | No | No | No |
| View organizations | All organizations | Own organization | Own organization | Own organization |
| Create/update/delete organization | Yes | No | No | No |
| Switch active organization | Yes | No | No | No |

## 2.4 Operating Environment

| Component | Requirement |
|---|---|
| **Client device** | Desktop or laptop with a modern browser; tablet supported for read-only use |
| **Browser** | Chrome 110+, Edge 110+, Firefox 110+, Safari 16+ |
| **Screen resolution** | Minimum 1024 × 768; 1366 × 768 or higher recommended |
| **Server OS** | Linux (Ubuntu 22.04 LTS or later) or Windows Server 2019+ |
| **Runtime** | Python 3.11+ (FastAPI/Django) or Node.js 20+; containerized deployment supported |
| **Database** | PostgreSQL 14+ (production); SQLite allowed for local development |
| **Network** | HTTPS over port 443; REST API over `/api/v1` |
| **Storage** | Minimum 20 GB for application, database and logs |
| **Backup** | Daily automated database backup with 30-day retention |

## 2.5 Design and Implementation Constraints

- **C1.** All communication between browser and server must use HTTPS.
- **C2.** Passwords must never be stored in plain text; use a modern adaptive
  password hash (Argon2id or bcrypt).
- **C3.** Resource names and region names must be unique (case-insensitive)
  **within an organization** because allocations refer to them by name.
- **C4.** Usernames must be unique (case-insensitive) **across the whole
  platform**, because a username identifies the account at sign-in.
- **C5.** Dates must use the ISO format `YYYY-MM-DD`.
- **C6.** Resource `status` must never be entered manually; it is derived from
  `quantity` and `reorder_level`.
- **C7.** All database writes must be transactional and atomic.
- **C8.** The application must work without third-party paid services.
- **C9.** The UI must remain usable at 1024 × 768 resolution.
- **C10.** The system must be deployable with a single documented command or
  container compose file.
- **C11.** Every operational record must carry an `organization_id`, and every
  query must filter on the signed-in user's organization.
- **C12.** An organization cannot be deleted while it is the active
  organization, and deleting a tenant must not leave orphan records.

## 2.6 Assumptions and Dependencies

### Assumptions

- Users have a stable internet connection and a supported browser.
- Each coordinator is assigned exactly one region.
- Each user belongs to exactly one organization and signs in to that tenant.
- Resource quantities are non-negative whole numbers.
- An allocation is created for an existing resource and an existing region **in
  the same organization**.
- Historical allocations are retained for reporting and audit purposes.

### Dependencies

- A supported web server and database server.
- A domain name and TLS certificate for production.
- An email service (optional) for password-reset messages and alerts.
- The organization's user directory for initial account creation (optional).

## 2.7 Software Development Process Model

The process model defines how the team plans, builds, verifies and delivers
DRAIE. Because this is a Software Engineering course project with a small team,
evolving requirements and a fixed semester deadline, the model must support
**incremental delivery, frequent feedback and continuous testing**.

### 2.7.1 Selected Model: Agile (Scrum) with V-Model Verification

DRAIE uses **Agile with Scrum ceremonies** as its primary process model,
strengthened by **V-Model verification and validation practices**. Agile
provides the iterative delivery cadence and the V-Model provides the
traceability and test discipline that a data-sensitive system needs.

### 2.7.2 Why This Model Is Used

1. **Agile handles change.** Requirements evolve after each demo, and a
   prioritized backlog makes those changes cheap to absorb.
2. **Scrum delivers working software every sprint**, giving the team regular,
   demonstrable evidence for the course evaluation.
3. **The V-Model discipline protects data integrity.** Every requirement has a
   matching acceptance test, every design element has an integration test, and
   every module has unit tests. This matters because allocation stock movements
   are the highest-risk part of the system.
4. **The prototype reduces uncertainty.** The existing desktop prototype
   validates the domain model, so the team can focus on the web architecture,
   security and user experience.
5. **The hybrid keeps documentation alive.** The SRS, test plan, architecture
   document and sprint reviews satisfy academic and maintenance needs without
   turning the project into a full Waterfall exercise.
6. **The model fits the team and the deadline.** Two-week sprints with
   consensus-based planning keep a small democratic team aligned, while the
   fixed sprint goals protect the end-of-semester deliverable.

### 2.7.3 Sprint Plan

| Sprint | Duration | Goal | Main Deliverables |
|---|---|---|---|
| **Sprint 0** | 1 week | Inception and architecture | SRS, process model, architecture, database schema, UI wireframes, backlog |
| **Sprint 1** | 2 weeks | Secure access and shell | Login, sessions, RBAC, application layout, dashboard shell |
| **Sprint 2** | 2 weeks | Inventory | Resource CRUD, category/unit validation, derived stock status, low-stock view |
| **Sprint 3** | 2 weeks | Regions and allocations | Region CRUD, allocation CRUD, transactional stock reserve/release, search |
| **Sprint 4** | 2 weeks | Administration | User and role management, audit log, exports, filters and pagination |
| **Sprint 5** | 2 weeks | Hardening and release | Performance and security testing, accessibility fixes, deployment, final documentation |

### 2.7.4 V-Model Verification Mapping

| Development Activity | Matching Verification / Validation Activity |
|---|---|
| Requirements analysis (SRS) | Acceptance testing against Section 8 criteria |
| System architecture and API design | Integration and API contract testing |
| Detailed module design | Unit tests for services and validation rules |
| Implementation | Code review, peer review and static analysis |
| Deployment | Smoke tests, user acceptance testing and pilot review |

## 2.8 Team Organization: Democratic Decentralized Structure

### 2.8.1 Definition

DRAIE will be developed by a **democratic decentralized (egoless) team**. In
this structure:

- Every member has an equal voice in technical and planning decisions.
- There is **no permanent single leader**; a facilitator is rotated or chosen
  per sprint.
- Work is owned collectively, and any member may review or improve another
  member's work.
- Decisions are made by **consensus or consent**, not by command.
- Responsibilities are grouped by function (backend, frontend, testing,
  documentation) rather than by rank.

### 2.8.2 Why This Structure Fits DRAIE

| Reason | Explanation |
|---|---|
| Small team | Consensus is practical when the team is small and co-located |
| Shared ownership | Every member understands the whole system, reducing key-person risk |
| Motivation | Equal participation increases commitment and accountability |
| Quality | Peer review and open discussion catch defects earlier |
| Learning | The course goal is for every member to experience the full lifecycle |
| Resilience | If one member is unavailable, another can continue the work |

### 2.8.3 Functional Roles (Non-Hierarchical)

| Role | Responsibility | Notes |
|---|---|---|
| **Product liaison / facilitator** | Maintains the backlog, runs ceremonies, represents the team to the instructor | Rotates each sprint |
| **Backend developer** | API, business rules, database, security | Shared with other developers |
| **Frontend developer** | Browser UI, forms, tables, accessibility | Shared with other developers |
| **QA / test owner** | Test plan, test cases, regression runs, defect tracking | Every member writes tests |
| **Documentation owner** | SRS, README, API docs, sprint records | Rotates or is shared |
| **Configuration / release owner** | Repository, branches, builds, deployment checklist | Rotates or is shared |

### 2.8.4 Decision-Making Process

1. **Propose** — any member raises a proposal in the team channel or stand-up.
2. **Discuss** — the team collects facts, options and concerns.
3. **Consent** — the proposal is accepted when no member has a reasoned,
   substantive objection. Silence is consent.
4. **Record** — the decision, date and rationale are written in a decision log.
5. **Act** — the responsible member implements the decision and reports back.
6. **Review** — the team evaluates the outcome at the next sprint review.

If consensus cannot be reached, the team uses a **two-thirds majority vote** as
a fallback. The instructor acts as mediator only if the team remains blocked.

### 2.8.5 Communication Plan

| Event | Frequency | Duration | Purpose |
|---|---|---|---|
| Daily stand-up | Every working day | 15 minutes | Progress, blockers, plan for the day |
| Sprint planning | Start of each sprint | 1–2 hours | Select backlog items and agree on the sprint goal |
| Sprint review / demo | End of each sprint | 30–45 minutes | Demonstrate working software and collect feedback |
| Retrospective | End of each sprint | 30 minutes | Improve the team's process |
| Peer code review | Before every merge | As needed | Check correctness, security and style |
| Decision log update | When a decision is made | 5 minutes | Keep a shared record of choices |
| Instructor meeting | Weekly or as scheduled | 15–30 minutes | Report progress and resolve blockers |

### 2.8.6 Team Norms

- Treat every member's idea with respect; critique the idea, not the person.
- Share the floor so that quieter members are heard.
- No code is merged without at least one peer review.
- No member is the only person who understands a module; pair or document it.
- Update the decision log and task board before the next stand-up.
- Raise blockers early; hiding a problem is worse than reporting it late.

### 2.8.7 Advantages, Risks and Mitigations

| Advantages | Risks | Mitigation |
|---|---|---|
| High ownership and motivation | Decisions can be slow | Time-box discussions and use a two-thirds vote fallback |
| Better ideas through open discussion | Diffused responsibility | Assign an accountable owner to every task |
| Reduced key-person risk | Inconsistent coding style | Agree on standards, templates and peer review |
| Strong learning experience | Scope creep from endless debate | Freeze the sprint goal and protect the backlog |
| Transparent communication | Conflict between members | Use the conflict steps below and involve the instructor if needed |

**Conflict resolution steps:** discuss privately → raise at the stand-up →
facilitator mediates → team vote → instructor mediation. Personal attacks,
blame and silent non-cooperation are not acceptable team behaviour.

---

# 3. Functional Requirements

## 3.1 Priority Definitions

| Priority | Meaning |
|---|---|
| **Must** | Essential; the system is not acceptable without it |
| **Should** | Important; should be included if possible |
| **Could** | Desirable; may be deferred to a later release |

## 3.2 Functional Requirements Summary

| ID | Requirement | Priority |
|---|---|---|
| FR-01 | The system shall allow a registered user to sign in with username and password. | Must |
| FR-02 | The system shall reject invalid credentials with a generic error message. | Must |
| FR-03 | The system shall end the session on logout and after a defined idle period. | Must |
| FR-04 | The system shall enforce role-based permissions on every request. | Must |
| FR-05 | The system shall restrict coordinators to their assigned region. | Must |
| FR-06 | The system shall display a dashboard with resource, region, allocation and user counts. | Must |
| FR-07 | The system shall display the number of low-stock and out-of-stock resources. | Must |
| FR-08 | The system shall list low-stock resources with name, category, quantity, reorder level, region and status. | Must |
| FR-09 | The system shall allow authorized users to create a resource. | Must |
| FR-10 | The system shall allow authorized users to view and search resources. | Must |
| FR-11 | The system shall allow authorized users to update a resource. | Must |
| FR-12 | The system shall allow authorized users to delete a resource. | Must |
| FR-13 | The system shall derive resource status from quantity and reorder level. | Must |
| FR-14 | The system shall prevent negative quantity and reorder level values. | Must |
| FR-15 | The system shall ensure resource names are unique (case-insensitive). | Must |
| FR-16 | The system shall allow authorized users to create a region. | Must |
| FR-17 | The system shall allow authorized users to view and search regions. | Must |
| FR-18 | The system shall allow authorized users to update a region. | Must |
| FR-19 | The system shall allow authorized users to delete a region. | Must |
| FR-20 | The system shall ensure region names are unique (case-insensitive). | Must |
| FR-21 | The system shall allow authorized users to create an allocation. | Must |
| FR-22 | The system shall allow authorized users to view and search allocations. | Must |
| FR-23 | The system shall allow authorized users to update an allocation. | Must |
| FR-24 | The system shall allow authorized users to cancel an allocation. | Must |
| FR-25 | The system shall allow authorized users to delete an allocation. | Must |
| FR-26 | The system shall deduct stock when an active allocation is created. | Must |
| FR-27 | The system shall return stock when an active allocation is cancelled or deleted. | Must |
| FR-28 | The system shall move only the difference in stock when an allocation quantity changes. | Must |
| FR-29 | The system shall reject an allocation that requests more stock than is available. | Must |
| FR-30 | The system shall validate that an allocation references an existing resource and region. | Must |
| FR-31 | The system shall require allocation quantities greater than zero. | Must |
| FR-32 | The system shall require allocation dates in `YYYY-MM-DD` format. | Must |
| FR-33 | The system shall allow an authorized admin to create a user account. | Must |
| FR-34 | The system shall allow an authorized admin to view, update and deactivate users. | Must |
| FR-35 | The system shall ensure usernames are unique (case-insensitive). | Must |
| FR-36 | The system shall validate roles, statuses, categories, units, priorities and risk levels against allowed values. | Must |
| FR-37 | The system shall provide search over every list screen. | Should |
| FR-38 | The system shall highlight low-stock and out-of-stock rows visually. | Should |
| FR-39 | The system shall export inventory and allocation data to CSV. | Should |
| FR-40 | The system shall record an audit entry for every create, update and delete action. | Should |
| FR-41 | The system shall notify managers of newly low-stock items. | Could |
| FR-42 | The system shall provide pagination for lists longer than 50 records. | Should |
| FR-43 | The system shall provide a filter for allocations by status and priority. | Should |
| FR-44 | The system shall show a confirmation prompt before any delete action. | Must |
| FR-45 | The system shall preserve all historical allocations unless explicitly deleted by an Admin. | Should |
| FR-46 | The system shall maintain a register of organizations (tenants) with name, unique code, contact, plan and status. | Must |
| FR-47 | The system shall store an `organization_id` on every resource, region, allocation and user. | Must |
| FR-48 | The system shall return only records belonging to the signed-in user's organization. | Must |
| FR-49 | The system shall reject any read, update or delete of a record that belongs to another organization. | Must |
| FR-50 | The system shall allow only an Admin to create, update or delete an organization. | Must |
| FR-51 | The system shall allow an Admin to switch the active organization, and the whole UI shall then show that tenant's data. | Must |
| FR-52 | The system shall ensure organization names and codes are unique (case-insensitive). | Must |
| FR-53 | The system shall not allow deletion of the organization currently in use. | Must |
| FR-54 | The system shall allow resource and region names to repeat across different organizations, but not within one organization. | Must |
| FR-55 | The system shall keep usernames globally unique so sign-in remains unambiguous. | Must |
| FR-56 | The system shall count organizations on the dashboard and display an Organizations management screen. | Should |

## 3.3 Detailed Use Cases

### UC-01 — User Login

| Field | Detail |
|---|---|
| **Use Case ID** | UC-01 |
| **Actor(s)** | Admin, Manager, Coordinator, Viewer |
| **Preconditions** | The user has an active account. |
| **Trigger** | The user opens the application and selects **Sign In**. |
| **Main Flow** | 1. User enters username and password.<br>2. System validates the input format.<br>3. System verifies credentials against the stored password hash.<br>4. System checks that the account status is **Active**.<br>5. System creates a session and redirects to the dashboard. |
| **Alternate Flow A** | Invalid username or password → system shows a generic error and increments the failed-attempt counter. |
| **Alternate Flow B** | Inactive account → system shows "Account is inactive. Contact an administrator." |
| **Alternate Flow C** | Five consecutive failures → account is temporarily locked for 15 minutes. |
| **Postconditions** | A valid session exists and the dashboard is displayed. |
| **Acceptance Criteria** | Valid users reach the dashboard; invalid users cannot; no password is ever logged or displayed. |

### UC-02 — Add a Resource

| Field | Detail |
|---|---|
| **Use Case ID** | UC-02 |
| **Actor(s)** | Admin, Manager (Coordinator: update only, own region) |
| **Preconditions** | The user is signed in with permission to create resources. At least one region exists. |
| **Trigger** | The user selects **Inventory → + New**. |
| **Main Flow** | 1. System displays the resource form.<br>2. User enters name, category, quantity, unit, region and reorder level.<br>3. System validates the input and checks name uniqueness.<br>4. System derives the stock status.<br>5. System saves the resource and displays a success message.<br>6. The list refreshes and shows the new record. |
| **Alternate Flow A** | Required field empty → system marks the field and blocks saving. |
| **Alternate Flow B** | Duplicate name → system shows "A resource with this name already exists." |
| **Alternate Flow C** | Negative quantity → system shows "Quantity cannot be negative." |
| **Postconditions** | The new resource exists in the database and appears in the list. |
| **Acceptance Criteria** | A valid resource is saved; invalid data is rejected with a clear message and nothing is written. |

### UC-03 — Create an Allocation

| Field | Detail |
|---|---|
| **Use Case ID** | UC-03 |
| **Actor(s)** | Admin, Manager, Coordinator |
| **Preconditions** | The user is signed in. The resource and region exist. Sufficient stock is available. |
| **Trigger** | The user selects **Allocation → + New**. |
| **Main Flow** | 1. System displays the allocation form with resource and region choices loaded from live data.<br>2. User selects a resource, region, quantity, priority, date and status.<br>3. System validates all fields.<br>4. System verifies that the resource and region exist.<br>5. If the status is active, system deducts the requested quantity from stock.<br>6. System saves the allocation and refreshes the list.<br>7. System shows the updated stock level. |
| **Alternate Flow A** | Requested quantity exceeds available stock → system rejects the allocation and shows the available quantity. |
| **Alternate Flow B** | Invalid date → system shows "Date must be in YYYY-MM-DD format." |
| **Alternate Flow C** | Coordinator selects another region → system blocks the action. |
| **Postconditions** | The allocation is stored and stock reflects the reservation. |
| **Acceptance Criteria** | Stock can never become negative; active allocations always match the stock deducted. |

### UC-04 — Update an Allocation

| Field | Detail |
|---|---|
| **Use Case ID** | UC-04 |
| **Actor(s)** | Admin, Manager, Coordinator |
| **Preconditions** | The allocation exists and is visible to the user. |
| **Trigger** | The user selects an allocation and clicks **Edit**. |
| **Main Flow** | 1. System displays the current values.<br>2. User changes one or more fields.<br>3. System validates the merged record.<br>4. System compares the old and new records.<br>5. System reserves or releases only the difference in stock.<br>6. System saves the updated allocation. |
| **Alternate Flow A** | Status changes from active to **Cancelled** → reserved stock is returned. |
| **Alternate Flow B** | Status changes from **Cancelled** to active → stock is reserved. |
| **Alternate Flow C** | Resource is switched → the new resource is reserved first, then the old resource is released. |
| **Alternate Flow D** | Insufficient stock for an increase → the update is rejected and no stock changes. |
| **Postconditions** | The allocation and stock levels are consistent. |
| **Acceptance Criteria** | Old and new allocation states always reconcile exactly with the stock record. |

### UC-05 — Delete an Allocation

| Field | Detail |
|---|---|
| **Use Case ID** | UC-05 |
| **Actor(s)** | Admin, Manager |
| **Preconditions** | The user is signed in with delete permission. The allocation exists. |
| **Trigger** | The user selects an allocation and clicks **Delete**. |
| **Main Flow** | 1. System displays a confirmation dialog.<br>2. User confirms.<br>3. If the allocation is active, system returns its quantity to stock.<br>4. System deletes the allocation.<br>5. System refreshes the list and shows a success message. |
| **Alternate Flow A** | User cancels the dialog → nothing changes. |
| **Postconditions** | The allocation no longer exists and stock is restored. |
| **Acceptance Criteria** | No stock is lost or duplicated as a result of deletion. |

### UC-06 — View the Dashboard

| Field | Detail |
|---|---|
| **Use Case ID** | UC-06 |
| **Actor(s)** | All roles |
| **Preconditions** | The user is signed in. |
| **Trigger** | The user signs in or selects **Dashboard**. |
| **Main Flow** | 1. System counts visible resources, regions, allocations and users.<br>2. System counts low-stock and out-of-stock resources.<br>3. System lists low-stock resources.<br>4. System displays the figures in cards and the table below them. |
| **Alternate Flow A** | Coordinator → counts and lists are limited to their region. |
| **Alternate Flow B** | Data load fails → the dashboard stays usable and shows an error message. |
| **Postconditions** | The dashboard reflects the current data. |
| **Acceptance Criteria** | Dashboard numbers match the list screens for the same user and data set. |

### UC-07 — Manage Users and Roles

| Field | Detail |
|---|---|
| **Use Case ID** | UC-07 |
| **Actor(s)** | Admin |
| **Preconditions** | The user is signed in as Admin. |
| **Trigger** | The Admin selects **Users & Roles → + New / Edit / Deactivate**. |
| **Main Flow** | 1. System displays the user form.<br>2. Admin enters full name, username, role, region (for coordinators) and status.<br>3. System validates the role and username uniqueness.<br>4. System hashes the initial password (or sends an invitation).<br>5. System saves the account and records an audit entry. |
| **Alternate Flow A** | Duplicate username → system rejects the account. |
| **Alternate Flow B** | Coordinator without a region → system requires a region. |
| **Postconditions** | The account exists with the correct role and status. |
| **Acceptance Criteria** | Only Admins can create or change accounts; role changes take effect on the next request. |

### UC-08 — Search and Filter Records

| Field | Detail |
|---|---|
| **Use Case ID** | UC-08 |
| **Actor(s)** | All roles |
| **Preconditions** | The user is viewing a list screen. |
| **Trigger** | The user types in the search box or selects a filter. |
| **Main Flow** | 1. System filters the visible records on every keystroke.<br>2. Matching is case-insensitive and covers all displayed fields.<br>3. System updates the row count in the status bar. |
| **Alternate Flow A** | No matches → system shows an empty table and "0 records". |
| **Postconditions** | The table displays only matching, permitted records. |
| **Acceptance Criteria** | Search never reveals records outside the user's permission scope. |

### UC-09 — Manage Organizations and Switch Tenant

| Field | Detail |
|---|---|
| **Use Case ID** | UC-09 |
| **Actor(s)** | Admin (platform administrator); other roles may only view their own organization |
| **Preconditions** | The user is signed in. At least one organization exists. |
| **Trigger** | The Admin selects **Organizations** in the sidebar or chooses a different entry in the **Organization** selector. |
| **Main Flow** | 1. System lists every organization with name, code, contact, plan and status.<br>2. Admin creates or edits an organization, or selects another organization in the selector.<br>3. System validates the organization name and code for uniqueness.<br>4. On switch, system rebuilds the services for the chosen organization.<br>5. Every screen refreshes and now shows only that tenant's resources, regions, allocations and users.<br>6. The window title and sidebar show the active organization. |
| **Alternate Flow A** | Duplicate organization name or code → system shows "An organization with this name/code already exists." |
| **Alternate Flow B** | Admin tries to delete the organization in use → system rejects the action. |
| **Alternate Flow C** | A non-Admin tries to switch organizations → the selector is disabled and the request is rejected. |
| **Alternate Flow D** | Admin selects an inactive organization → system refuses the switch. |
| **Postconditions** | The active organization is recorded and all data shown belongs to it. |
| **Acceptance Criteria** | No record from another organization is ever visible or editable; switching organizations changes every list and the dashboard immediately. |

---

# 4. Non-Functional Requirements

## 4.1 Non-Functional Requirements Summary

| ID | Category | Requirement | Measurable Target | Priority |
|---|---|---|---|---|
| NFR-01 | Performance | Page and dashboard load time | ≤ 2 s for 95% of requests on a standard connection | Must |
| NFR-02 | Performance | CRUD operation response time | ≤ 1 s at the 95th percentile | Must |
| NFR-03 | Performance | Search/filter response | ≤ 300 ms for lists up to 10,000 records | Should |
| NFR-04 | Scalability | Support concurrent users | At least 100 concurrent users without degradation | Should |
| NFR-05 | Scalability | Data growth | Maintain performance with 100,000 allocations | Should |
| NFR-06 | Availability | Service uptime | ≥ 99.5% per month, excluding planned maintenance | Must |
| NFR-07 | Reliability | Data integrity | 100% of stock movements must be atomic; no negative stock | Must |
| NFR-08 | Reliability | Crash recovery | No committed data lost after a crash | Must |
| NFR-09 | Security | Authentication | All protected pages and API endpoints require a valid session | Must |
| NFR-10 | Security | Password storage | Argon2id or bcrypt; never plain text | Must |
| NFR-11 | Security | Transport encryption | TLS 1.2+ for all traffic | Must |
| NFR-12 | Security | Authorization | Server-side role checks on every request; no client-only checks | Must |
| NFR-13 | Security | Session timeout | Automatic logout after 30 minutes of inactivity | Must |
| NFR-14 | Security | Brute-force protection | Account lock after 5 failed attempts for 15 minutes | Must |
| NFR-15 | Security | Input validation | All input validated and sanitized on the server | Must |
| NFR-16 | Security | Protection against OWASP Top 10 | No critical vulnerabilities in the final security review | Must |
| NFR-17 | Privacy | Personal data | Only name, username, role, region and status stored; no sensitive personal data | Must |
| NFR-18 | Usability | Learnability | A new user can complete the main tasks after a 15-minute walkthrough | Should |
| NFR-19 | Usability | Error messages | Every error names the field and explains how to fix it | Must |
| NFR-20 | Usability | Consistency | Same layout, navigation and terminology on every screen | Should |
| NFR-21 | Accessibility | WCAG compliance | WCAG 2.2 Level AA for the main workflows | Should |
| NFR-22 | Accessibility | Keyboard support | All actions reachable without a mouse | Should |
| NFR-23 | Compatibility | Browser support | Latest two versions of Chrome, Edge, Firefox and Safari | Must |
| NFR-24 | Compatibility | Responsive layout | Usable from 1024 px to 1920 px width | Must |
| NFR-25 | Maintainability | Layered architecture | UI, business rules and data access separated into distinct modules | Must |
| NFR-26 | Maintainability | Automated tests | ≥ 80% statement coverage for business logic | Should |
| NFR-27 | Maintainability | Documentation | Setup, API and architecture docs kept in the repository | Must |
| NFR-28 | Portability | Deployment | Runs on Linux and Windows via containers | Should |
| NFR-29 | Backup | Database backup | Daily automated backup with 30-day retention | Must |
| NFR-30 | Recovery | Recovery point objective | ≤ 24 hours of data loss in the worst case | Should |
| NFR-31 | Recovery | Recovery time objective | Service restored within 4 hours | Should |
| NFR-32 | Auditability | Audit trail | Every create/update/delete stores user, timestamp, entity and action | Must |
| NFR-33 | Localization | Language and formats | English UI; dates in ISO format; numbers with thousands separators | Could |
| NFR-34 | Print/Export | Export formats | CSV export opens correctly in Excel and LibreOffice | Should |
| NFR-35 | Legal | Data retention | Allocation history retained for at least 3 years | Could |
| NFR-36 | Security | Tenant isolation | 0 cross-organization records returned in automated isolation tests | Must |
| NFR-37 | Security | Record ownership | 100% of operational records carry a valid `organization_id` | Must |
| NFR-38 | Performance | Organization switching | Active tenant switches and reloads all screens in ≤ 2 s | Should |
| NFR-39 | Scalability | Tenant count | Support at least 50 organizations on one installation without degradation | Should |
| NFR-40 | Reliability | Tenant deletion safety | Deleting a tenant never leaves orphan resources, regions, allocations or users | Must |

## 4.2 Performance

- The dashboard must load within **2 seconds** for 95% of requests on a 10 Mbps connection.
- List screens must render the first page of results within **1 second**.
- Search must return results within **300 milliseconds** for up to 10,000 records.
- The system must support **100 concurrent users** with no more than a 20% increase in response time.
- Image and static assets must be compressed and cached by the browser.

## 4.3 Security

- All traffic must use **HTTPS**; HTTP requests are redirected to HTTPS.
- Passwords must be hashed with **Argon2id** (preferred) or **bcrypt** with a per-user salt.
- Sessions must use secure, HTTP-only, same-site cookies (or short-lived JWT access tokens with refresh tokens).
- Every API request must be authorized on the server; hiding a button in the UI is not sufficient.
- The system must prevent SQL injection by using parameterized queries or an ORM.
- The system must escape output to prevent cross-site scripting (XSS).
- State-changing requests must be protected against cross-site request forgery (CSRF).
- Login failures must not reveal whether the username or the password was wrong.
- Accounts must lock temporarily after five consecutive failed login attempts.
- Audit logs must be append-only and must never contain passwords or tokens.
- Every query must be scoped to the signed-in user's `organization_id`; a
  record from another organization must behave as if it does not exist.
- Tenant identity must never be taken from client input alone; the server must
  derive it from the authenticated session.

## 4.4 Reliability and Availability

- The system must be available **99.5%** of the time per calendar month.
- Stock reservation and allocation writes must occur in a single database transaction.
- If a transaction fails, the database must roll back completely; partial writes are not allowed.
- The database must be backed up daily, with backups stored separately from the application server.
- A restore procedure must be documented and tested at least once per semester.
- The application must log unexpected errors with enough detail to diagnose them without exposing them to the end user.

## 4.5 Usability and Accessibility

- The interface must use a consistent sidebar, header, table and form layout.
- Destructive actions (delete, cancel) must require confirmation.
- Low-stock rows must be visually highlighted; out-of-stock rows must use a stronger warning style.
- Every form must show inline validation messages next to the offending field.
- The system must meet **WCAG 2.2 Level AA** for contrast, focus visibility and form labels.
- All functionality must be reachable by keyboard.
- The UI must remain usable at **1024 × 768** and scale cleanly to **1920 × 1080**.

## 4.6 Maintainability and Portability

- The codebase must follow a layered structure: presentation, business logic, data access.
- Business rules must be covered by automated tests.
- Configuration (database URL, secret keys, mail settings) must come from environment variables, never from committed files.
- The application must run in a Docker container on both Linux and Windows hosts.
- Public API changes must be versioned under `/api/v1`.
- Logging must use structured, machine-readable entries.

## 4.7 Data Integrity Rules

1. Resource names are unique per organization, case-insensitive.
2. Region names are unique per organization, case-insensitive.
3. Usernames are unique across the platform, case-insensitive.
4. Organization names and codes are unique, case-insensitive.
5. A resource's status is always derived:
   - `quantity <= 0` → **Out of Stock**
   - `reorder_level > 0` and `quantity <= reorder_level` → **Low**
   - otherwise → **In Stock**
6. Every operational record belongs to exactly one organization.
7. A record from another organization is invisible and immutable to the actor.
8. An allocation must reference an existing resource and an existing region,
   both in the same organization as the allocation.
9. An active allocation holds its quantity out of available stock.
10. Stock may never become negative.
11. Cancelled allocations do not hold stock.
12. Deleting an active allocation returns its stock.
13. Dates must be valid ISO dates (`YYYY-MM-DD`).
14. The active organization cannot be deleted.

---

# 5. Data Requirements

## 5.1 Data Entities

| Entity | Purpose | Key Fields |
|---|---|---|
| **Organization** | A tenant (relief company) using the platform | id, name, code, contact, plan, status |
| **Resource** | A relief item held in stock | id, name, category, quantity, unit, region, reorder_level, status, organization_id |
| **Region** | A geographic area served | id, name, district, coordinator, population, risk_level, organization_id |
| **Allocation** | A dispatch of a resource to a region | id, resource, region, quantity, priority, date, status, organization_id |
| **User** | A system account | id, name, username, role, region, status, organization_id |
| **Audit Log** | A record of important actions | id, user, action, entity, entity_id, timestamp, details |

## 5.2 Data Dictionary

### Organization

| Field | Type | Rules |
|---|---|---|
| id | Integer | Primary key, auto-increment |
| name | Text | Required, unique (case-insensitive), max 100 characters |
| code | Text | Required, unique (case-insensitive), uppercase short code, max 20 characters |
| contact | Text | Optional contact email or phone |
| plan | Enum | Basic, Standard, Enterprise (default Standard) |
| status | Enum | Active, Inactive (default Active) |

### Resource

| Field | Type | Rules |
|---|---|---|
| id | Integer | Primary key, auto-increment |
| name | Text | Required, unique per organization (case-insensitive), max 100 characters |
| category | Enum | Medicine, Food, Water, Shelter, Equipment, Clothing, Other |
| quantity | Integer | Required, ≥ 0 |
| unit | Enum | pcs, boxes, kg, liters, packs, units |
| region | Text | Required; must reference an existing region in the same organization |
| reorder_level | Integer | ≥ 0 |
| status | Enum | Derived: In Stock, Low, Out of Stock |
| organization_id | Integer | Required; references the owning organization |

### Region

| Field | Type | Rules |
|---|---|---|
| id | Integer | Primary key, auto-increment |
| name | Text | Required, unique per organization (case-insensitive), max 100 characters |
| district | Text | Optional |
| coordinator | Text | Optional; name of the assigned coordinator |
| population | Integer | ≥ 0 |
| risk_level | Enum | Low, Medium, High, Critical |
| organization_id | Integer | Required; references the owning organization |

### Allocation

| Field | Type | Rules |
|---|---|---|
| id | Integer | Primary key, auto-increment |
| resource | Text | Required; must reference an existing resource in the same organization |
| region | Text | Required; must reference an existing region in the same organization |
| quantity | Integer | Required, > 0 |
| priority | Enum | Low, Medium, High, Critical |
| date | Date | Required, `YYYY-MM-DD` |
| status | Enum | Pending, Approved, In Transit, Delivered, Cancelled |
| organization_id | Integer | Required; references the owning organization |

### User

| Field | Type | Rules |
|---|---|---|
| id | Integer | Primary key, auto-increment |
| name | Text | Required, max 100 characters |
| username | Text | Required, unique across the platform (case-insensitive), max 50 characters |
| password_hash | Text | Required; never returned by the API |
| role | Enum | Admin, Manager, Coordinator, Viewer |
| region | Text | Required for Coordinator; optional otherwise |
| status | Enum | Active, Inactive |
| organization_id | Integer | Required; references the owning organization |

### Audit Log

| Field | Type | Rules |
|---|---|---|
| id | Integer | Primary key, auto-increment |
| user_id | Integer | References the user who acted |
| action | Enum | create, update, delete, login, logout |
| entity | Text | resource, region, allocation, user |
| entity_id | Integer | The affected record |
| timestamp | DateTime | UTC time of the action |
| details | Text | Short summary; must not contain secrets |

## 5.3 Data Retention

- Active operational data is retained indefinitely.
- Deleted records are removed from the operational tables; the audit log keeps
  the history of the deletion.
- Database backups are retained for 30 days.
- Audit logs are retained for at least 3 years.

## 5.4 Sample Data

The prototype ships with representative sample data for **two organizations** to
demonstrate tenant isolation:

- **Global Relief Network (GRN)** — plan *Enterprise*, with the five regions
  (North Valley, Riverbend, Highland, Coastal Strip, Central Plains), its
  resources, allocations and users.
- **Hope Foundation (HOPE)** — plan *Standard*, with East Camp and West Camp,
  its own resources (Relief Food Packs, Medical Kits) and users.

Sample data must be clearly labelled and must never be mixed with production
data. The two organizations deliberately reuse no resource or region names
across tenants except where a test exercises the per-organization uniqueness
rule.

---

# 6. External Interface Requirements

## 6.1 User Interfaces

The web application must provide the following screens:

| Screen | Purpose | Key Elements |
|---|---|---|
| **Login** | Authenticate the user | Username, password, sign-in button, error area |
| **Organization selector** | Show and, for Admins, change the active tenant | Organization drop-down in the sidebar |
| **Dashboard** | Operational overview | Six summary cards (including Organizations), low-stock table |
| **Inventory** | Manage resources | Toolbar (New, Edit, Delete, Refresh), search box, data table |
| **Regions** | Manage regions | Toolbar, search box, data table |
| **Allocations** | Manage dispatches | Toolbar, search box, filters, data table |
| **Users & Roles** | Manage accounts | Toolbar, search box, data table |
| **Organizations** | Manage tenants | Toolbar, search box, table of name, code, contact, plan, status |
| **Record form** | Create/edit a record | Labelled fields, validation messages, Save/Cancel |
| **Confirmation dialog** | Confirm destructive actions | Warning text, Confirm/Cancel |
| **Audit log** | Review activity | Date, user, action, entity, details |

UI requirements:

- The sidebar must show the application name **DRAIE**, the active
  organization selector and the navigation items.
- The active navigation item must be highlighted.
- The status bar must report the result of the last action (for example,
  "Loaded 12 resources" or "Switched to Hope Foundation").
- When an Admin switches organization, every open screen must reload with the
  new tenant's data and the window title must show the active organization.
- Tables must be sortable, scrollable and highlight low-stock and out-of-stock rows.
- Forms must mark required fields and show validation errors inline.
- The layout must be responsive between 1024 px and 1920 px.

## 6.2 Hardware Interfaces

- No specialized hardware is required.
- The client needs a keyboard, a pointing device and a display of at least
  1024 × 768.
- The server needs standard storage and network interfaces.
- Optional: a printer for exporting reports.

## 6.3 Software Interfaces

| Interface | Description |
|---|---|
| **Database** | PostgreSQL 14+ via a connection pool; SQLite for development |
| **Web server** | Nginx or a built-in production ASGI/WSGI server |
| **Email service** | Optional SMTP service for password reset and low-stock alerts |
| **Browser** | Standard HTML5, CSS3 and JavaScript APIs |
| **Operating system** | Linux or Windows Server |
| **Container runtime** | Docker 24+ (optional but recommended) |

## 6.4 Communication Interfaces / REST API

All endpoints are versioned under `/api/v1` and require authentication except
login.

| Method | Endpoint | Purpose | Roles |
|---|---|---|---|
| POST | `/auth/login` | Sign in | Public |
| POST | `/auth/logout` | End session | Any authenticated |
| GET | `/dashboard` | Summary figures | All |
| GET | `/organizations` | List organizations (own tenant, or all for Admins) | All (scoped) |
| POST | `/organizations` | Create an organization | Admin |
| PUT | `/organizations/{id}` | Update an organization | Admin |
| DELETE | `/organizations/{id}` | Delete an organization (not the active one) | Admin |
| POST | `/organizations/{id}/activate` | Switch the active organization | Admin |
| GET | `/resources` | List/search resources | All (scoped) |
| POST | `/resources` | Create a resource | Admin, Manager |
| GET | `/resources/{id}` | Get a resource | All (scoped) |
| PUT | `/resources/{id}` | Update a resource | Admin, Manager, Coordinator (own region) |
| DELETE | `/resources/{id}` | Delete a resource | Admin, Manager |
| GET | `/regions` | List/search regions | All |
| POST | `/regions` | Create a region | Admin, Manager |
| PUT | `/regions/{id}` | Update a region | Admin, Manager |
| DELETE | `/regions/{id}` | Delete a region | Admin |
| GET | `/allocations` | List/search allocations | All (scoped) |
| POST | `/allocations` | Create an allocation | Admin, Manager, Coordinator |
| PUT | `/allocations/{id}` | Update an allocation | Admin, Manager, Coordinator (own region) |
| DELETE | `/allocations/{id}` | Delete an allocation | Admin, Manager |
| GET | `/users` | List users | All (read-only) |
| POST | `/users` | Create a user | Admin |
| PUT | `/users/{id}` | Update a user | Admin |
| DELETE | `/users/{id}` | Delete/deactivate a user | Admin |
| GET | `/audit` | View audit log | Admin |
| GET | `/exports/inventory.csv` | Export inventory | Admin, Manager |
| GET | `/exports/allocations.csv` | Export allocations | Admin, Manager |

API requirements:

- Responses use JSON with consistent field names and HTTP status codes.
- Validation errors return `400` with a field-level error list.
- Unauthenticated requests return `401`; unauthorized requests return `403`;
  missing records return `404`.
- The API must be documented with OpenAPI/Swagger.
- Tenant scope is derived from the authenticated session; a client-supplied
  `organization_id` is never trusted. Requests for records outside the session's
  organization return `404` so the existence of other tenants' data is not leaked.

---

# 7. System Constraints

1. **Regulatory:** User data must be handled according to the organization's
   data-protection policy.
2. **Security:** HTTPS is mandatory in production; secrets must not be committed.
3. **Technology:** The target stack is a Python or Node.js web backend with a
   relational database and a browser-based frontend.
4. **Compatibility:** The application must work in the browsers listed in
   Section 2.4.
5. **Deployment:** The application must be deployable on a single server or via
   containers.
6. **Budget:** The solution must rely on open-source components only.
7. **Time:** The first release must cover all **Must** requirements.
8. **Data integrity:** Stock movements and allocation writes must be transactional.
9. **Multi-tenancy:** Every operational table must carry `organization_id`, and
   no request may read or write another tenant's records.

---

# 8. Acceptance Criteria

The system will be accepted when all of the following are true:

1. An Admin can sign in and reach the dashboard.
2. An Admin can create, view, update and delete a resource, a region, an
   allocation and a user.
3. A Manager can manage resources and allocations and can create/edit regions,
   but cannot manage users.
4. A Coordinator can see and modify only their own region's resources and
   allocations, and cannot delete records.
5. A Viewer can see data but cannot modify anything.
6. Creating an active allocation deducts stock; cancelling or deleting it
   returns the exact amount.
7. Editing an allocation quantity adjusts stock by the difference only.
8. The system rejects an allocation that exceeds available stock.
9. Resource status is always derived and matches the stock numbers.
10. Duplicate resource names, region names and usernames are rejected.
11. Invalid dates and negative quantities are rejected with clear messages.
12. The dashboard counts match the list screens for the same user.
13. Low-stock and out-of-stock items are highlighted.
14. Search filters the visible records without exposing out-of-scope data.
15. All **Must** non-functional requirements are met, including HTTPS, password
    hashing, server-side authorization and session timeout.
16. Automated business-logic tests pass.
17. Audit entries exist for every create, update and delete.
18. The application loads and operates correctly at 1024 × 768.
19. An Admin can create a second organization and switch between organizations.
20. After switching, only the selected organization's resources, regions,
    allocations and users are visible; none of the other tenant's records appear.
21. A non-Admin cannot switch organizations and cannot see any other tenant's data.
22. Resource and region names may repeat across organizations but not within one.
23. Deleting the organization currently in use is rejected.
24. Automated multi-tenant isolation tests pass.

---

# 9. Traceability Matrix

| Requirement | Use Case | Module / Screen | Test Area |
|---|---|---|---|
| FR-01 – FR-03 | UC-01 | Login, session | Authentication tests |
| FR-04 – FR-05 | UC-01, UC-07 | RBAC, region scoping | Authorization tests |
| FR-06 – FR-08 | UC-06 | Dashboard | Dashboard tests |
| FR-09 – FR-15 | UC-02, UC-08 | Inventory | Inventory tests |
| FR-16 – FR-20 | UC-08 | Regions | Region tests |
| FR-21 – FR-32 | UC-03, UC-04, UC-05 | Allocations | Allocation tests |
| FR-33 – FR-36 | UC-07 | Users & Roles | User tests |
| FR-37 – FR-38 | UC-08 | All list screens | UI tests |
| FR-39 | — | Export | Export tests |
| FR-40 | — | Audit log | Audit tests |
| FR-41 | — | Notifications | Notification tests |
| FR-42 – FR-45 | UC-03, UC-05 | Lists, allocations | UI and allocation tests |
| FR-46 – FR-56 | UC-09 | Organizations, sidebar selector, dashboard | Multi-tenancy tests (`tests/test_multitenancy.py`) |

---

# 10. Future Enhancements

The following items are outside the first release but are recommended for later
versions:

1. **Map view** — display regions on an interactive map with risk levels.
2. **Demand forecasting** — suggest reorder quantities from consumption history.
3. **Mobile application** — a field app for coordinators to update allocations
   offline and sync later.
4. **SMS/email alerts** — notify managers automatically when stock becomes low.
5. **Advanced reporting** — allocation trends, region coverage and delivery
   performance dashboards.
6. **Document attachments** — attach delivery notes and photos to allocations.
7. **Two-factor authentication** — add TOTP-based second factor for Admins.
8. **Approval workflow** — require a Manager to approve critical allocations.
9. **Localization** — support Urdu and other local languages.
10. **Per-tenant branding** — let each organization set its own logo and colour theme.

---

## Sign-Off

| Role | Name | Signature | Date |
|---|---|---|---|
| Prepared By (Student) | Saad Bin Riaz |  | |
| Prepared By (Student) | Umair Hayat |  | |
| Reviewed By (Instructor) | Syed Asif Ali |  | |
| Approved By | | | |

---

*End of Software Requirements Specification — DRAIE v1.1*
