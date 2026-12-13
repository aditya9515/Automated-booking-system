# Testing Strategy

## 1. Objective

Verify functional correctness, business rules, authorization, database consistency and concurrency through meaningful automated tests.

## 2. Testing Levels

| Level | Tools | Purpose |
|---|---|---|
| Unit | Pytest | Verify isolated business logic |
| Integration | Pytest, PostgreSQL | Verify database behavior |
| API | HTTPX | Verify HTTP contracts and permissions |
| Component | Vitest, React Testing Library | Verify frontend behavior |
| End-to-end | Manual or Playwright | Verify complete user journeys |

## 3. Requirements Traceability

| Test ID | Requirement | Scenario |
|---|---|---|
| BOOT-01 | Stage 2, NFR-09, NFR-11 | Public GET /health returns 200 with {"status": "ok"} |
| BOOT-02 | Stage 2, NFR-11 | Public GET /openapi.json returns 200 with an OpenAPI 3 document containing GET /health |
| CFG-01 | Stage 2, NFR-11 | Load a valid DATABASE_URL from the environment |
| CFG-02 | Stage 2, NFR-09 | Reject missing, empty, blank, malformed or non-PostgreSQL DATABASE_URL values with a meaningful error |
| CFG-03 | Stage 2, NFR-09 | Invalid database URL error messages do not expose credentials |
| CFG-04 | Stage 2, NFR-11 | Application import, health and OpenAPI work with missing or invalid database configuration |
| INFRA-01 | Stage 2, NFR-09 | PostgreSQL becomes healthy and development/test roles authenticate to their own databases over TCP |
| INFRA-02 | Stage 2, NFR-09 | Application roles are non-superusers and cross-database connections are rejected |
| INFRA-03 | Stage 2, NFR-09 | A disposable test record survives container recreation with the named volume and is then removed |
| MIG-01 | Stage 2, NFR-09 | Alembic CLI connects to explicit development/test targets and rejects a missing target, missing test URL or development credentials selected as test |
| MIG-02 | Stage 2, NFR-11 | Empty-history current, upgrade, downgrade, check, heads/history and offline SQL commands succeed without speculative revisions |
| MIG-03 | Stage 2, NFR-09 | Checkpoint 6 initially introduces only Alembic bookkeeping; feature models/revisions belong to their owning stages; command output contains no credentials |
| CI-01 | Stage 2, NFR-11 | Workflow uses Python 3.12, locked uv dependencies, isolated PostgreSQL and test-target migration checks before the full backend suite |
| CI-02 | Stage 2, NFR-09 | Generated CI credentials are masked, configuration contains no real credentials and cleanup targets only the run's Compose project |
| AUTH-01 | FR-01 | Successful registration |
| AUTH-02 | FR-01 | Duplicate email rejected |
| AUTH-03 | NFR-01 | Argon2 hash verifies the correct password and rejects an incorrect password |
| PWD-01 | FR-01, NFR-01 | Hashing returns a non-empty Argon2id encoding distinct from plaintext |
| PWD-02 | NFR-01 | Two hashes of the same password differ and both verify successfully |
| PWD-03 | FR-02, NFR-01 | Correct password succeeds; incorrect or differently cased password fails |
| PWD-04 | NFR-01 | Leading/trailing spaces and tabs are preserved; NFC/NFD Unicode forms remain distinct |
| PWD-05 | NFR-01, NFR-09 | Empty, unrecognized, truncated and invalid-parameter stored hashes return False without leaking details |
| PWD-06 | NFR-01 | Hashing and successful/failed verification do not write passwords or hashes to logs/stdout/stderr |
| PWD-07 | FR-01, FR-02, NFR-01 | Creation policy rejects short/long new inputs while raw hashing/verification can handle existing credentials outside those limits without truncation |
| PWD-08 | FR-01, NFR-01 | Reject empty, 14-character and 129-character inputs; accept exactly 15/128 ASCII or Unicode characters |
| PWD-09 | FR-01, NFR-01 | Policy validation preserves valid whitespace and composed/decomposed Unicode strings unchanged |
| AUTH-04 | FR-02 | Valid login returns token |
| AUTH-05 | FR-02 | Invalid credentials rejected |
| LOGIN-01 | FR-02, NFR-01 | Correct persisted credentials issue an HS256 token with server-derived string subject, UTC 30-minute expiration and no sensitive claims/logs |
| LOGIN-02 | FR-02, NFR-01 | Email normalization matches registration; raw whitespace/Unicode and existing credentials outside creation-length policy remain verifiable |
| LOGIN-03 | FR-02, NFR-01 | Wrong password, missing account, changed case/whitespace/normalization and malformed stored hash return identical generic 401 responses |
| LOGIN-04 | FR-02, NFR-09 | Invalid input/client claims produce redacted 422 errors; invalid signing configuration fails closed with generic 500 |
| LOGIN-05 | FR-02, NFR-10 | Repository lookup returns User/None; authentication returns identity without committing or retaining a read session |
| LOGIN-06 | FR-02, NFR-01, NFR-09 | Unsupported signing-key material returns the documented JSON 500 without a Bearer challenge, credential disclosure or retained read connection |
| JWT-01 | FR-02, NFR-01 | Isolated masked signing settings reject missing/blank/undersized keys without disclosure and do not require database configuration |
| JWT-02 | FR-02, NFR-01 | PyJWT verifies issued HS256 signatures with the configured key, rejects a different key, and confirms only sub/exp claims with the approved lifetime |
| POOL-01 | Stage 3, NFR-09 | Application lifecycle reuses one engine/factory across requests and disposes once at shutdown, preserving bootstrap behavior |
| AUTH-06 | NFR-02 | Customer cannot create, update, delete events or add seats |
| AUTH-07 | NFR-02 | Public registration cannot create admin |
| AUTH-08 | NFR-01 | Reject tampered, expired or malformed tokens, disallowed algorithms, missing required claims and nonexistent users |
| AUTH-09 | FR-04, FR-05, FR-09–11 | Unauthenticated access to protected operations is rejected |
| AUTH-10 | NFR-02, NFR-05 | Current database role and verified identity govern access; client identity/role fields cannot override them |
| JWT-03 | NFR-01 | Decoder accepts issued HS256 tokens, rejects altered signatures/algorithms and missing or invalid required claims, and returns a BIGINT-compatible identity without disclosure |
| AUTH-12 | NFR-01, NFR-09 | Bearer header extraction and token/user rejection produce identical generic 401 responses with a Bearer challenge |
| AUTH-13 | NFR-02, NFR-05 | Current-user dependency returns only ID/database role; deleted users are rejected and role changes take effect without token replacement |
| AUTH-14 | NFR-04, NFR-09 | Separate authentication connections do not see or commit uncommitted service writes; normal/missing-user/database-error paths release resources |
| ADMIN-01 | NFR-02 | Administrator access succeeds with verified ID/role; customer access returns 403 before the handler runs, with no retained authentication connection |
| ADMIN-02 | NFR-01, NFR-02 | Missing/invalid authentication and deleted administrators retain 401/Bearer responses rather than becoming forbidden or authorized |
| ADMIN-03 | NFR-02 | Token/query/header role or identity fields cannot grant admin access; committed role changes take effect with the same token |
| ADMIN-04 | NFR-02, NFR-10 | Authorization delegates authentication to get_current_user and adds no JWT/configuration/database work |
| PROV-01 | NFR-01, NFR-02 | CLI creates a canonical administrator with a verifiable Argon2id hash, preserving boundary-length and Unicode/whitespace passwords |
| PROV-02 | NFR-01, NFR-07 | Invalid input creates no row; duplicate customer/admin emails preserve all existing account fields |
| PROV-03 | NFR-07, NFR-09 | A native failure after flushing the admin insert rolls it back; CLI reports safe failure and disposes its engine |
| PROV-04 | NFR-01, NFR-09 | Password arguments, insecure input fallback, interruption and configuration errors fail without credential disclosure; help needs no settings |
| PROV-05 | FR-02, NFR-02 | CLI-provisioned administrator authenticates through the existing login endpoint |
| AUTH-11 | NFR-07 | Concurrent duplicate registration creates only one account |
| REG-01 | FR-01, NFR-01 | Public registration accepts boundary-length and unchanged Unicode/whitespace passwords, normalizes email, commits a customer and returns only id/email/role |
| REG-02 | FR-01, NFR-09 | Missing, invalid, null or wrongly typed email/password and invalid password lengths return redacted field-level 422 errors without inserts |
| REG-03 | FR-01, NFR-02 | Reject supplied admin/customer roles, identity and password_hash fields |
| REG-04 | FR-01, NFR-07 | Exact and case/whitespace-equivalent duplicate email returns 409 and preserves the original account/hash |
| REG-05 | FR-01, NFR-09 | Inject a non-unique constraint failure after insert; registration rolls back, returns generic 500 and exposes no password/hash |
| REG-06 | FR-01, NFR-10 | Repository writes remain uncommitted/invisible to an independent connection until the caller commits; caller rollback removes them |
| REG-07 | FR-01, NFR-07 | Independent service transactions contend on the email uniqueness lock; one succeeds, one raises DuplicateEmailError and only one customer persists |
| EVT-01 | FR-03 | Admin creates event |
| EVT-02 | NFR-07 | Duplicate event code rejected |
| EVT-03 | FR-04 | Upcoming events returned |
| EVT-04 | FR-05 | Search and filters work |
| EVT-05 | FR-06 | Admin updates event |
| EVT-06 | FR-07 | Eligible event deleted |
| EVT-07 | FR-08 | Available seats increased |
| EVT-08 | NFR-07 | Duplicate code rejected on update |
| EVT-09 | NFR-07 | Concurrent duplicate event creation/update preserves uniqueness |
| EVT-10 | NFR-03 | Concurrent seat additions preserve every increment |
| EVT-11 | NFR-03 | Ordinary event updates cannot overwrite seat availability |
| EVT-12 | FR-03, FR-06, FR-08 | HTTP validation rejects invalid/missing/extra fields, price precision errors, unzoned timestamps and non-integer quantities |
| EVT-13 | NFR-09 | Inject failure after insert/update/delete/increment; verify persisted rollback, safe JSON errors and released connections |
| EVT-14 | FR-04, FR-05, NFR-08 | Stable upcoming results, literal wildcards, AND predicates, half-open dates and inclusive prices execute in PostgreSQL |
| EVT-15 | NFR-03 | Observed PostgreSQL contention between additions and metadata updates preserves both operations |
| EVS-01 | FR-03, DB-01 | PostgreSQL generates distinct BIGINT identity event keys |
| EVS-02 | FR-03, NFR-11 | A committed Event persists across independent sessions/PostgreSQL backends |
| EVS-03 | NFR-07 | Named database uniqueness rejects duplicate event codes; differently cased codes remain distinct |
| EVS-04 | FR-03, DB-01 | All seven required event attributes reject explicit NULL |
| EVS-05 | FR-03, DB-01 | INR prices round-trip as Decimal with NUMERIC(12,2), including zero, positive and maximum values |
| EVS-06 | FR-03, DB-01 | Negative, NaN, infinite and out-of-range prices are rejected |
| EVS-07 | FR-03, DB-01 | Zero/positive availability is accepted; negative availability is rejected |
| EVS-08 | FR-03, DB-01 | TIMESTAMPTZ preserves the instant when read in a different database timezone |
| EVS-09 | Stage 4, NFR-11 | Upgrade creates events; event-only downgrade/re-upgrade preserves users and every existing user record |
| EVS-10 | Stage 4, NFR-11 | Registered Event metadata matches migrated columns, types, defaults and indexes |
| DB-01 | FR-01, FR-03, FR-09, FR-11 | Database rejects invalid required values, references, roles, statuses and numeric invariants |
| USR-01 | FR-01, DB-01 | PostgreSQL generates distinct BIGINT identity primary keys |
| USR-02 | FR-01, NFR-11 | A committed User can be loaded through an independent ORM session/connection |
| USR-03 | FR-01, NFR-07 | Database uniqueness rejects a duplicate canonical email without inserting a second row |
| USR-04 | FR-01, DB-01 | Database checks reject uppercase and surrounding space/tab email writes, preventing normalization bypass |
| USR-05 | FR-01, DB-01 | Customer/admin roles are accepted; unsupported and incorrectly cased roles are rejected |
| USR-06 | FR-01, DB-01 | Required user fields reject explicit NULL; the generated primary key is non-null |
| USR-07 | FR-01, DB-01 | Database-generated created_at is timezone-aware, including in a non-UTC session |
| USR-08 | Stage 3, NFR-11 | User migration upgrades, downgrades to base and upgrades again on the isolated test database |
| USR-09 | Stage 3, NFR-11 | Registered User metadata matches the migrated schema using native Alembic comparison, including types/defaults |
| DB-02 | Stage 2, NFR-09, NFR-11 | Configured SQLAlchemy engine connects as booking_test_user to booking_test using Read Committed; test URL is explicitly required and guarded |
| DB-03 | Stage 2, NFR-11 | Session factory creates distinct sessions bound to the supplied engine and simultaneous sessions use different PostgreSQL connections |
| DB-04 | Stage 2, NFR-09 | Normal session-scope exit closes its connection, ends session transaction state and returns checked-out connections to the pool |
| DB-05 | Stage 2, NFR-09 | Application and database exceptions propagate while session resources are released; subsequent sessions can query successfully |
| DB-06 | Stage 2, NFR-04, NFR-11 | Uncommitted rows are invisible to an independent connection; successful native write-scope exit makes committed rows visible |
| DB-07 | Stage 2, NFR-04 | Normal exit from a plain session scope does not commit uncommitted changes |
| DB-08 | Stage 2, NFR-04 | Application and database errors roll back multiple prior writes, leaving no partial changes visible to another connection |
| TX-01 | NFR-04 | Authentication lookup does not interfere with service transaction ownership |
| BOOK-01 | FR-09 | Successful booking |
| BOOK-02 | FR-09 | Invalid quantity rejected |
| BOOK-03 | FR-09 | Insufficient seats rejected |
| BOOK-04 | FR-09 | Past event rejected |
| BOOK-05 | FR-09 | Correct total price stored |
| BOOK-06 | NFR-04 | Failed insertion rolls back seats |
| BOOK-07 | NFR-03 | Concurrent booking prevents overselling |
| BOOK-08 | FR-09 | Price remains unchanged after event price update |
| BOOK-09 | FR-09, NFR-03 | Booking waiting across event start is rejected without consuming seats |
| CANCEL-01 | FR-11 | Successful cancellation |
| CANCEL-02 | NFR-05 | Another user's cancellation rejected |
| CANCEL-03 | FR-11 | Past event cancellation rejected |
| CANCEL-04 | FR-11 | Repeated cancellation rejected |
| CANCEL-05 | NFR-06 | Concurrent cancellation restores seats once |
| CANCEL-06 | NFR-04 | Failed cancellation rolls back changes |
| CANCEL-07 | FR-11, NFR-06 | Cancellation waiting across event start is rejected without changing status or seats |
| CONC-01 | NFR-03, NFR-06 | Booking, cancellation and seat additions preserve combined seat changes |
| MYBOOK-01 | FR-10 | Customer sees own bookings |
| MYBOOK-02 | NFR-05 | Other customers' bookings are excluded |

