# Event Ticket Booking System

A full-stack event ticket booking application developed for the Incubyte software engineering assessment.

The project emphasizes test-driven development, clean architecture, security and transactional consistency.

## Development Status

Stages 1–7 are implemented and merged into main at
`4cfbd6c79ccb7413bba2b42f3409b75efe2a39ec`. Stage 8 verification is on
`chore/final-verification`. All 11 required endpoints, plus the approved identity
endpoint, are implemented. A fresh isolated setup verified **353 backend tests**
and **36 frontend tests**, migrations, TypeScript, lint, production build and
real Edge/FastAPI/PostgreSQL journeys.

Hosted [Backend tests run 49059823334](https://github.com/aditya9515/Automated-booking-system/actions/runs/49059823334)
passed at that exact main SHA: 353 tests, one known warning, and no Alembic metadata
differences. Frontend checks were verified locally; the workflow has no frontend
job. Earlier checkpoint results below are historical, including statements that
CI was unverified at those checkpoints; this paragraph supersedes their current
status. No push or merge of final-verification changes is claimed.

All 15 known historical attribution-formatting defects are repaired and verified
locally. Final publication is withheld pending separate approval and the disclosed
history/privacy review; no hosted CI is claimed for the unpublished rewritten SHA. See [conversation coverage](prompts/README.md),
[commit audit](docs/COMMIT_ATTRIBUTION_AUDIT.md) and
[submission readiness](docs/SUBMISSION_READINESS.md). Database timeouts remain an
open follow-up in TASKS.md. No additional functionality was added during the audit.

Checkpoint 1 is complete: the backend uses Python 3.12, a uv-managed virtual
environment and locked foundational dependencies. Interpreter compatibility,
dependency consistency, lockfile integrity and package imports have been verified.

Checkpoint 2 GREEN is verified: the application exposes a public `/health`
endpoint and its OpenAPI document independently of database configuration.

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
PostgreSQL. It initially introduced only Alembic bookkeeping. Checkpoint 3.1 adds
User and its migration; Checkpoint 4.1 adds Event and an events-only migration.
Stages 5–6 add Booking and revision 93c03a9f2841. Verification restores the starting test
migration state; development is not migrated automatically.

Checkpoint 7 adds a backend GitHub Actions workflow and reproducible setup
instructions. Local verification passed; hosted foundation CI subsequently
passed, as confirmed by the user.
Database timeout handling remains an open foundation task in TASKS.md.

Initial engineering work focuses on database transactions and constraints,
atomic seat updates, Argon2 hashing, JWT validation, role and ownership checks,
PostgreSQL concurrency tests and genuine TDD.

Other feature-specific decisions remain tracked in TASKS.md.

Approved event contracts use INR as the single currency, Decimal/NUMERIC(12,2)
prices, case-sensitive trimmed codes and timezone-aware timestamps. Discovery
is authenticated, upcoming-only and database-filtered; mutations are admin-only.
Ordinary PUT cannot replace availability, and seat addition is atomic. Events
with any booking history cannot be deleted or rescheduled; booking-dependent
enforcement is implemented in Stages 5–6. See SPEC.md and
ARCHITECTURE.md for the approved contracts and TASKS.md for Checkpoints 4.1–4.7.

Verification notes below retain historical checkpoint results. Earlier statements
that hosted authentication CI was unverified are superseded by the merged Stage 3
run linked above; complete AI conversation-history coverage remains separately open.

Checkpoint 4.1 RED adds 26 PostgreSQL event-schema cases without an Event model
or migration. The focused run records 26 intended missing-table/model/migration
failures in 58.92s, with no collection/setup errors; the pre-change baseline is
182 passes and the existing warning in 348.39s. The complete RED run records
26 expected failures, 182 passes and one existing warning in 409.14s, with no
collection/setup errors. All failures belong to the new event module. Final
cleanup restores the original base revision and leaves no test users/events.
RED was approved and committed as 1adad9b. GREEN supplies Event, model registration
and revision 8603ba82aac8 after users. All 26 unchanged event cases pass in 76.20s,
including identity, price/availability constraints, timezone persistence, metadata
comparison and a migration round-trip preserving user records. Independent
Alembic upgrade/downgrade/re-upgrade and check also pass and restore the original
base state. Complete GREEN: **208 passed, 1 known Starlette/HTTPX warning in
426.13s**, compared with RED's 26 failures and 182 passes. Final cleanup restores
the original base revision and leaves no test users/events. Approved tests,
the users migration and dependencies remain unchanged. No database timeout
failures occurred; the local full suite takes about seven minutes. The existing
timeout follow-up remains open. GREEN was approved and committed; the latest
Stage 4 verification above supersedes this historical checkpoint result.

Implemented event API: POST /api/events (admin, 201); GET /api/events and
GET /api/events/search (authenticated, 200); PUT /api/events/{id} (admin, 200);
DELETE /api/events/{id} (admin, 204); POST /api/events/{id}/add-seats (admin, 200).
Search supports name, venue, category, date_from, date_to, min_price and max_price.
Invalid inputs return 422; missing mutation targets return 404; duplicate codes
and seat-capacity overflow return 409. Persistence failures roll back and return
safe JSON errors. Booking-dependent deletion/rescheduling restrictions are now enforced. See TASKS.md for commit pairs and follow-ups.

## Implemented Features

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

PostgreSQL transactions and conditional updates protect booking consistency.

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
Node.js is required for the implemented frontend; see Frontend Setup and Integration below.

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

Before using login or protected routes, set `JWT_SIGNING_SECRET` in the ignored `.env` to a value
generated from at least 32 cryptographically random bytes, for example with
Python's `secrets.token_hex(32)` or `secrets.token_urlsafe(32)`. The example leaves
this value blank intentionally. Runtime checks reject missing/blank keys and keys
shorter than 32 UTF-8 bytes; they cannot prove randomness. Do not share or log the
generated value. Registration, migrations, health and OpenAPI do not require it.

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

Apply development migrations before using registration or login, then start the application
from `backend/` after installing dependencies:

```powershell
Set-Location backend
uv run --locked --env-file ../.env alembic -x database=development upgrade head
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

The migration infrastructure includes `migrations/env.py`, the revision template
and three revisions: `bf9ca0d07a7f_create_users.py`,
`8603ba82aac8_create_events.py`, and `93c03a9f2841_create_bookings.py`.
The events revision creates only events and its constraints/indexes; downgrading it leaves users and their records intact. Upgrade, downgrade
and re-upgrade were verified on the isolated test database. At head, `check`
reports no differences from registered metadata.
Offline SQL generation is available with `upgrade head --sql` for an explicit target.

User, Event and Booking inherit `app.models.Base` and are registered in `app.models`; future models
follow the same approach before migration generation and review. Do not use
application startup or `Base.metadata.create_all()` to provision application tables.
Tests temporarily migrate the isolated database and restore its starting revision.
Checkpoint 3.1 cleanup restored it to base; development was not migrated. Run
`upgrade head` before checking a database that is still at base.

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
These failures established the missing model/migration behavior without setup
errors. After approved GREEN implementation, the unchanged user tests report
**19 passed in 2.61s**; the complete suite reports **41 passed, 1 warning in 3.24s**.
The warning is the existing Starlette/HTTPX deprecation. Explicit Alembic
upgrade/downgrade/re-upgrade, check and metadata comparison passed against the
isolated PostgreSQL test database. That checkpoint added no dependencies or
password/authentication functionality.
The CI-style local run, starting at head without DATABASE_URL, also passed all
41 cases with the existing warning and preserved head without test rows. Outer
cleanup then restored base. This is local evidence, not a hosted Actions result.

Checkpoint 3.2 RED established **26 expected missing-module failures** while all
41 earlier cases passed. GREEN implements the three security functions and locks
**argon2-cffi 25.1.0** with its native dependencies, preserving earlier package
versions. The unchanged focused tests report **26 passed in 2.12s**; the full
PostgreSQL-backed suite reports **67 passed, 1 existing warning in 5.07s**.
Lockfile and dependency consistency checks pass. Hosted CI has not been verified
for this checkpoint. Run the focused tests from backend/ without Docker or a
database environment:

```powershell
uv run --locked python -m pytest tests/unit/test_passwords.py -v
```

The helpers preserve passwords exactly. A separate validator checks
the 15–128-character creation policy at registration/administrator boundaries;
raw hashing and verification remain able to handle existing valid credentials.
Registration applies the validator at its request boundary; login verifies raw
credentials without reapplying it. Administrator provisioning was outside this
checkpoint and is now complete in Checkpoint 3.8. Hashing uses the
library's supported Argon2id defaults and automatic random salts. Verification
maps documented mismatch/invalid-hash failures to False without logging secrets.

Checkpoint 3.3 RED established **22 expected failures and 67 passes**. GREEN
implements registration without changing tests: the focused run reports
**22 passed, 1 known warning in 8.83s**; the full suite reports
**89 passed, 1 known warning in 12.01s**. The warning remains the existing
Starlette/HTTPX deprecation. Email-validator 2.4.0 and required dnspython are locked,
preserving earlier package versions; lockfile/dependency checks pass. Hosted CI
has not been verified for this checkpoint.

The public contract is 201 with id/email/customer role, redacted 422
validation errors, 409 for duplicate canonical email and a generic 500 for other
persistence failures. The tests verify rollback, repository non-commit and an
actual PostgreSQL uniqueness lock wait resulting in exactly one customer.
Validation redaction is local to the authentication router (shared with login in
Checkpoint 3.4); other validation and global exception handlers retain their existing
behavior. Checkpoint 3.4 replaces the original request-scoped engines with approved
application-lifespan ownership under ADR-012. Models and migrations are unchanged.
Verification cleanup restored the test database to its original base revision
with no registration data remaining; development was not migrated.
Run the focused tests from backend/ with PostgreSQL:

```powershell
uv run --locked --env-file ../.env python -m pytest tests/integration/test_registration.py -v
```

Checkpoint 3.4 combines login and JWT issuance. RED tests specify normalized
email lookup, unchanged password verification without creation-length limits,
generic 401 errors, redacted 422 errors and secure HS256 issuance with a 30-minute
expiration. RED recorded **30 expected failures, 89 passes and 1 known warning**,
without collection/setup errors, including the original per-request engine defect.

Approved GREEN implements these contracts without changing tests. PyJWT **2.15.1**
is locked with earlier package versions preserved. The focused run reports
**30 passed, 1 known warning in 3.19s**; the complete PostgreSQL-backed suite reports
**119 passed, 1 known warning in 9.49s**. All 22 registration cases remain passing,
including coordinated duplicate registration and rollback. Lockfile/dependency
checks pass. JWT claims contain only the verified user ID as string sub and UTC
exp; issuance uses fixed HS256 and masked, explicitly loaded signing settings.
Credentials, signing keys and tokens are excluded from errors and application logs.

Missing accounts verify against a process-local random dummy Argon2id hash,
avoiding an unnecessary fast path compared with wrong passwords; this does not
guarantee constant time. A local PostgreSQL probe confirms both verification paths
and connection cleanup. Approved ADR-012 now reuses one lazily initialized engine
and session factory per application lifespan, with independent service-owned
sessions and shutdown disposal. The lifecycle test and a concurrent-initialization
probe pass, including fresh resources on a subsequent lifespan. Health/OpenAPI
remain independent of database/JWT configuration. Test cleanup restores the original
migration state; development is unchanged. Token validation is covered in
Checkpoint 3.6 and administrator authorization in 3.7; provisioning is complete in 3.8.
Hosted CI was not yet verified at Checkpoint 3.4; merged Stage 3 CI is now verified
above. The database-timeout follow-up remains open.

Run the focused tests from backend/ with PostgreSQL:

```powershell
uv run --locked --env-file ../.env python -m pytest tests/integration/test_login.py tests/unit/test_jwt_issuance.py tests/unit/test_database_lifecycle.py -v
```

Checkpoint 3.6 defines JWT validation and current-user identification. Numbering
follows TASKS.md: the former separate 3.5 login scope was combined into 3.4.
New tests require bearer extraction, fixed HS256 validation, required valid subject
and expiration, generic 401/Bearer responses, rejection of deleted users, and current
roles read from PostgreSQL. They also specify independent authentication read
sessions, no implicit commit of service writes, and cleanup after database errors.
The protected route exists only inside the test fixture, not in the application.

RED results: **35 expected failures, 1 known warning in 2.94s** focused;
**35 failed, 119 passed, 1 known warning in 11.28s** for the complete suite.
The 18 decoder and 17 identity cases failed only because decode_access_token,
get_current_user and get_user_by_id were absent, without collection/setup errors.

Approved GREEN implements these three functions without changing tests or adding
dependencies. Focused execution reports **35 passed, 1 known warning in 2.22s**;
the complete PostgreSQL-backed suite reports **154 passed, 1 known warning in
11.59s**. All registration, login and lifecycle regressions remain passing.
Authentication returns only the database ID/current role after closing its read
session. Tests confirm separate PostgreSQL connections, no dirty reads or implicit
commits, caller rollback, and cleanup/recovery after lookup errors. Invalid tokens
return generic 401/Bearer responses; database and configuration failures remain
server errors. Local configuration and claim-boundary probes pass without secret
disclosure. No production test endpoint, model or migration was added. Test cleanup
restores the starting database state; development is unchanged. Hosted CI has not
been verified for this checkpoint. Database timeout handling remains open.

Run the focused tests from backend/ with PostgreSQL:

```powershell
uv run --locked --env-file ../.env python -m pytest tests/unit/test_jwt_validation.py tests/integration/test_current_user.py -v
```

Checkpoint 3.7 defines a reusable administrator authorization dependency on top of
get_current_user. Its nine new integration cases require admin success, customer
403 responses, preserved 401/Bearer authentication failures, resistance to supplied
role/identity claims, current database roles after changes, and released read
sessions. A dependency override also checks separation from authentication work.
All routes and administrator users added here belong to test fixtures only;
administrator provisioning remains Checkpoint 3.8.

Focused RED execution reports **9 expected failures, 1 known warning in 3.08s**;
the complete suite reports **9 failed, 154 passed, 1 known warning in 12.53s**.
Every new failure was a test-body ImportError for missing require_admin, with no
collection/setup errors. Docker Desktop and the existing database container were
started before RED verification.

Approved GREEN appends require_admin to the existing dependency module without
moving or refactoring existing code. Focused execution reports **9 passed, 1 known
warning in 2.02s**; the complete suite reports **163 passed, 1 known warning in
12.07s**. Tests verify database-derived roles, blocked handlers, preserved 401/Bearer
responses, customer 403 responses, role changes and authentication dependency reuse.
Connections are released before authorized handlers and after denied requests.
All existing authentication, transaction and lifecycle regressions remain passing.
Approved tests, dependencies, models and migrations are unchanged. No production
endpoint or provisioning functionality was added. Test cleanup restores the original
database state; development is unchanged. GREEN was subsequently approved;
merged Stage 3 CI is now verified above. Database timeout handling remains tracked in TASKS.md.

Run the focused tests from backend/ with PostgreSQL:

```powershell
uv run --locked --env-file ../.env python -m pytest tests/integration/test_admin_authorization.py -v
```

Checkpoint 3.8 implements local administrator provisioning. From backend/, use the
ignored root .env's
DATABASE_URL against an already migrated database, with no JWT secret required:

```powershell
uv run --locked --env-file ../.env python -m app.create_admin --email admin@example.com
```

Only a trusted local operator with the intended database credentials should run it.
The password is requested once through hidden getpass input, never a command
argument. Unavailable hidden input must stop the command rather than fall back to
echo. Shared registration validation preserves email/password rules; a dedicated
fixed-admin service owns one transaction and rejects duplicate accounts without
changing or promoting them. Public registration stays customer-only; no HTTP
provisioning endpoint is exposed. Native CLI exits are 0 for creation/help, 2 for
invalid arguments/input, and 1 for duplicate accounts or operational/input failures.
The CLI prints only safe messages and disposes its engine after use.

RED added seven CLI unit and eleven PostgreSQL integration cases, including hashing,
canonical storage, input rejection, duplicate preservation, rollback, safe errors
and subsequent login. Focused execution reports **18 expected failures, 1 known
warning in 1.60s**; the complete suite reports **18 failed, 163 passed, 1 known
warning in 11.36s**. Seventeen failures were missing-module imports and one was the
absent Python module --help entrypoint. There were no collection/setup errors.
Those RED failures preceded implementation. Approved GREEN adds app/create_admin.py
and appends provision_admin to the existing auth service, without moving or
refactoring existing code. Focused execution reports **18 passed, 1 known warning
in 3.02s**; the complete suite reports **181 passed, 1 known warning in 14.37s**.
Tests verify hashing/validation, unchanged duplicate accounts, native transaction
rollback, engine disposal, safe errors and subsequent administrator login.

Actual module help exits 0 without settings. Password/role arguments and malformed
help values exit 2 without disclosing supplied values; native getpass fallback is
refused with exit 1. A Windows terminal/PTY check hides a synthetic password and
returns invalid-email exit 2 before database work, creating no development account.
Approved tests, dependencies, models and migrations remain unchanged. Database
cleanup restores the original state; development is unchanged. These are local
results for the observed Windows environment. Checkpoint 3.8 was subsequently
approved and merged, with hosted Stage 3 CI verified above. Database timeout
handling remains open in TASKS.md; current Stage 4 RED status appears above.

Checkpoint 3.8 completion is approved. The 14 Stage 3 attribution corrections are
also complete, with exactly two empty lines before each canonical Codex trailer;
source trees and RED/GREEN history are preserved. TASKS.md uses the rewritten hashes.

Stage 3 close-out adds one RED regression for unsupported signing-key material.
With valid credentials, login must return JSON {"detail": "Unable to log in."}
with status 500, without exposing credentials or returning a Bearer challenge.
RED recorded **1 expected failure, 1 known warning in 1.24s** focused and
**1 failed, 181 passed, 1 known warning in 13.68s** for the complete suite. The failure
was text/plain instead of application/json. Approved GREEN adds one InvalidKeyError
import and extends the existing login server-error exception tuple. Focused result:
**1 passed, 1 known warning in 0.96s**. Complete suite: **182 passed, 1 known warning
in 13.61s**, including all 23 login cases. The unchanged regression verifies JSON 500,
no Bearer challenge, password/hash/key redaction and connection cleanup. No broad
exception handling, refactoring or new dependencies were introduced. Cleanup restores
the original database state; development is unchanged. GREEN was reviewed,
approved and merged into main at 80dff45; its hosted CI passed as linked above.
Complete AI-history coverage and the database-timeout follow-up remain open.

Run the close-out regression from backend/ with PostgreSQL:

```powershell
uv run --locked --env-file ../.env python -m pytest tests/integration/test_login.py::test_login_returns_documented_json_error_for_unsupported_signing_key -v
```

Run the provisioning tests from backend/ with PostgreSQL:

```powershell
uv run --locked --env-file ../.env python -m pytest tests/unit/test_create_admin_cli.py tests/integration/test_admin_provisioning.py -v
```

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
| Engine, independent sessions and transaction boundaries | The original 22 tests remain passing within the complete backend suite, including PostgreSQL cleanup, visibility and rollback checks |
| Migrations execute | Both empty-history targets were verified in Checkpoint 6; the first users migration and metadata consistency were verified on the test target in Checkpoint 3.1 |
| CI configuration | Foundation CI passed; merged authentication commit 80dff45 also passed hosted Backend tests run 49010572622, including migration checks and the full suite |
| Database connection, lock and statement timeouts | Pending in TASKS.md; application-specific limits are not configured |

The local foundation exit criteria (application startup, migration execution and
runnable tests) are verified, and hosted foundation CI passed as confirmed by
the user. The existing database-timeout follow-up remains open. The workflow's
job timeout bounds CI execution only.

## Screenshots

Screenshots below come from the real production-build browser verification with
disposable synthetic PostgreSQL fixtures. Those records were removed afterward.

![Desktop event discovery](docs/images/frontend-events-desktop.png)

[Mobile discovery](docs/images/frontend-events-mobile.png) ·
[My Bookings](docs/images/frontend-bookings.png) ·
[Administrator dashboard](docs/images/frontend-admin.png)

## Frontend Setup and Integration

Use Node **22.22.2+ (22.x), 24.15+ (24.x), or 26+**. Vitest verified the local
runtime as Node **24.23.0**; npm **12.2.3** was used. These supported ranges
match the locked Vite/Vitest/ESLint/jsdom engines. All
application dependencies are pinned in frontend/package-lock.json. The UI uses
React, TypeScript, Vite, Tailwind, React Router, native Fetch and Context/hooks.

From the repository root, start the existing database:

```powershell
docker compose up -d --wait --wait-timeout 60 db
```

In a backend terminal (after completing the existing .env setup above):

```powershell
cd backend
uv sync --locked
uv run --locked --env-file ../.env alembic -x database=development upgrade head
uv run --locked --env-file ../.env uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

In a frontend terminal from the repository root:

```powershell
cd frontend
npm ci
Copy-Item .env.example .env.local
npm run dev
```

Open http://127.0.0.1:5173. The example API_PROXY_TARGET defaults to
http://127.0.0.1:8000; change frontend/.env.local for a different backend and
restart Vite. The dev/preview proxy forwards same-origin /api requests; no broad
backend CORS rule or browser secret is needed. Never put database credentials or
a JWT signing secret in frontend environment files. Production hosting needs
/api forwarding to FastAPI and SPA fallback; deployment is outside Stage 7.

Create a customer in the registration UI. Administrator accounts are provisioned
only from a backend terminal with the existing controlled CLI:

```powershell
uv run --locked --env-file ../.env python -m app.create_admin --email admin@example.com
```

Enter the password at the hidden prompt. No public role selector or administrator
registration endpoint exists. Login loads ID/role from /api/auth/me; all backend
operations independently enforce authentication and authorization.

Frontend routes: /login, /register, /events, /bookings and /admin. Tokens stay in
memory, expire after the backend's 30-minute lifetime and are cleared by logout,
reload or protected-request 401. Reload requires signing in again. No token is
written to localStorage/sessionStorage. Active-session XSS remains a risk; this
choice reduces persistence exposure and does not replace backend validation.

Run checks from frontend/:

```powershell
npm test
npm run typecheck
npm run lint
npm run build
npm run preview
```

Preview serves the production build at http://127.0.0.1:4173 and uses the same API
proxy configuration. It is for local verification, not a production deployment.

Optional reproducible real-browser verification, after building, from backend/:

```powershell
uv run --locked --env-file ../.env --with playwright python ../scripts/verify_frontend.py
```

This uses installed Microsoft Edge and temporary Playwright tooling without
changing application dependencies. It requires an **empty isolated test database
at the base revision**
and no concurrent database test run. The harness migrates only booking_test as
booking_test_user, starts temporary FastAPI/preview servers, creates disposable
customer/admin/event/booking fixtures, exercises every required endpoint and
checks mobile overflow. It restores the original migration/data state and closes
its servers. Never point it at development data. Screenshots go to docs/images/.

Current evidence: **36 frontend tests passed in 9.41s** across eight files; TypeScript,
ESLint and production build passed. Actual Edge verification covers all required
backend operations, both roles, seven search filters, booking/cancellation,
409 booking-history restrictions, reload/logout and a 390px layout. No hosted
frontend CI, cross-browser or formal accessibility audit is claimed.

Known limits: memory sessions require re-login after reload; role navigation is a
UX check, with the server enforcing current permissions. Admin event listing is
upcoming-only after reload because that is the implemented backend contract.
Past events created/edited in the current session remain manageable until reload.
The database-timeout follow-up and complete native AI-history coverage remain open.
The confirmed submission deadline is **December 13, 2026 at 10 PM IST**.

## My AI Usage

### Tools Used

- ChatGPT — Requirements analysis, architectural planning and technical explanations.
- Codex — Architecture review, documentation revisions, backend foundations, PostgreSQL infrastructure, integration tests, Alembic setup, backend CI, User model/migration RED and GREEN, password RED/GREEN implementation, registration RED/GREEN implementation, login/JWT RED/GREEN implementation, JWT validation/current-user RED/GREEN implementation, administrator authorization RED/GREEN implementation, administrator provisioning RED/GREEN implementation and terminal checks, approved attribution correction, unsupported signing-key RED/GREEN correction, approved lifecycle correction and local verification.

### Usage Approach

AI is used as a collaborative engineering tool. Architectural decisions and generated implementations are reviewed before acceptance.

Stage 4 usage includes event schema/model/migration and endpoint RED/GREEN work,
real PostgreSQL concurrency/rollback verification, documentation, raw attribution
checks and the authorized targeted repair of a malformed local Codex Git reference.

Stage 7 AI assistance includes the approved identity endpoint, genuine frontend
RED/GREEN work, responsive styling, actual browser/backend verification, source
formatting and setup documentation. No unrelated application source was copied.

Stages 5–6 AI assistance includes booking/cancellation RED/GREEN development,
PostgreSQL race and rollback verification, migration checks and completion docs.
The existing share links cover earlier snapshots. Recovered native ChatGPT pages
and original attachments are preserved with permitted privacy redactions only.
The Codex public shares verify Stages 4–8 through their snapshots. Both previously
capped Research responses are now recovered from owner-supplied originals; five
newer native Research turns are also preserved. Native user-visible Codex records
extend into remediation. Complete unmodified internal runtime files are not
published: internal material is excluded and privacy redactions are disclosed.
A withheld private screenshot and the active conversation's final tail remain
explicit limitations; see prompts/README.md.

Development follows genuine TDD. The user authorized autonomous focused RED/GREEN
commits within the approved stage, with one complete regression run and documentation
update at completion. New stages, pushes and merges still require approval.

The supplied ChatGPT conversation share link is recorded in
[prompts/chatgpt/share-links.txt](prompts/chatgpt/share-links.txt). This Codex chat's
immutable public share links, including the Stage 4 snapshot, are recorded in
[prompts/codex/share-links.txt](prompts/codex/share-links.txt). All three existing public links were verified anonymously in Edge. Their snapshot
coverage is limited. The newly supplied private `/c/` links are provenance, not
public shares. Dated append-only link files also preserve the owner's four new
public shares: three open anonymously, while the Research share remains unverified
after HTTP 503 responses. The coverage inventory identifies exact remaining gaps.

### Reflection

AI accelerated repetitive setup and UI implementation while the backend contracts
and test results constrained its output. Real-browser verification found a mobile
grid overflow that DOM tests could not detect, and a focused regression caught
precise timestamp loss during editing. These failures reinforced the need to check
generated behavior against persisted data and an actual browser. I remain
responsible for reviewing the implementation, limitations and submission evidence.

## Technical Trade-offs

The project prioritizes correctness, maintainability and reproducibility over distributed scalability.

Additional infrastructure will be introduced only when justified by the requirements.

## Test Report

Latest isolated backend verification: **353 passed, 1 known Starlette/HTTPX warning
in 87.17s** (the prior Stage 7 run took 1156.20s), using isolated PostgreSQL. All 350 preexisting tests remain
unchanged and passing. Alembic upgrade, downgrade, re-upgrade and metadata checks pass at
93c03a9f2841; cleanup restores base with empty Alembic bookkeeping and no data.
Frontend verification: **36 passed across eight files**; TypeScript, ESLint and
production build pass. Real Edge/FastAPI/PostgreSQL integration and the 390px
layout check pass. Stage 8 also verified widths 320–1440px, independent PostgreSQL
contention, an anonymous public clone and hosted backend CI. Remaining compliance
gaps are documented in docs/SUBMISSION_READINESS.md.

## Booking and Cancellation — Stages 5–6

Implemented on feat/booking-management:

- POST /api/events/{id}/book — authenticated, body `{"tickets": 2}`, 201 with purchase snapshot.
- GET /api/bookings/me — authenticated, 200 with own confirmed/cancelled bookings and nested event details.
- POST /api/bookings/{id}/cancel — owner-only, 200 with cancelled booking; restores seats once.

Quantities are strict positive integers. Started events and insufficient seats
return 409; cancellation by another owner returns 403; missing records return
404. Invalid input returns 422 and missing/invalid authentication returns 401.
Database failures roll back all writes and return safe JSON 500 responses.
Booking totals are two-decimal INR strings. Event deletion/rescheduling is blocked
for any booking history; capacity checks include outstanding confirmed tickets.

Run the focused PostgreSQL tests from backend/:

```powershell
uv run --locked --env-file ../.env python -m pytest tests/integration/test_booking_model.py tests/integration/test_booking_creation.py tests/integration/test_booking_history.py tests/integration/test_booking_cancellation.py tests/integration/test_booking_races.py -q
```

Four real RED/GREEN pairs and a separate passing race-verification commit are
recorded in TASKS.md. No dependencies, frontend or transaction abstractions were
added. At that checkpoint hosted CI was unverified; the subsequently merged
implementation passed the hosted run linked in Development Status.
Database timeouts and complete cross-session AI-history coverage remain open.

Final combined-stage verification: **350 passed, 1 known warning in 1073.09s**.
Independent test-target Alembic upgrade/check/current, booking downgrade and
re-upgrade/check passed. Original base state was restored with only empty
alembic_version; no user, event or booking records remain. All three booking
routes expose authentication requirements in OpenAPI without database settings.
Observed slow checks include the event round-trip (12.47s) and repeated fixture
setup (~6.3s); existing test infrastructure was preserved.

## Submission instructions

The public repository is [Automated-booking-system](https://github.com/aditya9515/Automated-booking-system).
An anonymous clone matched audited main at `4cfbd6c`. Before submission, resolve
the remaining evidence gaps in docs/SUBMISSION_READINESS.md, review and explicitly
authorize any history correction and push, and verify hosted CI for the final
submitted SHA. Submit the repository URL through the assessment's requested
channel; no submission or deployment has been performed by the assistant.
