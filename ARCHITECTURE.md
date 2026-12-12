# System Architecture

## 1. Architectural Style

Layered modular monolith.

The application consists of a React frontend, a FastAPI backend and a PostgreSQL database.

The backend contains authentication, event management and booking management modules within a single deployable application.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Styling | Tailwind CSS |
| Backend | Python, FastAPI |
| Validation | Pydantic |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Authentication | JWT, Argon2 |
| Dependency management | uv |
| Infrastructure | Docker Compose |
| Testing | Pytest, HTTPX, Vitest |
| CI | GitHub Actions |

Detailed justifications are recorded in DECISIONS.md.

## 3. High-Level Architecture

```mermaid
flowchart TD
    UI[React Frontend]
    API[FastAPI Routes]
    AUTH[Authentication Dependencies]
    SVC[Application Services]
    REPO[Repositories]
    DB[(PostgreSQL)]

    UI --> API
    API --> AUTH
    API --> SVC
    AUTH --> REPO
    SVC --> REPO
    REPO --> DB
```

## 4. Component Responsibilities

| Component | Responsibility |
|---|---|
| API | HTTP handling and response mapping |
| Schemas | Input validation and serialization |
| Authentication | Verify identity and permissions |
| Services | Business rules and transaction coordination |
| Repositories | Database queries and persistence |
| Models | Persistent entities and constraints |
| Core | Configuration, database and security utilities |

Dependency direction:

API → Services → Repositories → Database

Services must not depend on HTTP request objects or JWT implementation details.

Repositories must not independently commit transactions coordinated by services.

Each write operation has one service-owned transaction shared by its repositories.
The service controls commit and rollback; repositories do not commit independently.
Sessions are closed when their scope ends.

Authentication uses a short read scope separate from the service-owned write
transaction. Services receive verified identity rather than tokens or
session-bound user objects.

Route dependencies enforce authentication and administrator access. Services
enforce booking ownership using the verified user ID.

## 5. Proposed Directory Structure

```text
event-ticket-booking/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── auth.py
│   │   │   ├── events.py
│   │   │   └── bookings.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   └── security.py
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── repositories/
│   │   ├── dependencies.py
│   │   └── main.py
│   ├── migrations/
│   ├── tests/
│   │   ├── unit/
│   │   └── integration/
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── features/
│   │   ├── pages/
│   │   └── App.tsx
│   └── package.json
├── prompts/
├── docs/screenshots/
├── compose.yaml
├── .env.example
└── Planning documentation
```

Create files only when required by an implementation task.

## 6. Database Schema

### Users

| Field | Type | Constraint |
|---|---|---|
| id | BIGINT | Primary key |
| email | VARCHAR | Unique, not null |
| password_hash | TEXT | Not null |
| role | VARCHAR | Customer or admin |
| created_at | TIMESTAMPTZ | Not null |

### Events

| Field | Type | Constraint |
|---|---|---|
| id | BIGINT | Primary key |
| event_code | VARCHAR | Unique, not null |
| name | VARCHAR | Not null |
| venue | VARCHAR | Not null |
| category | VARCHAR | Not null |
| starts_at | TIMESTAMPTZ | Not null |
| ticket_price | NUMERIC(12,2) | Non-negative |
| seats_available | INTEGER | Non-negative |

### Bookings

| Field | Type | Constraint |
|---|---|---|
| id | BIGINT | Primary key |
| user_id | BIGINT | Foreign key |
| event_id | BIGINT | Foreign key |
| ticket_count | INTEGER | Greater than zero |
| total_price | NUMERIC(22,2) | Non-negative |
| booked_at | TIMESTAMPTZ | Not null |
| status | VARCHAR | Confirmed or cancelled |

All required fields are non-null.

Primary keys are database-generated. Database constraints enforce required
fields, unique emails and event codes, valid roles and booking statuses,
positive ticket counts, and non-negative prices, totals and seat availability.

Stored roles are `customer` and `admin`; booking statuses are `confirmed`
and `cancelled`. Foreign keys preserve referenced users, events and booking
history rather than cascading deletion.

Money uses Decimal arithmetic and the documented NUMERIC columns.
Constraints supplement application validation; violations are translated into
meaningful errors after rollback.