Expand this initial matrix as acceptance criteria are finalized.

## 4. Concurrency Test Design

All concurrency cases use independent connections and committed setup data.
Coordinate overlap explicitly, bound test waits, and assert final persisted state.
Launching concurrent requests alone is not sufficient evidence.

Rollback tests inject failure between seat deduction and booking insertion,
and between cancellation status change and seat restoration. Neither operation
may leave a partial result.

Stage 4 policies are approved in SPEC.md. Test duplicate-code creation/update
races and atomic seat additions during their owning checkpoints. Add coordinated
booking/edit/delete interleavings in Stage 5 before enabling bookings, enforcing
the prohibition on deleting/rescheduling an event with any booking history.

### BOOK-07 — Prevent Overselling

Arrange:
- Create an event with five available seats.
- Create two authenticated customers.

Act:
- Submit two concurrent requests for four tickets each.
- Use independent PostgreSQL connections.
- Coordinate execution so the operations genuinely overlap.

Assert:
- Exactly one booking succeeds.
- The other request is rejected.
- Remaining availability is one.
- Exactly four tickets are confirmed.

### CANCEL-05 — Prevent Double Cancellation

Arrange:
- Create a confirmed booking for two tickets.

Act:
- Submit two concurrent cancellation requests.

Assert:
- Only one cancellation succeeds.
- Exactly two seats are restored.
- Booking status is cancelled.

