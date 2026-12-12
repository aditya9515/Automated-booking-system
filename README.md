# Event Ticket Booking System

A full-stack event ticket booking application developed for the Incubyte software engineering assessment.

The project emphasizes test-driven development, clean architecture, security and transactional consistency.

## Development Status

Currently in Stage 3 — Authentication, Checkpoint 3.1 RED, on feat/authentication.
Foundation CI passed and the foundation was merged into main, as confirmed by
the user. The existing database-timeout follow-up remains tracked in TASKS.md.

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

Checkpoint 6 migration infrastructure is verified against development and test
PostgreSQL. Shared declarative metadata and revision history are empty; only
Alembic's empty version table was introduced. Business tables remain unimplemented.

Checkpoint 7 adds a backend GitHub Actions workflow and reproducible setup
instructions. Local verification passed; hosted foundation CI subsequently
passed, as confirmed by the user.
Database timeout handling remains an open foundation task in TASKS.md.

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
| Infrastructure | Docker Compose, GitHub Actions |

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

Prerequisites: Git, uv (verified with 0.13.5), Python 3.12 and Docker Desktop
with its Linux engine running. uv can install Python using the command below.
Node.js is needed later for the frontend, which is not initialized yet.

From the repository root, install the locked backend environment:

```powershell
uv python install 3.12
Set-Location backend
uv sync --locked --python 3.12
uv lock --check
uv pip check
Set-Location ..
```

Create `.env` only if it does not already exist:

```powershell
if (-not (Test-Path -LiteralPath .env)) {
    Copy-Item -LiteralPath .env.example -Destination .env
}
```

Edit the placeholders in `.env` before starting PostgreSQL. Choose
three different local passwords and update both URL passwords to match their
corresponding variables. Use URL-safe passwords or percent-encode URL credentials.
The `.env` file is ignored by Git; keep its values out of logs and shared output.

From the repository root:

```powershell
docker compose config --quiet
docker compose up -d --wait --wait-timeout 60 db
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
`TEST_DATABASE_URL` selects isolated integration tests and test migrations; tests must not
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
logs contained none of the configured passwords. SQLAlchemy engine/session and
Alembic infrastructure are now available.

Start the application from `backend/` after installing dependencies:

```powershell
Set-Location backend
uv run --locked --env-file ../.env uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Check [health](http://127.0.0.1:8000/health) and
[OpenAPI](http://127.0.0.1:8000/openapi.json). Stop the server with Ctrl+C.
The HTTP bootstrap does not connect to PostgreSQL; database connectivity is
verified separately through integration tests and migration commands.

## Database Migrations

From `backend/`, use the same ignored root `.env` and explicitly select a target:

```powershell
uv run --locked --env-file ../.env alembic -x database=development current
uv run --locked --env-file ../.env alembic -x database=development upgrade head
uv run --locked --env-file ../.env alembic -x database=development check

uv run --locked --env-file ../.env alembic -x database=test current
uv run --locked --env-file ../.env alembic -x database=test upgrade head
uv run --locked --env-file ../.env alembic -x database=test check
```

Development selects `DATABASE_URL`; test selects `TEST_DATABASE_URL` and requires
`booking_test_user` on `booking_test`. There is no implicit default target or
development fallback. `alembic.ini` contains no database URL or credentials.

The initialized infrastructure includes `migrations/env.py`, the revision template
and an empty `versions/` directory. `heads` and `history` are empty. Upgrade and
downgrade commands were verified against this empty history; no business-schema
migration has been applied. `check` reports no differences from the empty metadata.
Offline SQL generation is available with `upgrade head --sql` for an explicit target.

Feature models will inherit `app.models.Base` and be registered in `app.models`
before generating and reviewing their feature-specific migrations. Do not use
application startup or `Base.metadata.create_all()` to provision application tables.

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

Checkpoint 7 local regression result: **22 passed, 1 warning in 1.42s**, using
a fresh Python 3.12.15 environment installed from `uv.lock` and the isolated
PostgreSQL test database. The warning is the existing Starlette/HTTPX deprecation.
Existing coverage includes commit visibility,
absence of dirty reads, no implicit commit from plain session exit, and atomic
rollback after application/database errors. Migration infrastructure was verified
separately through Alembic CLI commands; no artificial RED failures were introduced.

Checkpoint 3.1 RED: **19 expected failures, 22 passes and 1 existing warning**.
The isolated PostgreSQL database and Alembic are reachable. New tests fail because
the User model and users migration have not been implemented. No setup errors
occurred, and no authentication dependencies or application behavior were added.
Shared integration fixtures retain the existing test-database guards. The model
and migration will be implemented only after RED review and approval.

## Backend CI

[The workflow](.github/workflows/backend.yml) runs on pushes and pull requests.
One Ubuntu 24.04 job uses Python 3.12 and uv 0.13.5, installs with
`uv sync --locked`, checks the lockfile and installed dependencies, and reuses
`compose.yaml` and its initialization script. Actions are pinned to commit SHAs;
repository permissions are read-only and checkout credentials are not persisted.

Each job generates distinct disposable passwords, registers them and the test
URL for GitHub log masking, and passes them through the runner environment.
No stored repository database secrets are required. A unique Compose project
isolates each run. The existing initialization still creates both databases,
but CI migrates and tests only `booking_test` as `booking_test_user`.

The job runs test-target `upgrade head`, `check` and `current`, followed by the
complete backend suite. Cleanup removes only that CI project's containers and
volume, including after a failed verification. Do not use volume-deleting cleanup
against the local development project unless its data may be discarded.

## Foundation Verification

| Acceptance criterion | Evidence and status |
|---|---|
| Python environment and locked dependencies | Fresh Python 3.12.15 installation, imports, lockfile and dependency checks passed locally |
| Application starts; health and OpenAPI respond | Real Uvicorn HTTP smoke checks passed locally |
| Configuration and database isolation | Configuration tests pass; separate-role login, cross-database denial and volume persistence were verified in Checkpoint 4 |
| Engine, independent sessions and transaction boundaries | All 22 backend tests passed against PostgreSQL, including cleanup, visibility and rollback cases |
| Migrations execute | Test-target upgrade/check/current passed locally; metadata and revision history remain empty; both targets were verified in Checkpoint 6 |
| CI configuration | Local checks passed; hosted foundation CI and merge into main were confirmed by the user; authentication changes are not covered by that run |
| Database connection, lock and statement timeouts | Pending in TASKS.md; application-specific limits are not configured |

The local foundation exit criteria (application startup, migration execution and
runnable tests) are verified, and hosted foundation CI passed as confirmed by
the user. The existing database-timeout follow-up remains open. The workflow's
job timeout bounds CI execution only.

## Screenshots

Application screenshots will be added after frontend implementation.

## My AI Usage

### Tools Used

- ChatGPT — Requirements analysis, architectural planning and technical explanations.
- Codex — Architecture review, documentation revisions, backend foundations, PostgreSQL infrastructure, integration tests, Alembic setup, backend CI and local verification.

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
