# Implementation Roadmap

## Stage 1 — Planning

Dependencies: Original assessment specification.

- [ ] Review SPEC.md
- [ ] Review ARCHITECTURE.md
- [ ] Review DECISIONS.md
- [ ] Review TEST_PLAN.md
- [ ] Review TASKS.md
- [ ] Review AGENTS.md
- [ ] Review README.md
- [x] Review and approve the focused architecture revisions
- [x] Correct architecture-document and prompts-directory naming and verify references
- [ ] Confirm repository freshness and first-commit timing against assessment receipt
- [ ] Resolve initial-stage decisions and assign remaining feature decisions below
- [ ] Preserve initial AI conversations
- [ ] Preserve every AI session in native exported form or permitted share links; apply only permitted redactions
- [ ] Commit planning baseline

Exit criteria:
The initial approach is approved, mandatory requirements remain tracked, and
deferred decisions have an owner stage before dependent implementation.

## Stage 2 — Foundation

Dependencies: Stage 1.

- [x] Initialize Python 3.12 environment using uv (Checkpoint 1)
- [x] Configure FastAPI (Checkpoint 2: health and OpenAPI; GREEN approved)
- [x] Configure PostgreSQL Docker container (Checkpoint 4: static and live verification complete)
- [x] Configure SQLAlchemy engine (Checkpoint 5.1: isolated PostgreSQL connectivity; GREEN approved)
- [x] Verify independent sessions and connection cleanup (Checkpoint 5.2: GREEN approved)
- [x] Configure environment variables (Checkpoint 3: DATABASE_URL contract; GREEN approved)
- [x] Configure Pytest (22 backend tests verified against isolated PostgreSQL)
- [x] Configure isolated test database (Checkpoint 4: separate role and database verified)
- [x] Verify separate development/test logins, non-superuser roles and cross-database connection denial
- [x] Verify named-volume persistence using a disposable test record
- [x] Initialize Alembic (Checkpoint 6: explicit development/test targets verified)
- [x] Establish migration infrastructure (Checkpoint 6: empty metadata/history verified; feature models and revisions remain in their owning stages)
- [x] Establish service transaction ownership and commit/rollback verification using separate connections (Checkpoint 5.3: approved)
- [x] Select compatible backend runtime/dependency versions and preserve uv.lock (Checkpoint 1)
- [x] Configure secret exclusions and environment examples (local PostgreSQL credentials verified ignored)
- [ ] Define database connection, lock and statement timeout handling
- [x] Verify application and database connectivity (Checkpoint 7: real HTTP startup and PostgreSQL integration suite passed locally)
- [x] Add minimal backend CI (Checkpoint 7: locked Python 3.12/uv setup, reused PostgreSQL infrastructure, migration checks and full suite; local configuration checks passed)
- [ ] Verify the backend workflow on GitHub Actions after an approved push

Checkpoint 7 local verification: fresh locked environment, dependency/import
checks, test-target Alembic commands, HTTP smoke checks and all 22 tests passed.
The existing connection/lock/statement-timeout task remains open; no engine
behavior was changed during CI setup. Hosted CI results must be reviewed before
claiming that all foundation checklist items are complete.

Exit criteria:
The application starts, migrations execute and tests can run.

## Stage 3 — Authentication

Dependencies: Foundation; user model and migration are included in this stage.

- [ ] Create user model/migration with identity, uniqueness and role constraints
- [ ] Finalize registration/login contracts, normalization and password-input limits before RED tests
- [ ] Finalize JWT algorithm, required claims, lifetime and secret configuration

- [ ] User registration tests and implementation
- [ ] Password hashing
- [ ] Duplicate email handling
- [ ] Login tests and implementation
- [ ] JWT generation and verification
- [ ] Current-user dependency
- [ ] Administrator authorization dependency
- [ ] Define controlled administrator provisioning without public role assignment
- [ ] Verify Argon2 hashing, JWT validation and concurrent duplicate registration

Exit criteria:
Protected endpoints can reliably identify users and enforce roles.

## Stage 4 — Event Management

Dependencies: Authentication and authorization; event model and migration are included in this stage.