## 5. TDD Workflow

RED:
- Write meaningful focused tests before implementation.
- Verify the expected failure.
- Commit verified RED under the user's standing authorization for the approved stage.

GREEN:
- Implement the minimum behavior.
- Verify the test passes.
- Commit verified GREEN and continue to the next approved checkpoint without pausing.

REFACTOR:
- Improve code where justified.
- Run affected focused tests; avoid nonessential refactoring.
- Run the complete suite once and update documentation at stage completion.
- Stop for significant ambiguity, unexpected failures, destructive operations or stage completion; new stages, pushes and merges require approval.

## 6. Test Environment

- Dedicated PostgreSQL test database.
- Isolated test data.
- Repeatable fixtures.
- Independent connections for concurrency tests.
- No dependency on production credentials.
- No SQLite substitution for PostgreSQL-specific behavior.

Backend CI reuses Compose initialization with generated credentials and a unique
project per run. Local checks validate workflow YAML, Bash syntax and credential
generation, plus locked installation, migrations and the full suite against local
PostgreSQL. Foundation hosted CI subsequently passed, as confirmed by the user.
The local checks and foundation run do not establish CI success for the new
authentication changes.
Current local results and remaining foundation items are recorded in README.md
and TASKS.md.

Checkpoint 3.1 uses the shared guarded URL/engine fixtures. Constraint-test
rows roll back; the ORM persistence test cleans up its committed synthetic row.
Migration tests require an empty users table, run serially and restore the
starting revision. No development database fallback or create_all is used.
RED baseline: 19 expected user-test failures and 22 existing tests passing.
GREEN: the unchanged 19 user cases pass; the complete suite reports 41 passes
and one existing Starlette/HTTPX warning. Explicit test-target Alembic upgrade,
downgrade, re-upgrade and check commands also pass. Native metadata comparison
with type/default checks reports no differences at head; constraint behavior is
verified directly by the user tests. Cleanup restores the original base revision
with only empty Alembic bookkeeping, and development remains unchanged.
The CI-style starting state is also verified locally: with head already applied
and DATABASE_URL absent, all 41 cases pass and fixture cleanup preserves head
with no user rows. The outer verification then restores the original base state.

