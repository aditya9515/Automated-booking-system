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
- [x] Verify the backend workflow on GitHub Actions (successful foundation CI and merge into main confirmed by the user)

Checkpoint 7 local verification: fresh locked environment, dependency/import
checks, test-target Alembic commands, HTTP smoke checks and all 22 tests passed.
The foundation was accepted and merged into main after successful CI, as confirmed
by the user. The existing connection/lock/statement-timeout task remains an open
follow-up; it is not implemented or waived by Checkpoint 3.1.

Exit criteria:
The application starts, migrations execute and tests can run.

## Stage 3 — Authentication

Dependencies: Foundation; user model and migration are included in this stage.

- [x] Approve email trim/lowercase normalization and EmailStr/email-validator validation
- [x] Approve unchanged 15–128 character passwords, Argon2id/argon2-cffi, PyJWT HS256, 30-minute lifetime and environment signing secret with at least 256 bits of randomness
- [x] Approve customer-only public registration and controlled local administrator CLI
- [x] 3.1 — Create user model/migration with generated identity, canonical email uniqueness, role constraints and database creation timestamp
- [x] 3.1 RED — Write and execute PostgreSQL schema/model/migration tests (19 expected failures; 22 existing tests pass; no setup errors)
- [x] 3.1 — Review RED, approve GREEN, implement the user model/migration and verify regressions (19 user cases and all 41 regression cases pass)
- [x] 3.1 — Review GREEN and approve committing before proceeding to 3.2 (approved; rewritten commit 6bdfa8a is present)
- [x] 3.2 — Password hashing and verification, including wrong-password and malformed-hash cases (all 26 password cases pass; complete suite: 67 passes, one known warning)
- [x] 3.2 RED — Define and execute 26 focused password cases (26 expected missing-security-module failures; all 41 existing tests pass)
- [x] 3.2 — Review RED and approve GREEN before implementing functions or adding argon2-cffi
- [x] 3.2 — Review GREEN and approve committing before proceeding to 3.3 (complete; rewritten commit 4995999 is present)
- [x] 3.3 — Registration and duplicate-email handling; finalize remaining schemas/errors before RED
- [x] 3.3 RED — Define the registration contract and execute 22 PostgreSQL-backed cases (22 expected failures; all 67 existing tests pass; no setup errors)
- [x] 3.3 — Review RED and approve GREEN before adding registration code or email-validator
- [x] 3.3 — Verify customer-only registration, rollback and coordinated duplicate-email races using independent PostgreSQL connections (all 22 cases pass; observed uniqueness lock wait and single persisted customer)
- [x] 3.3 — Review GREEN and approve committing before proceeding to 3.4 (complete; rewritten commit 93789ed is present)
- [x] 3.4 — Login and JWT issuance: normalized email lookup, raw password verification, generic credential errors and secure signing settings/claims
- [x] 3.4 RED — Define/execute 30 cases: 30 expected failures, all 89 existing tests pass, one known warning and no setup errors
- [x] 3.4 — Review RED and approve GREEN, including the application-lifespan pooling correction in ADR-012
- [x] 3.4 — Add PyJWT and implement settings, issuance, repository lookup and login using existing security/database infrastructure
- [x] 3.4 — Correct request-scoped engine creation; verify lazy application-level pool ownership, independent sessions and shutdown disposal
- [x] 3.4 — Review GREEN and obtain commit approval before proceeding to 3.6 (approved; rewritten commit 7c42439 is present)
- [x] 3.6 — JWT validation and current-user identification; verify authentication reads do not interfere with service-owned writes
- [x] 3.6 RED — Define and execute 18 decoder cases and 17 PostgreSQL-backed identity cases (35 expected missing-function failures; all 119 existing cases pass; no setup errors)
- [x] 3.6 — Review RED and approve GREEN before implementing the decoder, current-user dependency and primary-key repository lookup
- [x] 3.6 — Review GREEN and obtain commit approval before proceeding to 3.7 (approved; rewritten commit bf94951 is present)
- [x] 3.7 — Administrator authorization using the current database role; test dependencies without implementing event endpoints
- [x] 3.7 RED — Define and execute nine administrator-authorization cases (nine expected missing-require_admin failures; all 154 existing cases pass; no setup errors)
- [x] 3.7 — Review RED and approve GREEN before implementing require_admin in the existing dependency module
- [x] 3.7 — Review GREEN and obtain commit approval before proceeding to 3.8 (approved; rewritten commit a9bb96d is present)
- [x] 3.8 — Controlled local administrator CLI without public role assignment, default passwords or silent promotion of existing customers
- [x] 3.8 RED — Define and execute seven CLI unit and eleven PostgreSQL provisioning cases (18 expected missing-module/entrypoint failures; all 163 existing cases pass; no setup errors)
- [x] 3.8 — Review RED/CLI contract and approve GREEN before adding app.create_admin and the fixed-admin service
- [x] 3.8 — Verify hidden terminal input and safe failure without echo fallback during GREEN (Windows terminal, synthetic input, no database access)
- [x] 3.8 — Review GREEN and approve Checkpoint 3.8 completion (approved; rewritten commit d2de6bf is present)
- [x] Stage 3 close-out — Verify all 14 corrected attribution trailers, two preceding empty lines, preserved trees and seven RED/GREEN pairs
- [x] Stage 3 close-out RED — Add unsupported signing-key response regression (one expected failure; all 181 earlier tests pass)
- [x] Stage 3 close-out — Review RED and approve the minimal GREEN InvalidKeyError mapping in the login API
- [x] Stage 3 close-out GREEN — Preserve JSON 500, credential redaction and cleanup for unsupported signing keys (regression and all 182 cases pass)
- [x] Stage 3 close-out — Review GREEN and approve commits, push, merge and Stage 4 planning (completed and merge confirmed by the user)
- [x] Verify merged Stage 3 main commit 80dff45 on hosted CI (Backend tests run 49010572622: success, migration and complete-suite steps passed)

