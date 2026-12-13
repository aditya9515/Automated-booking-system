# Architecture Decision Records

All decisions are initially proposed and become accepted after review.

## ADR-001 — Backend Framework

Context:
The application requires REST APIs, validation, authentication and automated testing.

Alternatives:
- Django
- Express
- FastAPI

Decision:
Use FastAPI.

Reasoning:
Built-in request validation, dependency injection and OpenAPI documentation reduce boilerplate. Python familiarity reduces development time.

Trade-off:
ORM, migrations and authentication require separate components.

## ADR-002 — Database

Context:
Users, events and bookings have relational dependencies and transactional consistency requirements.

Alternatives:
- SQLite
- MongoDB
- PostgreSQL

Decision:
Use PostgreSQL.

Reasoning:
Relational constraints, transactions, row-level locking and conditional updates directly support booking consistency.

Trade-off:
Additional infrastructure compared with SQLite.

## ADR-003 — Application Architecture

Alternatives:
- Route-centric monolith
- Layered modular monolith
- Microservices

Decision:
Use a layered modular monolith.

Reasoning:
Separates business logic from HTTP and persistence without distributed-system complexity.

Trade-off:
Additional files and some structural boilerplate.

## ADR-004 — Database Access

Alternatives:
- Raw SQL
- SQLAlchemy

Decision:
Use SQLAlchemy.

Reasoning:
Provides model mapping, parameterized queries and transaction management while supporting specialized SQL operations.

Trade-off:
Requires understanding ORM-generated queries and session behavior.

Alembic uses the shared declarative base metadata and existing engine builder.
Migration database selection is explicit, and connection credentials remain in
environment variables. Model definitions and reviewed revisions are added in
their owning feature stages; application startup does not create database tables.

## ADR-005 — Authentication

Alternatives:
- Server-side sessions
- JWT
- External identity provider

Decision:
Use short-lived signed JWT access tokens.

Reasoning:
Satisfies token-based authentication requirements without introducing a separate session store.

Trade-off:
Immediate token revocation is more difficult.

Use Argon2id through argon2-cffi for password hashing. Validate JWT signatures
against the configured allowed algorithm and require valid subject and expiration
claims. Resolve the current user and database role before authorization.

This keeps credential verification and token handling outside business services.
Approved Stage 3 details: normalize email with trim/lowercase and validate it
using Pydantic EmailStr with email-validator. Store canonical emails and use
database checks plus uniqueness to reject noncanonical or duplicate writes.
New-password inputs contain 15–128 Unicode characters and are preserved exactly. PyJWT signs HS256
access tokens with a 30-minute lifetime using an environment-supplied secret
generated with at least 256 bits of randomness. Administrators are created using
a controlled local CLI. These libraries avoid custom hashing, JWT or email parsers;
compatible versions will be locked when their implementation checkpoints begin.
Frontend storage and CLI usage details remain feature-level decisions.

Password creation policy is a separate validation function, applied at registration
and administrator-provisioning boundaries. Hashing and verification preserve raw
strings without reapplying creation-length restrictions, so existing credentials
remain verifiable. Python string length defines the character count. This avoids
coupling cryptographic operations to HTTP schemas or rejecting valid existing
credentials when input policy changes. Use PasswordHasher's supported defaults
and automatic salts; expected mismatch/invalid-hash failures become False rather
than exposing library exceptions. Checkpoint 3.2 GREEN uses argon2-cffi 25.1.0,
resolved and locked through uv with its required native dependencies. Existing
locked versions were preserved. No custom cryptographic parameters or additional
architectural layers were introduced.

Checkpoint 3.8 CLI details, approved and implemented in GREEN: use one native argparse/
getpass module, app.create_admin, rather than adding Click/Typer or an HTTP admin
registration route. Reuse RegistrationRequest at the CLI input boundary, avoiding
duplicated validation or an unapproved move of shared code. This shares a named
registration schema across two input surfaces; the provisioning service still
receives plain strings and has no HTTP/schema dependency. Append a fixed-admin
service using the existing repository/transaction API; public register_user remains
customer-only. Some small persistence/error handling parallels registration, which
is preferable here to broadening its role contract or refactoring approved code.
The CLI owns/disposes its engine for one invocation and needs database configuration
only. Require hidden input and fail closed on GetPassWarning. No new dependencies,
permission system, default credentials or automatic promotion are justified.

## ADR-006 — Concurrency Control

Related requirement: NFR-03.

Alternatives:
- Python mutex
- Redis distributed lock
- Optimistic locking
- Explicit row locking
- Atomic conditional update

Decision:
Use atomic conditional PostgreSQL updates for ticket booking.

Reasoning:
The database is the source of truth and can coordinate concurrent updates across backend processes.

Trade-off:
Popular events may experience contention on their database rows.

Use explicit row locking where multi-record business operations require it.

Use atomic increments for seat additions and cancellation restoration.
Ordinary event updates do not replace seat availability.

Use event-before-booking lock ordering when both records require locking.
Validate time-sensitive eligibility using fresh database time after lock acquisition.

Read Committed with these targeted operations is the initial approach.
Higher isolation levels or additional locking require a demonstrated need.