- [ ] Create event model/migration with identity, unique-code and numeric constraints
- [ ] Finalize each event endpoint's contract and acceptance criteria before RED tests
- [ ] Define date/price range filters, matching, combined filters, timezone boundaries and ordering
- [ ] Decide pagination, currency, numeric limits and precision handling
- [ ] Finalize event deletion/rescheduling policies and related error responses

- [ ] Create event
- [ ] Enforce unique event codes
- [ ] List upcoming events
- [ ] Search and filter events
- [ ] Update event
- [ ] Delete eligible event
- [ ] Add available seats
- [ ] Verify event management permissions
- [ ] Verify atomic seat increments, update-field restrictions and duplicate-code races
- [ ] Verify every event endpoint's authentication and administrator requirements

Exit criteria:
Administrators manage events and customers discover them.

## Stage 5 — Ticket Booking

Dependencies: Authentication and event management; booking model and migration are included in this stage.

- [ ] Create booking model/migration with required foreign keys, quantity and status constraints
- [ ] Finalize booking contract, strict quantity validation and numeric bounds before RED tests

- [ ] Successful booking
- [ ] Quantity validation
- [ ] Insufficient seat handling
- [ ] Past event rejection
- [ ] Server-side price calculation
- [ ] Atomic seat deduction
- [ ] Transaction rollback verification
- [ ] Concurrent booking verification
- [ ] Verify event-start eligibility after lock waits and rollback between mutations
- [ ] Verify booking against concurrent additions and event changes
- [ ] Define uncertain-response handling; avoid blind automatic booking retries

Exit criteria:
Bookings are correct and cannot oversell available seats.

## Stage 6 — Booking Management

Dependencies: Ticket booking.

- [ ] Finalize personal-booking and cancellation contracts before RED tests

- [ ] Retrieve personal bookings
- [ ] Verify resource ownership
- [ ] Cancel eligible booking
- [ ] Restore seats atomically
- [ ] Prevent repeated cancellation
- [ ] Verify concurrent cancellation
- [ ] Verify event-before-booking lock ordering and fresh-time eligibility
- [ ] Inject failure between cancellation transition and seat restoration
- [ ] Verify cancellation against concurrent bookings, additions and event changes

Exit criteria:
Customers can safely manage their own bookings.

## Stage 7 — Frontend

Dependencies: Stable API contracts.

- [ ] Decide token storage, reload/expiry behavior and API origin/CORS configuration before integration

- [ ] Initialize React, TypeScript and Tailwind
- [ ] Configure API client
- [ ] Implement registration and login
- [ ] Implement authentication state
- [ ] Implement event dashboard
- [ ] Implement search and filters
- [ ] Implement booking interface
- [ ] Implement personal bookings
- [ ] Implement cancellation interface
- [ ] Implement administrator interface
- [ ] Add loading, empty and error states
- [ ] Verify responsive layout
- [ ] Verify Book is disabled for sold-out or started events
- [ ] Verify cancellation controls reflect eligibility
- [ ] Verify stale availability, expired sessions and server-error feedback

Exit criteria:
All required user journeys work through the frontend.

## Stage 8 — Final Verification

Dependencies: Completed backend and frontend.

- [ ] Run full regression suite
- [ ] Run concurrency tests
- [ ] Review security and authorization
- [ ] Verify clean installation
- [ ] Verify database migrations
- [ ] Verify the complete CI suite
- [ ] Complete README
- [ ] Capture screenshots
- [ ] Record actual test results
- [ ] Verify AI attribution in Git history
- [ ] Verify complete prompt histories
- [ ] Reconcile README claims with actual implementation, test and AI-history evidence
- [ ] Verify submission route: public repository or complete, verified Git bundle
- [ ] Optional deployment
- [ ] Prepare submission

Exit criteria:
The project is reproducible, tested and ready for assessment.

## Implementation Rules

Every business feature follows:

Approved behavior → RED → Review and approved commit → GREEN →
Review and approved commit → Justified REFACTOR → Review and approved commit

Finalize feature-specific contracts and acceptance criteria before RED.
No stage or commit proceeds without the required user approval.

Do not mark tasks complete without verification.

Update dependencies and tasks when approved architectural decisions change.