### Entity Relationships

```mermaid
erDiagram
    USERS ||--o{ BOOKINGS : creates
    EVENTS ||--o{ BOOKINGS : receives
```

### Initial Indexes

- Unique index on users.email.
- Unique index on events.event_code.
- Index on events.starts_at.
- Index on bookings.user_id.
- Index on bookings.event_id.

Additional indexes require evidence from query behavior.

## 7. API Contracts

Bootstrap endpoints are public: `GET /health` returns `200` with
`{"status": "ok"}` as a liveness check without database connectivity;
`GET /openapi.json` returns `200` with the OpenAPI document, including `GET /health`.
The application entry point is `app.main:app`.

| Method | Endpoint | Access | Success |
|---|---|---|---|
| POST | /api/auth/register | Public | 201 |
| POST | /api/auth/login | Public | 200 |
| POST | /api/events | Admin | 201 |
| GET | /api/events | Authenticated | 200 |
| GET | /api/events/search | Authenticated | 200 |
| PUT | /api/events/:id | Admin | 200 |
| DELETE | /api/events/:id | Admin | 204 |
| POST | /api/events/:id/add-seats | Admin | 200 |
| POST | /api/events/:id/book | Authenticated | 201 |
| GET | /api/bookings/me | Authenticated | 200 |
| POST | /api/bookings/:id/cancel | Authenticated owner | 200 |

### Booking Request

```json
{
  "tickets": 2
}
```

### Booking Response

```json
{
  "id": 501,
  "event_id": 101,
  "ticket_count": 2,
  "total_price": "1000.00",
  "status": "confirmed"
}
```

The add-seats request uses `{"seats": 50}`, as required by the assessment.
Ordinary event updates exclude direct replacement of `seats_available`.

Complete each endpoint's remaining contract before its RED tests.

## 8. Authentication Flow

```mermaid
sequenceDiagram
    participant UI as Frontend
    participant API as FastAPI
    participant DB as PostgreSQL

    UI->>API: Email and password
    API->>DB: Retrieve user
    DB-->>API: User ID and password hash
    API->>API: Verify password
    API-->>UI: Signed JWT
    UI->>API: Protected request with JWT
    API->>API: Verify signature and expiration
    API->>DB: Retrieve current user
    API-->>UI: Authorized response
```

The backend derives user identity from the verified token.

The frontend never supplies a trusted user ID.

Registration always creates a customer and hashes the password using Argon2.
Login verifies the stored hash before issuing a short-lived signed JWT.

Token validation uses the configured allowed signing algorithm, requires a valid
user subject and expiration, and rejects tokens whose user no longer exists.
Permissions use the current database role rather than client-supplied roles.

Token lifetime, frontend storage and administrator-provisioning details are
resolved before their respective features are implemented.

## 9. Booking Transaction

Related requirements: FR-09, NFR-03, NFR-04.

1. Authenticate the user and validate the ticket quantity.
2. Begin a service-owned database transaction.
3. Deduct seats using an atomic conditional update that requires sufficient availability.
4. While holding the event lock, check eligibility against fresh database time.
   Reject an event at or after its start time, including after a lock wait.
5. Calculate the total from the price returned by the seat update and insert a confirmed booking.
6. Commit both changes together; roll back on rejection or failure.

PostgreSQL coordinates conflicting updates. No process-local or distributed
application lock is required. Read Committed is the initial isolation level.

The precise SQL is refined during booking TDD. Transaction-start time alone
must not determine eligibility.

## 10. Cancellation Transaction

Related requirements: FR-11, NFR-05, NFR-06.

1. Identify the authenticated user.
2. Begin a service-owned transaction.
3. Acquire the event lock before the booking lock when both are required.
4. Verify ownership, confirmed status and eligibility using fresh database time.
5. Transition the booking from confirmed to cancelled and atomically increment available seats.
6. Commit together; roll back both changes on failure.

Concurrent requests must allow only one successful cancellation and restoration.
Seat additions also use atomic increments rather than read-modify-write logic.

Booking, cancellation and event mutations use compatible event-row coordination.
Checks affected by concurrent event changes occur while the relevant lock is held.
Detailed mutation policies and SQL are finalized during the relevant feature's TDD.