## ADR-007 — Transaction Management

Decision:
Coordinate related database operations within service-level transaction boundaries.

Reasoning:
Booking creation and seat deduction must succeed or fail together.

Trade-off:
Transactions must remain short to minimize lock contention.

A service owns each write transaction and shares it across participating
repositories. Authentication reads use a separate short scope so they do not
implicitly begin the service's write transaction.

Cancellation status changes and seat restoration are atomic, just as booking
creation and seat deduction are atomic. Failures trigger rollback and session cleanup.

Database constraints remain the final protection for local data invariants.
No generic transaction-management abstraction is introduced.

Services select native `session_factory.begin()` scopes for writes, preserving
caller ownership of commit/rollback. Handle operation failures outside the scope
so its exception path performs rollback. Plain session scopes manage resources
without committing. PostgreSQL integration tests verify visibility and atomicity
through independent connections; no custom transaction wrapper is required.

Registration follows the same ownership rule: hash before the write scope,
insert once, and let database uniqueness resolve duplicate races. Translate only
the named email uniqueness violation after rollback; a separate pre-insert lookup
is unnecessary. Return public field values captured before session closure to
avoid leaking ORM state or accessing expired attributes. A concrete duplicate
application error keeps HTTP status handling in the API layer.

Checkpoint 3.3 introduced a registration-specific APIRoute hook for validation-error
redaction. Checkpoint 3.4 shares that hook with login while preserving global/default
handling for other routes. ADR-012 replaces the original request-scoped engines
with application-lifespan pooling without changing service transaction ownership.
The generic registration failure and its duplicate subtype keep SQLAlchemy
exceptions out of HTTP mapping.

## ADR-008 — Local Infrastructure

Alternatives:
- Manual installation
- Docker Compose
- Kubernetes

Decision:
Use Docker Compose for PostgreSQL.

Checkpoint 4 uses one PostgreSQL container with two databases, separate
non-superuser owners and restricted cross-database connection privileges.
Bootstrap administration credentials are separate from application credentials.
This isolates test cleanup from development data without a second server;
both databases still share server resources. A named volume preserves data.

Reasoning:
Provides reproducible development and reviewer environments with minimal operational complexity.

Trade-off:
Requires Docker to be available locally.

## ADR-009 — Testing Strategy

Decision:
Use TDD with unit tests and real PostgreSQL integration tests.

Reasoning:
Unit tests verify business behavior quickly. Integration tests verify database constraints, transactions and concurrency.

Trade-off:
Database integration tests require additional setup and execution time.

Concurrency tests use independent PostgreSQL connections, committed setup data
and coordinated overlap. Assertions inspect persisted bookings and seat counts.

Each meaningful behavior follows separate verified RED and GREEN commits.
The user's deadline-mode authorization permits autonomous checkpoint commits
within the approved stage, using focused tests and one complete suite at stage
completion. Refactoring remains limited to demonstrated needs. New stages,
pushes, merges and history rewrites require separate authorization.

Backend CI uses one Python 3.12 GitHub Actions job with pinned uv, locked
dependencies and the existing Compose initialization. Reusing the local
PostgreSQL setup avoids a second provisioning path. A unique project and generated,
masked credentials isolate each run; test-target migration checks precede the
full suite. A version matrix or separate CI database setup would add maintenance
without a current requirement. Foundation CI passed and was merged into main,
as confirmed by the user. Authentication required its own verification, now
confirmed below for the merged Stage 3 commit.