Checkpoint 3.2 RED introduced 26 unit cases using only pytest and the standard
library, with function imports inside test bodies. Focused execution recorded 26
expected missing-module failures; the full suite retained 41 passes and the known
warning, without collection/setup errors. GREEN adds argon2-cffi 25.1.0 and the
three security helpers without modifying tests. Focused execution reports 26
passes in 2.12s; the complete suite reports 67 passes and the existing warning in
5.07s. Lockfile and dependency checks pass. Tests use synthetic passwords, compare
behavior rather than exact hashes/salts/timing, verify redaction and preserve the
separation between creation policy and raw verification.

Checkpoint 3.3 RED adds 22 PostgreSQL-backed cases. API tests set DATABASE_URL
explicitly to the guarded test URL before TestClient startup; no development
fallback is permitted. The shared migration fixture is opt-in for user and
registration modules and restores the starting revision. Registration tests run
serially and clean up newly created users while retaining preexisting rows.
The duplicate race uses independent connections, coordinated inserts and a held
first insert, requiring pg_blocking_pids to confirm an actual uniqueness wait
before release. Synchronization is bounded and worker transactions use a test-only
local lock timeout; application timeout configuration remains an open follow-up.
The fault test uses a native before_commit event to flush the insert and then
violate the role check, proving unrelated failures cannot be labeled duplicates.
RED recorded 22 expected failures and 67 existing passes, with the known warning
and no setup errors. GREEN executes the unchanged fault/race assertions: all 22
registration cases pass in 8.83s, including the actual pg_blocking_pids lock wait,
one successful/one duplicate registration, repository non-commit and rollback of
the inserted user after an unrelated constraint failure. The full suite reports
89 passes and the known warning in 12.01s. A separate local scope check confirms
that unrelated routes retain native validation behavior and app-level exception
handlers are unchanged. Email-validator 2.4.0 is locked; lockfile/dependency checks
pass without upgrading previous packages. Hosted CI has not been verified here.
Final database inspection confirms restoration to the original base revision,
only empty Alembic bookkeeping and no test users/probe tables. Development is
unchanged.