Checkpoint 3.8 is complete and approved. The former separate 3.5 login scope was
included in 3.4; later checkpoint identifiers remain unchanged. Commit references
above follow the corrected history. Attribution correction is approved and complete;
all 14 commit trees, subjects/descriptions and seven RED/GREEN pairs were preserved.

Stage 3 is complete and merged into main at 80dff45. The close-out pair is
fa2b4f8 (RED) / 80dff45 (GREEN); the approved message-only correction preserved
all 16 commit trees and eight RED/GREEN pairs. The close-out local suite recorded
182 passes and the known warning. Hosted main CI is now independently verified:
[run 49010572622](https://github.com/aditya9515/Automated-booking-system/actions/runs/49010572622)
passed migration checks and the complete backend suite. Complete AI-history
coverage remains a separate open requirement; the database-timeout task remains open.

Exit criteria:
Protected endpoints can reliably identify users and enforce roles.

## Stage 4 — Event Management

Dependencies: Authentication and authorization; event model and migration are included in this stage.

- [x] Approve Stage 4 plan and contracts in SPEC.md / ARCHITECTURE.md / ADR-013
- [x] Select INR-only Decimal/NUMERIC(12,2) prices, case-sensitive trimmed codes, aware timestamps and no initial pagination
- [x] Approve matching, AND filters, inclusive price bounds, half-open date range and deterministic upcoming ordering
- [x] Approve metadata-only PUT and no deletion/rescheduling once any booking history exists; enforce booking-dependent rules in Stage 5 before enabling booking
- [x] Repair only the approved malformed Codex reference: preserve original bytes outside refs, quarantine that file, verify traversal/fetch and unchanged project branch heads/other Codex references
- [x] 4.1 RED — Execute 26 schema/model/migration cases: focused 26 expected failures; complete suite 26 failed, 182 passed and one known warning, with no collection/setup errors
- [x] 4.1 — Review RED and commit it before Event implementation (user confirmed; commit 1adad9b)
- [x] 4.1 — Review GREEN and commit it (approved; spacing-only GREEN repair 2375d6e → e4026bc preserves the tree, identities and dates)
- [x] 4.1 GREEN — Add Event and revision 8603ba82aac8 with identity, unique-code, finite-price and availability constraints; all 26 unchanged event cases and 208 regression cases pass, with users preserved and metadata/cleanup verified
- [x] 4.2 — Administrator creation: validate inputs, enforce database code uniqueness, verify rollback and coordinated duplicate races
- [x] 4.3 — Authenticated upcoming listing: database-time boundary, sold-out events, stable ordering and cleanup
- [x] 4.4 — Authenticated database-side search: all approved filters, literal wildcard handling, combined/boundary/invalid-range tests
- [x] 4.5 — Administrator metadata replacement: reject seat/identity fields, preserve availability, verify duplicate update conflicts and rollback
- [x] 4.6 — Administrator deletion: eligible 204, missing 404, denied permissions and rollback; booking-history enforcement belongs to Stage 5
- [x] 4.7 — Administrator atomic seat addition: positive integers, overflow protection, concurrent increments and metadata-update interleavings
- [x] Verify each real event endpoint's authentication/admin requirements, session cleanup and service-owned transactions

Stage 4 is complete under the user's authorized autonomous RED/GREEN workflow.
All six event endpoints are implemented. One stage-end suite reports 323 passed,
one known warning in 939.96s. The original 208 tests and the 4.1 model/migration,
security and dependency baseline remain unchanged through 4.2–4.7. Alembic upgrade/check/current/
restore passes at 8603ba82aac8. Final database state matches the original base
revision, table list and user/event fingerprints; no test data remains.
The database-timeout follow-up remains open. No push, merge or Stage 5 work was performed.

| Checkpoint | RED commit / expected failures | GREEN commit / focused passes |
|---|---|---|
| 4.2 Creation | 54cf8d7 / 59 | 18957bb / 59 |
| 4.3 Listing | e942abf / 5 | dde1cb9 / 5 |
| 4.4 Search | 6f01e25 / 17 | 5729203 / 17 |
| 4.5 Modification | 4c1000e / 13 | 0db694b / 13 |
| 4.6 Deletion | 0ef406d / 4 | a52447e / 4 |
| 4.7 Seat addition | 176573f / 17 | 8763d15 / 17 |

All new raw messages have the canonical Codex trailer with exactly two preceding
empty lines. Existing RED commit 1adad9b has only one; the user explicitly directed
that it and its descendants remain unchanged. The earlier authorized GREEN-only
repair has backup codex/backup-events-4-1-attribution-2375d6e. No further history
rewrite was performed. Hosted Stage 4 CI awaits an authorized push. The current
Codex share record is refreshed; complete cross-session coverage remains open.

Verified RED results: focused 26 expected failures in 58.92s; full suite 26 failed,
182 passed, one known warning in 409.14s. Failures are confined to the missing
event table/model/metadata/migration. Post-run inspection restores the original
base revision with only empty Alembic bookkeeping and no user/event data.
During RED, application code, existing tests, migrations and dependencies were unchanged.

Exit criteria:
Administrators manage events and customers discover them.

## Stages 5–6 — Booking and Booking Management

Dependencies: Authentication and event management. Implementation is on
feat/booking-management; no frontend work, push or merge is authorized here.

- [x] Booking model/migration: identity, restrictive foreign keys, quantity/total/status constraints and indexes
- [x] Authenticated atomic booking, strict quantities, price snapshot, fresh-time eligibility and rollback
- [x] Owner-filtered history retaining confirmed and cancelled records
- [x] Owner-only cancellation with event-before-booking locks and exactly-once seat restoration
- [x] Block deletion/rescheduling for all booking history, including cancellations
- [x] Bound availability plus outstanding confirmed tickets for cancellation capacity
- [x] Verify real overselling contention, repeated concurrent cancellation and eligibility after lock waits
- [x] Verify booking blocked by concurrent rescheduling/deletion and persisted outcomes
- [x] Define contracts before RED; clients inspect history after uncertain responses rather than blindly retrying
- [x] Complete final regression and independent migration verification: 350 passed, one known warning; metadata and cleanup checks passed
- [ ] Extend combined cancellation/booking/addition interleavings if later failures or final review justify additional coverage

| Checkpoint | RED / cases | GREEN / focused result |
|---|---|---|
| Booking model/migration | a6d2af7 / 6 failures | 5da3b1e / 6 passed |
| Ticket booking | 50c0c5e / 10 failures | b8f2cbc / 10 passed |
| Personal history | 6bafd77 / 2 failures | 9b75450 / 2 passed |
| Cancellation and event guards | cad9dee / 7 failures | 2602574 / 37 passed including existing modification/seat tests |

Additional verification af6ccc4 adds two lock-wait event-race tests; both passed
against the existing GREEN implementation, so no artificial RED was claimed.
Initial Docker Desktop unavailability caused six setup errors, not a valid RED;
after starting the existing container, all intended RED failures were verified.
The application database-timeout follow-up remains open. Hosted CI and complete
AI-history coverage require later verification. Preserve the latest native Codex
conversation as a complete export or updated share link before submission; existing
Stage 4 snapshots do not cover this new work. Existing attribution discrepancy
in 1adad9b is unchanged as explicitly instructed; no history was rewritten.

Final verification: 350 passed, 1 known Starlette/HTTPX warning in 1073.09s.
No previous tests changed. Test-target upgrade/check/current and booking
migration downgrade/re-upgrade/check passed at 93c03a9f2841. Final cleanup
restored base with only empty alembic_version and no retained data. The three
booking routes and authentication requirements appear in OpenAPI without database
configuration. All nine implementation/test commit trailers were verified raw;
completion documentation uses the same canonical formatting. No push or merge.

Exit criteria: bookings cannot oversell; users see only their records; eligible
cancellation restores seats once, atomically with the status transition.

## Stage 7 — Frontend

Dependencies: Implemented authentication, event and booking APIs. Current branch:
feat/frontend. Deadline corrected by the user to December 13, 2026 at 22:00 IST.

- [x] Memory-only session, reload/expiry behavior and same-origin API proxy
- [x] React/TypeScript/Vite/Tailwind foundation, locked dependencies and testing environment
- [x] Fetch client and safe backend error handling
- [x] Registration/login, protected routes, logout and administrator navigation
- [x] Approved GET /api/auth/me extension with real RED/GREEN tests; no additional authentication query or JWT changes
- [x] Upcoming dashboard and all seven server-side search filters
- [x] Quantity selection, exact INR previews, booking feedback and availability refresh
- [x] Stored-total personal history, cancellation and status/availability refresh
- [x] Administrator creation, metadata-only editing, confirmed deletion and seat addition
- [x] Loading/empty/error states, accessible labels and responsive desktop/mobile layouts
- [x] Sold-out/started booking disabling, cancellation eligibility and expiry feedback
- [x] Correct precise timestamp handling in metadata edits and root dashboard navigation
- [x] Full frontend suite: 36 passed; TypeScript, ESLint and production build passed
- [x] Real Edge/FastAPI/PostgreSQL verification of all required API journeys and mobile overflow
- [x] Capture actual frontend screenshots using disposable isolated data; restore database state
- [x] Complete backend regression: 353 passed, one known warning in 1156.20s; all 350 prior tests unchanged; migration round-trips/metadata checks pass and cleanup restores base
- [ ] Before submission, preserve this session's latest complete native export/share and verify cross-session coverage

| Checkpoint | RED | GREEN |
|---|---|---|
| Approved current-user endpoint | 6093094 | dbcbfd0 |
| 7.1 Authentication/client | 0c15eb3 | bd32321 |
| 7.2 Discovery | 0132fe9 | f285443 |
| 7.3 Booking | e4cbfd7 | 1f87995 |
| 7.4 My Bookings | fb554c6 | b1cf504 |
| 7.5 Administrator | 6683e60 | a754b7e |
| 7.6 Precise timestamps | a126f88 | 05defa9 |
| 7.6 Actual homepage | 23fb49e | 90df7ae |
| 7.6 Real-browser mobile regression | 668c05e | 239d07a |

Readability/toolchain cleanup is f0cf4fc; engine-range alignment is 428d866.
Neither changes application behavior. Frontend final verification is 36 passed in
9.41s, with successful TypeScript, lint and build. Final backend verification is
353 passed in 1156.20s with the existing warning and verified database cleanup.
Every new Stage 7 raw commit trailer was verified with two preceding empty lines.
At Stage 7 completion no historical attribution repair, push, merge or Stage 8
work was performed; the subsequent Stage 8 authorization is tracked below.
The existing 1adad9b formatting discrepancy remains unchanged. Backend database
connection/lock/statement timeouts remain open. Hosted CI was unverified at that
checkpoint; the merged implementation's backend CI is now verified in Stage 8.

Limitations: memory sessions sign out on reload; backend authorization remains
current even if role navigation is stale. Admin reload inherits upcoming-only
listing, while past events just created/edited remain manageable in the current
session. No new past-event browsing API, refresh tokens, payment or deployment
infrastructure was introduced.

Exit criteria: all required customer and administrator frontend journeys work
against the real backend, with verified production build and responsive layout.

## Stage 8 — Final Verification

Dependencies: Completed backend and frontend.

- [x] Run full regression suite
- [x] Run concurrency tests
- [x] Review security and authorization
- [x] Verify clean installation
- [x] Verify database migrations
- [x] Verify existing backend CI (exact main SHA; frontend checks local only)
- [x] Complete README
- [x] Review and refresh Stage 7 screenshots from the actual browser
- [x] Record actual test results
- [x] Verify all known AI-assisted declarations on the rewritten branch
- [ ] Confirm AI provenance of the two uncertain commits
- [ ] Verify complete prompt histories
- [x] Reconcile README claims with actual implementation, test and AI-history evidence
- [x] Verify submission route: public repository anonymously cloneable
- [ ] Optional deployment
- [ ] Prepare submission

Exit criteria:
The project is reproducible, tested and ready for assessment.

Functional verification and compliance evidence: docs/SUBMISSION_READINESS.md.
The historical 78-commit attribution audit is retained. The approved 15-message
repair is verified across all 83 pre-rewrite commits; 32 RED/GREEN pairs and every
tree/identity/date/description are preserved. The two uncertain messages remain
unattributed. Only publication requires separate approval.
Recovered ChatGPT records and exact remaining history gaps: prompts/README.md.
Complete history review and uncertain-commit provenance remain open above; known
AI-assisted attribution formatting is verified. The
database-timeout follow-up remains open. Final-verification changes are not pushed;
the stage exit criterion is not met until submission compliance is resolved.

Final remediation: both capped Research responses are recovered from the owner's
original files; five newer native Research turns and 1,871 user-visible Codex
records are preserved with explicit provenance, cutoffs and omissions. Controlled
attribution repair is prepared in docs/FINAL_GIT_OPERATIONS.md, with a verified
recovery bundle, 11 backup refs and a proposed 81-commit mapping preserving all
32 RED/GREEN pairs. The owner subsequently approved all 15 corrections, including `1adad9b`, and
the local rewrite is verified in docs/ATTRIBUTION_REPAIR_VERIFICATION.json. The
prepared evidence and a native continuation were committed before refreshed
backups and repair. Owner history/provenance confirmation and final-tail capture
remain pending; publication is not authorized. The database-timeout follow-up stays open.

## Implementation Rules

Every business feature follows:

Approved behavior → focused RED and verified failing commit → minimum GREEN and
verified passing commit → next approved checkpoint; refactor only where necessary.

Finalize feature-specific contracts and acceptance criteria before RED.
The user authorized autonomous checkpoint/completion-documentation commits within
an approved stage. Run the full suite and update documentation once at completion.
New stages, pushes, merges and history rewrites need separate authorization.
Report significant ambiguity, unexpected failures or destructive operations.

Do not mark tasks complete without verification.

Update dependencies and tasks when approved architectural decisions change.