Stage 3 verification is now confirmed for merged main commit 80dff45:
[Backend tests run 49010572622](https://github.com/aditya9515/Automated-booking-system/actions/runs/49010572622)
completed successfully, including test-target migration checks and the complete
backend suite. Earlier checkpoint-time CI notes are historical evidence.

## ADR-010 — Frontend

Decision:
Use React and Tailwind CSS as required by the assessment, with TypeScript and Vite.

Reasoning:
TypeScript improves interface contracts, while Vite provides a lightweight development environment.

Trade-off:
TypeScript introduces additional type definitions and build-time checks.

## ADR-011 — Scope Control

Decision:
Exclude Redis, Kafka, Kubernetes, microservices and payment processing.

Reasoning:
No current requirement justifies their additional complexity.

Revisit these decisions only when new requirements or measured bottlenecks justify them.

## ADR-012 — Application Database Engine Lifetime

Status: Accepted by the user and implemented in Checkpoint 3.4 GREEN.

Context:
Checkpoint 3.3's request-scoped dependency constructs and disposes an engine on
every request, discarding its pool. The RED lifecycle test demonstrates two engine
and factory constructions across two requests within one application lifespan.

Alternatives:
- Retain per-request engines: simple cleanup but no cross-request pool reuse.
- Process-global caching: risks stale configuration and unclear shutdown ownership.
- Application-lifespan engine/factory ownership with operation-owned sessions.

Decision:
Use the application lifespan to own a lazily, safely initialized engine and native
session factory. Reuse them across requests and dispose the engine at shutdown.
Do not share sessions or move service transaction boundaries into dependencies.
Preserve configuration-independent import, health/OpenAPI and database-only migrations.

Reasoning and trade-offs:
This enables the existing SQLAlchemy pool without new infrastructure or a custom
connection manager. Lazy initialization and cleanup need explicit lifecycle wiring;
operation-owned sessions remain independent. Pool sizing and database timeout
policy are separate follow-ups. Application state holds the engine/factory; a
small initialization lock protects first creation only. Shutdown disposes and
clears the resources. The unchanged lifecycle test verifies reuse and disposal;
an additional local probe confirms concurrent initialization and fresh resources
across successive lifespans. No custom session or transaction wrapper is introduced.

## ADR-013 — Stage 4 Event Contracts

Status: Implemented through Checkpoints 4.1–4.7; booking-dependent controls implemented in Stages 5–6.

Context: Event discovery and administrator mutations must preserve seat integrity
and remain compatible with future bookings, using the existing stack and layers.

Alternatives: case-insensitive codes, enumerated categories, multiple currencies,
in-memory filtering, direct seat replacement, cascading deletion, or rescheduling
events with existing bookings.

Decision: Use the contracts in SPEC.md: trimmed case-sensitive codes, free-text
categories, INR-only Decimal/NUMERIC(12,2) prices, offset-aware timestamps and
database-side upcoming/search predicates. Start without pagination. PUT changes
metadata only; seat additions use atomic bounded increments. Reject deletion or
a changed start time when any booking history exists, including cancellations.

Justification: Native database uniqueness, constraints and transactions provide
the required integrity without new dependencies, currency infrastructure or
permission frameworks. Preserving booked event identity/time avoids invalidating
history and cancellation eligibility. The existing users migration remains intact.

Trade-offs: Codes differing only in case remain distinct; unpaginated discovery
is an initial assessment-scale choice. NUMERIC stores two fractional digits,
so endpoint validation must reject excess precision before storage can round it.
Booking-dependent restrictions and race tests are implemented in Stages 5–6.
No speculative ORM relationships were introduced.
Connection, lock and statement timeout handling remains an open follow-up.

The implementation retains the selected stack and layers. Schemas validate
quantities, decimal limits and explicitly zoned timestamps; repositories perform
database filters and bounded atomic arithmetic. Services own native transaction
scopes and map only the named event-code conflict to 409. No generic repository,
transaction wrapper, permission framework or dependency was added.

## ADR-014 — Booking Integrity and Historical Events

Status: Implemented within the approved Stage 5–6 scope.

Context: Seat changes, purchase snapshots and cancellation must remain consistent
across independent requests; booked event identity and start time must survive.

Alternatives: process-local locks, separate commits, read/modify/write counters,
cascading deletes, or an unlocked timestamp pre-read. These do not provide the
required cross-connection correctness.

Decision: Use native service-owned transactions, conditional seat subtraction,
event-before-booking locks, refreshed booking state and fresh database time.
Protect event deletion through restrictive foreign keys and changed start times
through a history check while the event UPDATE lock is held. Use PostgreSQL 18
RETURNING old.starts_at to obtain the actual previous timestamp. Bound availability
plus confirmed reservations so cancellation restoration remains representable.

Justification: These reuse existing PostgreSQL 18 and SQLAlchemy infrastructure,
serialize conflicting event mutations and preserve all-or-nothing outcomes without
new dependencies or lock infrastructure.

Trade-offs: OLD/NEW RETURNING depends on the selected PostgreSQL 18 version.
History is retained indefinitely; totals snapshot purchase cost while nested event
metadata reflects current values. Uncertain network responses need history
inspection rather than blind automatic retries. No retry/idempotency platform is
added. Application database timeouts remain an open follow-up.

## ADR-015 — Frontend Sessions, Identity and API Origin

Status: Implemented in the approved Stage 7 scope. The user explicitly approved
the auxiliary /api/auth/me endpoint after reviewing the missing role contract.

Context: Login returns access_token/token_type and JWT claims contain only subject
and expiration. The SPA needs verified role information and must integrate with
the actual backend without inventing fields or persisting credentials needlessly.

Alternatives: localStorage/sessionStorage tokens, cookie sessions requiring new
backend behavior, client-provided role claims, or exposing administrator controls
to every authenticated user and relying solely on later 403 feedback.

Decision: Use React Context/hooks with memory-only access tokens. Resolve ID/role
through the existing get_current_user dependency at GET /api/auth/me. Keep existing
JWT claims and server authorization unchanged. Use native Fetch and a same-origin
Vite /api proxy. Keep the selected React/TypeScript/Tailwind stack and avoid extra
state libraries, generic form frameworks and query caches.

Justification: This is the smallest contract addition that supplies trusted role
information without extra database queries, secret exposure or a new identity
system. Memory storage reduces persistence exposure; React escapes displayed text.

Trade-offs: Reload signs out, no refresh tokens exist, and XSS can still compromise
an active browser session. Role navigation can be stale until login, while backend
checks remain current. A production host needs an API reverse proxy and SPA
fallback. Browser preview totals use exact integer paise; purchase totals remain
server-authoritative. Listing-based admin management inherits upcoming-only API
visibility after reload. Application database timeouts remain an open follow-up.