Checkpoint 3.4 RED adds 22 PostgreSQL login cases, seven signing/configuration
unit cases and one application engine-lifecycle case. Existing migration/URL/engine
fixtures are reused, and directly seeded synthetic users are removed by fixture
cleanup (including legacy-length credentials that registration correctly rejects).
PyJWT imports occur only after missing issuance/login behavior is reached; no
library installation or custom JWT/HMAC implementation is needed during RED.
PyJWT decoding here checks producer output only, not protected endpoints.
Expiration assertions check the 30-minute policy against the issuance interval,
not execution speed; no sleeps are used. The lifecycle test requires no database
connection and records the proposed correction rather than changing application code.
RED results: 30 expected failures, 89 existing passes and the known warning, with
no collection/setup errors. The pooling case observed two engines instead of one.

Approved GREEN implements login, masked signing configuration, PyJWT 2.15.1
issuance and ADR-012 without modifying the approved tests. Focused execution:
30 passed, one known warning in 3.19s. Complete PostgreSQL-backed suite: 119 passed,
one known warning in 9.49s, including all 22 registration cases and their concurrent
duplicate/rollback checks. JWT signatures, string subjects, 30-minute expiration,
wrong-key rejection, redaction, legacy passwords and authentication-session cleanup
pass. Lockfile and dependency checks pass with previous package versions retained.

Additional local probes confirm that missing accounts and wrong passwords each
perform one actual Argon2 verification with no checked-out connections afterward;
this is a work-path check, not a constant-time assertion. Concurrent first requests
reuse one engine/factory, disposal occurs once per lifespan, and a later lifespan
constructs fresh resources. Health/OpenAPI remain independent of database/JWT
configuration. Database inspection confirms original migration state and no
remaining test rows/probe tables; development is unchanged. Hosted CI has not
been verified for Checkpoint 3.4. Database timeout handling remains open in TASKS.md.

Checkpoint 3.6 RED adds 18 decoder unit cases and 17 PostgreSQL-backed identity
cases. Unit cases define acceptance of existing issued tokens and rejection of
expired, malformed, payload-tampered, incorrectly signed, HS384 and unsigned tokens;
missing/invalid subject or expiration claims; and subjects outside the positive
BIGINT range. All rejection paths require one generic error without token/key
disclosure. No expiration tests depend on sleeps or execution speed.

Integration cases use the existing guarded database and opt-in migration fixtures.
A local test-only FastAPI route exercises get_current_user without adding an
application endpoint. They specify bearer extraction, generic 401/Bearer responses,
deleted-user rejection, database-backed roles despite token claims, primary-key
lookup, and cleanup after a native PostgreSQL lookup error. The transaction case
holds an uncommitted role change, requires authentication to read the old committed
role on a different PostgreSQL backend, confirms no commit/retained read connection,
then rolls back and checks persisted state.

RED focused result: 35 expected failures and one known warning in 2.94s. Complete
suite: 35 failed, 119 passed and one known warning in 11.28s, including all 22
registration and 22 login cases passing. Every new failure is a test-body
ImportError for decode_access_token, get_current_user or get_user_by_id; none are
collection, configuration or fixture errors. During RED, application code, existing
tests, models, migrations and dependency files were unchanged. Test fixtures restore the
original migration state and remove synthetic users. Hosted CI has not been
verified for this checkpoint. The database-timeout follow-up remains open.

Approved GREEN implements the decoder, primary-key lookup and current-user
dependency without modifying tests or dependencies. Focused execution reports
35 passed, one known warning in 2.22s. The complete suite reports 154 passed,
one known warning in 11.59s, including 22 registration, 22 login and the existing
engine-lifecycle cases. All token rejection and disclosure assertions pass.
The database tests verify role changes with the same token, deleted-user rejection,
zero retained authentication connections, independent PostgreSQL backends while a
write remains open, no authentication commits, and persisted rollback outcomes.
An injected native lookup error returns 500, cleans up and permits a later request.

Additional local probes confirm missing/short/unsupported signing keys and malformed
database configuration return 500 without a Bearer challenge or secret disclosure;
invalid tokens are rejected before database initialization. The positive BIGINT
maximum is accepted, and string/boolean expiration claims are rejected. Test
database cleanup restores the original revision with no synthetic users/probe
tables; development is unchanged. These are local results, not hosted CI evidence.

Checkpoint 3.7 RED adds nine administrator-authorization cases in one integration
module, reusing guarded database/migration fixtures, the session factory and user
repository. Native fixture inserts create synthetic admin/customer rows only;
they do not introduce administrator-provisioning functionality. A test-only route
depends on the proposed require_admin dependency. Cases require admin success,
customer 403 without a challenge or handler execution, unchanged 401/Bearer errors
for missing/malformed/incorrectly signed tokens and deleted administrators, no
privilege escalation through JWT/query/header fields, and role changes using the
same token. Connection counts must be zero before an allowed handler and after
denial. A native get_current_user override proves authorization reuses the verified
identity without needing JWT/database configuration or opening another engine.
The existing transaction-independence and cleanup cases remain regression checks.

