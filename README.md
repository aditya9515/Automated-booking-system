# Event Ticket Booking System

A full-stack event ticket booking application developed for the Incubyte software engineering assessment.

The project emphasizes test-driven development, clean architecture, security and transactional consistency.

## Development Status

Currently in Stage 2 — Infrastructure and Foundation.

Checkpoint 1 is complete: the backend uses Python 3.12, a uv-managed virtual
environment and locked foundational dependencies. Interpreter compatibility,
dependency consistency, lockfile integrity and package imports have been verified.

Checkpoint 2 GREEN is verified: the application exposes a public `/health`
endpoint and its OpenAPI document. Business features have not yet been implemented.

Checkpoint 3 GREEN is verified: configuration explicitly loads and validates
`DATABASE_URL` without establishing a database connection. Health and OpenAPI
remain independent of database configuration.

Checkpoint 4 is verified: local PostgreSQL is healthy, development/test logins
and role isolation work, and committed test data survived container recreation
with the named volume. The disposable persistence probe was removed. The existing
backend suite still passes.

Checkpoint 5.1 engine integration is GREEN verified against the isolated
PostgreSQL test database using Read Committed. Checkpoint 5.2 session-management
GREEN verifies independent sessions and cleanup after normal and exceptional
exits using native SQLAlchemy session contexts. Checkpoint 5.3 verifies committed
visibility, uncommitted isolation and atomic rollback through native transaction
scopes. These transaction tests passed with the existing implementation; no
application changes were required.

Initial engineering work focuses on database transactions and constraints,
atomic seat updates, Argon2 hashing, JWT validation, role and ownership checks,
PostgreSQL concurrency tests and genuine TDD.

Other feature-specific decisions remain tracked in TASKS.md.

## Planned Features

### Customer

- Registration and login
- Upcoming event discovery
- Event search and filtering
- Ticket booking
- Personal booking history
- Booking cancellation

### Administrator

- Event creation
- Event modification
- Event deletion
- Seat availability management

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Tailwind CSS |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Authentication | JWT, Argon2 |
| Testing | Pytest, HTTPX, Vitest |
| Infrastructure | Docker Compose |

## Architecture

The application follows a layered modular monolith architecture.

Frontend → API → Services → Repositories → PostgreSQL

The design separates HTTP handling, business rules and database persistence.

PostgreSQL transactions and conditional updates are planned to protect booking consistency.

## Engineering Documentation

| Document | Purpose |
|---|---|
| SPEC.md | Requirements and business rules |
| ARCHITECTURE.md | System design and API contracts |
| DECISIONS.md | Technical decisions and trade-offs |
| TEST_PLAN.md | Testing strategy |
| TASKS.md | Implementation roadmap |
| AGENTS.md | AI development instructions |

## Local Setup

Start Docker Desktop with its Linux engine. From the repository root, create
`.env` from `.env.example` only if a local `.env` does not already exist. Choose
three different local passwords and update both URL passwords to match their
corresponding variables. Use URL-safe passwords or percent-encode URL credentials.
The `.env` file is ignored by Git; keep its values out of logs and shared output.

```powershell
docker compose config --quiet
docker compose up -d --wait db
docker compose ps
```

The `db` service uses `postgres:18.7-bookworm` and binds only to `127.0.0.1:5432`.
Its named volume stores data at `/var/lib/postgresql`.

| Purpose | Database | Login role |
|---|---|---|
| Development | booking | booking_user |
| Integration tests | booking_test | booking_test_user |

Both application roles are non-superusers and have no connection privileges on
the other's database. The `postgres` bootstrap administrator is for provisioning.
`TEST_DATABASE_URL` is reserved for later integration-test setup; tests must not
fall back to `DATABASE_URL` for database cleanup.

Initialization runs only with an empty volume. Editing `.env` does not change
existing database passwords. If initialization fails, inspect the error before
restarting: scripts do not automatically resume against a partially initialized
volume. `docker compose down` preserves data; volume deletion removes both databases.

The initialization script uses LF line endings, enforced by `.gitattributes`,
and supports Docker sourcing it without executable permissions on Windows mounts.
It reads passwords from environment variables without echoing them and disables
statement logging for its password-setting session.

Compose reads `.env` for interpolation. The application configuration loader
still reads only its process environment and does not automatically load `.env`.
Live verification passed for own-database TCP logins, non-superuser roles,
cross-database rejection and persistence across container recreation. Container
logs contained none of the configured passwords. SQLAlchemy and migration setup
follow later.

Planned prerequisites:

- Python
- uv
- Node.js
- Docker
- Git

## Running Tests

With PostgreSQL running and local `.env` configured, run the full suite from `backend/`:

```powershell
uv run --locked --env-file ../.env python -m pytest -v
```

Integration tests explicitly require `TEST_DATABASE_URL` for `booking_test_user`
on `booking_test`; they never fall back to the development URL. SQLAlchemy URL
objects mask passwords in their representation. To run only the existing
application/configuration checks without Docker:

```powershell
uv run --locked python -m pytest tests/test_application.py tests/test_config.py -v
```

Checkpoint 5.3 verification result: all 22 tests passed, with the existing
Starlette/HTTPX deprecation warning. The four new transaction cases passed on
their first run using the existing engine/session factory. They verify commit
visibility, absence of dirty reads, no implicit commit from plain session exit,
and complete rollback after application/database errors. Disposable probe-table
cleanup was verified. No artificial RED failure or application change was introduced.

## Screenshots

Application screenshots will be added after frontend implementation.

## My AI Usage

### Tools Used

- ChatGPT — Requirements analysis, architectural planning and technical explanations.
- Codex — Architecture review, documentation revisions, backend environment setup, application bootstrap and configuration tests and implementation, and local PostgreSQL infrastructure files and static verification.

### Usage Approach

AI is used as a collaborative engineering tool. Architectural decisions and generated implementations are reviewed before acceptance.

Implementation will follow genuine TDD, with user-approved commits and the assessment-required AI attribution.

The supplied ChatGPT conversation share link is recorded in
[prompts/chatgpt/share-links.txt](prompts/chatgpt/share-links.txt). This Codex chat's
immutable public share link is recorded in
[prompts/codex/share-links.txt](prompts/codex/share-links.txt). The ChatGPT link's
accessibility and complete coverage of all assessment sessions remain pending
verification in TASKS.md. Later exchanges require an updated history record.

### Reflection

To be completed after implementation, based on actual development experience.

## Technical Trade-offs

The project prioritizes correctness, maintainability and reproducibility over distributed scalability.

Additional infrastructure will be introduced only when justified by the requirements.

## Test Report

Actual test results will be documented before submission.