## 11. Error Handling

| Status | Meaning |
|---|---|
| 400 | Invalid business operation |
| 401 | Missing or invalid authentication |
| 403 | Insufficient permissions |
| 404 | Resource not found |
| 409 | Conflict with current resource state |
| 422 | Request validation failure |
| 500 | Unexpected application failure |
| 503 | Temporary dependency failure |

Do not expose database errors, credentials or internal stack traces to clients.

## 12. Infrastructure

Local development:

- PostgreSQL runs through Docker Compose.
- FastAPI runs through uv.
- React runs through Vite.
- Environment variables provide configuration.
- Alembic manages database migrations.

Checkpoint 4 uses one `db` service pinned to `postgres:18.7-bookworm`, with a named
volume and a port bound to `127.0.0.1:5432`. Initialization creates `booking` and
`booking_test`, owned by separate non-superuser roles. Public database privileges
are revoked so neither application role can connect to the other's database.
The bootstrap administrator is reserved for provisioning. Passwords stay in the
ignored local `.env`; no application connectivity is introduced by this checkpoint.

Checkpoint 3 configuration reads a required `DATABASE_URL` from the environment.
It must be a valid PostgreSQL URL compatible with the approved Psycopg driver.
Missing, empty or invalid values raise `ValueError` identifying `DATABASE_URL`
without exposing credentials. Configuration is loaded explicitly; application
import, `/health` and `/openapi.json` do not require valid database configuration.
This checkpoint does not establish a database connection or add dependencies.

Checkpoint 5 proceeds through engine connectivity, session lifecycle and then
transaction-boundary verification. The engine builder accepts an explicit
connection URL and uses synchronous SQLAlchemy/Psycopg with Read Committed.
Engine/session creation is explicit, preserving configuration-independent
application import, health and OpenAPI. Integration tests require
`TEST_DATABASE_URL` for `booking_test_user` on `booking_test`, with no fallback
to the development URL. Initial engine verification makes read-only queries;
business models, migrations and startup wiring remain outside this step.

Checkpoint 5.2 uses an engine-bound SQLAlchemy `sessionmaker` returned by
`create_session_factory(engine)`. Each call creates an independent session.
Native session context managers close sessions and release checked-out
connections on normal exit and exceptions, with errors propagated to the caller.
There is no shared global session or custom transaction wrapper. Explicit
service-owned commit/rollback verification is covered by Checkpoint 5.3.

Checkpoint 5.3 verifies caller-owned write scopes using the existing
`session_factory.begin()` API: successful scope exit commits, while an exception
escaping the scope rolls back all its changes. Plain `session_factory()` scopes
do not commit on exit. Visibility is checked through simultaneous sessions on
distinct PostgreSQL connections. Uniquely named, disposable Core test tables
are created only after checking the test database identity and dropped during
fixture teardown; no business models or migrations are introduced.

Checkpoint 6 initializes Alembic under `backend/migrations`, with credentials
supplied through the existing `Settings` validation and engine builder rather
than `alembic.ini`. Database commands require `-x database=development` for
`DATABASE_URL` or `-x database=test` for `TEST_DATABASE_URL`. The test target
requires the isolated test role/database and never falls back to development.
Online execution disposes its engine; offline mode emits SQL without connecting.
`app.models.Base` is an empty SQLAlchemy declarative base whose metadata is
supplied to Alembic. Future feature models must inherit it and be registered in
`app.models` before autogeneration. No revision files, business tables or
application-startup schema creation are introduced at this checkpoint.

Checkpoint 7 uses one GitHub Actions backend job with Python 3.12, uv and the
existing lockfile. CI reuses Compose initialization with a unique project and
disposable, masked credentials. Only the isolated test database is migrated and
tested. Migration checks precede the complete backend suite, and cleanup removes
the CI project's containers and volume. No deployment pipeline is introduced.

Production deployment is optional.

## 13. Open Architectural Questions

- Frontend access-token storage strategy.
- Exact event deletion policy.
- Administrator provisioning procedure.
- Event-edit and deletion behavior when booking records exist.
- Whether event listings require pagination.
- Final request and response schemas.
- Currency convention and monetary limits.