RED focused result: nine expected failures, one known warning in 3.08s. Complete suite:
nine failed, 154 passed, one known warning in 12.53s. All new failures are test-body
ImportErrors for require_admin, with no fixture/collection errors or skips. Docker
Desktop and the existing PostgreSQL container were started before execution.
During RED, existing tests and application/dependency files were unchanged. Database fixtures
remove synthetic users and restore the starting migration state; development is
unchanged. Hosted CI is unverified for this checkpoint; the timeout follow-up remains
open. Stage 4 still must verify authorization on each real event mutation endpoint.

Approved GREEN appends require_admin to dependencies.py without changing approved
tests, existing functions or dependencies. Focused execution: nine passed, one
known warning in 2.02s. Complete suite: 163 passed, one known warning in 12.07s.
All nine role/access assertions now execute successfully: the authentication
override is called once without an engine, customer and unauthenticated requests
never reach the handler, 403 has no challenge while 401 retains Bearer, and role
changes/deletion take effect with the same token. Checked-out authentication
connections are zero before authorized handlers and after forbidden responses.
The 17 current-user, 18 decoder, 22 registration, 22 login and existing lifecycle/
transaction cases also pass. Cleanup restores the original database state with
no test users or probe tables; development is unchanged. No new production route
or administrator provisioning is implemented. Results are local; hosted CI remains
unverified and database timeout handling stays open in TASKS.md.

Checkpoint 3.8 RED adds seven CLI unit cases and eleven PostgreSQL integration
cases. Unit cases define rejection of password arguments without echo/prompt,
failure on GetPassWarning, safe EOF/keyboard cancellation, redacted missing/invalid
database configuration and the actual Python module --help entrypoint. Integration
cases reuse guarded database/migration fixtures and native repository/session APIs;
getpass is patched with synthetic passwords rather than asking for real credentials.
They require canonical admin creation for 15/128-character and unchanged Unicode/
whitespace passwords, four invalid-input rejections, preservation of existing
customer/admin accounts, rollback after a flushed insert followed by a native role
check violation, engine disposal, and authentication through existing HTTP login.
Per-case cleanup retains preexisting rows and removes synthetic additions.

RED focused result: 18 expected failures, one known warning in 1.60s. Complete suite:
18 failed, 163 passed, one known warning in 11.36s, with no collection/setup errors
or skips. Seventeen cases fail on a test-body import of missing app.create_admin;
the subprocess --help case fails because that module entrypoint is absent. No
provisioning or new rollback/login assertion is claimed passing during RED.
During RED, existing application code, tests, models, migrations and dependencies were unchanged.
Cleanup restores the original database state; development is unchanged. At RED,
hidden terminal behavior was unverified and the input contracts used mocked
getpass. Hosted CI is unverified; database timeout handling remains open.

Approved GREEN passes all 18 unchanged cases in 3.02s, with one known warning.
Complete suite: 181 passed, one known warning in 14.37s. The native before_commit
fault verifies an admin insert was flushed before an unrelated constraint failure;
the service rolls it back, reports generic failure and disposes the CLI engine.
Duplicate customer/admin rows retain all original fields. Success and failure
paths release resources; the provisioned admin authenticates through existing login.
All registration, JWT, authorization, transaction and lifecycle regressions pass.

Actual module probes verify --help exits 0 without settings, rejected password/
role arguments and malformed --help values exit 2 without disclosure, and unmocked
getpass refuses its unsafe fallback with exit 1. A real Windows terminal/PTY accepts
a synthetic password without echo; the CLI reports invalid-email exit 2 before any
database access. No development account is created. This terminal check covers the
observed Windows environment; it is not cross-platform CI evidence. Database cleanup
restores the starting state with no synthetic accounts. Approved tests, dependencies,
models and migrations remain unchanged; hosted CI is unverified and timeouts remain
tracked in TASKS.md.

Stage 3 close-out RED appends one regression to test_login.py, reusing the existing
client, synthetic persisted-user and migration fixtures. A sufficiently long but
unsupported PEM-shaped signing key reaches PyJWT issuance after valid credentials;
the response must retain generic JSON 500 handling. In RED, status 500, no Bearer
challenge, password/hash/key redaction and connection release passed. The test failed
at text/plain versus application/json, before the expected JSON body assertion.
Focused result: one expected failure, one known warning in 1.24s. Full suite:
one failed, 181 passed, one known warning in 13.68s, without skips or setup errors.
No application code or existing test functions were changed during RED.

Approved GREEN imports InvalidKeyError and adds it to the existing login server-error
handler, without broad exception handling or changes to the approved test. Focused
result: one passed, one known warning in 0.96s. Complete suite: 182 passed, one known
warning in 13.61s. The regression now verifies the full JSON body as well as status,
redaction and cleanup; configuration failures remain 500 rather than 401. All existing
authentication, authorization, registration, provisioning and transaction cases pass.
Database cleanup restores the starting state; development is unchanged. Dependencies
and migrations were unchanged. GREEN was approved and merged into main at 80dff45.
Hosted [Backend tests run 49010572622](https://github.com/aditya9515/Automated-booking-system/actions/runs/49010572622)
is independently verified successful for that main commit, including migration
checks and the full suite. Earlier CI-unverified notes record checkpoint-time
evidence and are superseded by this merged Stage 3 result. Timeouts remain open.

Checkpoint 4.1 RED adds event persistence, constraints and migration tests in
test_events.py. Reuse the existing guarded database_engine/test_database_url and
user_migrations fixtures without renaming or refactoring them. Missing event
objects are checked/imported inside test bodies, not during collection/setup.
Constraint probes use rolled-back transactions/savepoints; committed ORM data
is explicitly deleted. The migration test inserts a synthetic user at the users
revision, compares all user records across event upgrade/downgrade/re-upgrade,
and restores head before fixture teardown restores the original revision.
PostgreSQL may reject infinity through NUMERIC precision itself (22003); NaN
must also be excluded, since a non-negative check alone is insufficient.
Baseline before adding the event cases: 182 passed, one known warning in
348.39s. Focused RED: 26 failed in 58.92s, with no collection/setup errors or
warnings. Twenty-three cases fail on the explicit missing-events-table check;
one fails importing the missing Event model, one requires a revision following
users, and one requires registered Event metadata. During RED the constraint,
persistence and preservation assertions were not reached without those objects.
Focused cleanup restores base with only empty Alembic bookkeeping, no users/events
and zero checked-out probe connections. Complete RED: 26 failed, 182 passed and
one existing Starlette/HTTPX warning in 409.14s, with no collection/setup errors
or skips. All failures are the same 26 event cases; all earlier authentication,
authorization, provisioning, transaction and migration tests pass unchanged.
Final inspection again matches the original base revision, table list and user
record fingerprint; no test users/events remain. Application code, existing
tests, migration files and dependency configuration were unchanged during RED.
RED was approved and committed as 1adad9b. Hosted Stage 3 CI is verified above;
no hosted Stage 4 verification is claimed here.

Approved Checkpoint 4.1 GREEN implements only Event, model registration and
revision 8603ba82aac8 after users, preserving all approved tests and dependencies.
Focused result: 26 passed in 76.20s, with no warnings, skips or setup errors.
These assertions now verify PostgreSQL-generated identity, independent-session
persistence, code uniqueness/case sensitivity, nullability, Decimal price bounds,
nonfinite rejection, seat checks and timezone-aware persistence. The migration
case seeds a synthetic user at the users revision and verifies every user record
across event upgrade/downgrade/re-upgrade; metadata and CHECK names/index agree.
An independent native Alembic command check also verifies upgrade, downgrade to
bf9ca0d07a7f, re-upgrade, current head and two successful check commands reporting
no new upgrade operations. Finally it restores the original base revision, table
list and user fingerprint, with zero checked-out probe connections. Full GREEN
result: 208 passed, one existing Starlette/HTTPX warning in 426.13s, with no errors,
skips or test changes. All 182 previous cases remain green alongside the 26 event
cases, compared with RED's 26 failures/182 passes. Final database inspection
matches the original base revision, table list and user fingerprint; no test
users/events remain. No database timeout failures occurred, although the local
full suite takes about seven minutes. Timeout configuration remains open in
TASKS.md. These are local results. GREEN was approved/committed; later Stage 4
checkpoints followed the user's authorized autonomous RED/GREEN workflow.

### Stage 4 Completion Verification

| Checkpoint | Focused RED failures | Focused GREEN passes | GREEN seconds |
|---|---|---|---|
| 4.2 Creation | 59 | 59 | 253.50 |
| 4.3 Listing | 5 | 5 | 26.17 |
| 4.4 Search | 17 | 17 | 76.56 |
| 4.5 Modification | 13 | 13 | 61.67 |
| 4.6 Deletion | 4 | 4 | 21.84 |
| 4.7 Seat addition | 17 | 17 | 80.51 |

Each RED failed for absent endpoint/repository/service functionality, without
collection/setup errors, and was committed before implementation. Each GREEN
ran unchanged tests. Complete regression was run once at stage completion:
**323 passed, 1 existing Starlette/HTTPX warning in 939.96s**, with no failures
or skips. The original 208 tests remain unchanged and successful, alongside
115 new endpoint cases. No intermediate complete-suite runs were performed.

Concurrency uses independent connections, pg_blocking_pids and committed outcomes.
Create/update races retain unique codes; additions preserve their sum and cannot
be overwritten by metadata updates. Synchronization and local lock timeouts are
test-only; the application timeout policy remains open.

Post-suite test-target Alembic upgrade/check/current passes at 8603ba82aac8 with
no new upgrade operations. Restore returns to base, empty Alembic bookkeeping
and identical user/event fingerprints, with no data retained. The prior tests,
models, migrations, security and dependencies are unchanged. All six event routes
and bearer requirements appear in OpenAPI without database configuration.
Hosted Stage 4 CI is not claimed; no push was performed.

Observed costs: event migration round-trip 12.55s; module/database fixture setup
about 6.2–6.3s. No database timeout failures occurred. Existing test infrastructure
was not optimized or refactored. Database-timeout handling remains open.

## Stages 5–6 — Booking Verification

| Checkpoint | Intended RED failures | GREEN focused result |
|---|---|---|
| Model/migration | 6 in 19.80s | 6 passed in 26.23s |
| Booking creation | 10 in 28.29s | 10 passed in 49.04s |
| Owner-filtered history | 2 in 11.57s | 2 passed in 13.74s |
| Cancellation and event guards | 7 in 26.33s | 37 passed in 178.52s, including 30 existing event mutation cases |

The added lock-wait rescheduling/deletion verification contributes two passing
cases in 15.78s against the already implemented behavior, without an artificial
RED. The 27 new cases leave all existing tests unchanged. Initial PostgreSQL
setup errors were resolved by starting Docker Desktop and the existing container;
only subsequent intended missing-functionality failures count as RED evidence.

BOOK-01–08 are covered by persistence, strict quantity boundaries, backend price
snapshots, insufficient/past rejection, rollback and real overselling contention.
MYBOOK-01–02 cover owner filtering, both statuses, nested event data and stored
price independence. Cancellation tests cover ownership, late/repeated rejection,
rollback, simultaneous requests and fresh-time checks after actual event lock
waits. Event-history guards and capacity reservation have API checks. Race tests
assert pg_blocking_pids on independent connections and committed outcomes after
rescheduling/deletion. Earlier event mutation concurrency tests remain unchanged.

Broader combined booking/cancellation/addition schedules are a targeted follow-up,
not an exhaustive claim. Application database timeouts remain open. The known
Starlette/HTTPX warning persists. Current branch hosted CI has not been run.
Final complete suite: **350 passed, 1 known warning in 1073.09s**. All 323 previous
tests remain successful. Independent test-target upgrade/check/current,
downgrade of bookings and re-upgrade/check pass at 93c03a9f2841 with no metadata
differences. Cleanup restores the starting base state and empty alembic_version;
no user, event or booking data remains. OpenAPI lists all three authenticated
booking routes without requiring database settings. The event migration
round-trip took 12.47s; repeated integration fixture setup took around 6.3s.
No infrastructure optimization or dependency changes were introduced.

## 7. Completion Criteria

- All required business rules have corresponding tests.
- Authorization and ownership are verified.
- Transaction rollback is verified.
- Concurrency scenarios are verified.
- Regression tests pass.
- Actual test results are recorded in the final test report.

Do not claim tests pass until they have been executed.

## Stage 7 — Frontend Verification

| Area | Cases | Evidence |
|---|---|---|
| API and authentication | 9 | Headers, JSON/204, safe validation/network errors, exact passwords, customer registration, protected navigation, expiry and database role navigation |
| Discovery | 5 | Real contract fields, all seven search parameters, offset-aware dates, loading/empty/error feedback and server-side 401 |
| Booking | 8 | Exact paise totals, strict quantities, sold-out/started controls, actual payload, authoritative errors and availability refresh |
| History and cancellation | 4 | Stored totals, both statuses, eligibility, cancellation refresh and rejected-operation integrity |
| Administration | 6 | Creation, metadata-only edits, deletion confirmation/204, strict seat additions and server 409/403 |
| Integration boundaries/routing | 4 | Precise timestamp preservation, background-tab expiry, actual homepage and direct customer admin denial |
| Backend identity endpoint | 3 PostgreSQL tests | Intended RED 404s; GREEN returns only ID/role, current database role changes, one existing authentication query, cleanup and invalid-auth 401/Bearer |

Complete frontend suite: **36 passed across eight files in 9.41s** after removing
two unused development helpers. TypeScript, ESLint and
production build pass. The first full run found a discovery test locator matching
both the correct per-ticket price and the correct one-ticket total; the assertion
was narrowed to the intended per-ticket price without changing behavior or
weakening its expected value. No existing backend tests were modified.

Real Edge browser verification runs the production build through the Vite proxy
against actual FastAPI and PostgreSQL. It exercises all eleven required endpoints
and /auth/me, registration/login, customer admin denial plus actual server 403,
admin create/update/add/delete, every search filter, booking/history/cancellation,
409 booked-event deletion/rescheduling restrictions, logout/reload and a 390px
no-horizontal-overflow assertion. Four screenshots come from this run's disposable
fixtures, not mocked page data. Only the isolated test database is used; original
migration state and empty row counts are restored, and temporary servers close.
Playwright is a tool-only optional verification dependency, not an application or
locked backend dependency. The harness requires installed Microsoft Edge and an
empty isolated database at base and must not run concurrently with backend database tests.

Real-browser RED caught mobile filter overflow; zero-minimum grid tracks resolved
it. A separate RED regression caught timestamp truncation during metadata-only
editing; unchanged timestamps are now preserved exactly. Early verification
harness issues (import working directory, ambiguous feedback selector and an
orphaned Node shim process blocking Vite preview) were corrected without claiming
those attempts succeeded. The final real-browser run passed and cleanup passed.

Current branch hosted CI is unverified. No cross-browser or formal WCAG audit is
claimed. Database timeouts and complete cross-session AI-history coverage remain
tracked. Final backend regression: **353 passed, one known warning in 1156.20s**.
All 350 preexisting tests remain unchanged and passing, including migration
round-trips and metadata checks. Post-suite inspection confirms base revision and
only empty Alembic bookkeeping. No test records remain.
