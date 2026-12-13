# Event Ticket Booking System — Specification

## 1. Objective

Develop a full-stack event ticket booking system that enables customers to discover events, book tickets and manage their bookings, while allowing administrators to manage events and seat availability.

The system prioritizes correctness, security, data consistency, maintainability and test-driven development.

## 2. Actors

| Actor | Responsibilities |
|---|---|
| Customer | Register, authenticate, discover events, book and cancel tickets |
| Administrator | Create, modify and delete events; manage available seats |

## 3. Functional Requirements

| ID | Feature | Expected behavior |
|---|---|---|
| FR-01 | Registration | Create a customer account |
| FR-02 | Login | Authenticate and issue an access token |
| FR-03 | Create event | Administrator creates an event |
| FR-04 | List events | Retrieve upcoming events |
| FR-05 | Search events | Filter by name, venue, category, date range and price range |
| FR-06 | Update event | Administrator modifies event details |
| FR-07 | Delete event | Administrator removes an eligible event |
| FR-08 | Add seats | Administrator increases seat availability |
| FR-09 | Book tickets | Customer reserves available tickets |
| FR-10 | My bookings | Customer retrieves their own bookings |
| FR-11 | Cancel booking | Customer cancels an eligible booking |

## 4. Business Rules

### Authentication

- Email addresses must be unique.
- Normalize email by trimming surrounding whitespace and converting it to lowercase.
- Validate email using Pydantic EmailStr with email-validator.
- Public registration creates customer accounts only.
- Passwords must never be stored in plaintext.
- New-password inputs contain 15–128 Unicode characters and are never trimmed, normalized or truncated.
- Apply this creation policy at registration and administrator-provisioning boundaries; hashing and verification remain separate and can verify existing valid stored credentials outside those length limits.
- Protected operations require valid authentication.
- Passwords are hashed using Argon2id through argon2-cffi.
- JWTs use PyJWT and HS256, expire after 30 minutes, and use an environment-supplied signing secret generated with at least 256 bits of randomness.
- JWT validation verifies the signature using the configured allowed algorithm, requires a valid subject and expiration, and resolves the current user.
- Authorization uses the authenticated user's current database role. GET /api/auth/me returns only the verified ID and current database role for frontend navigation; it reuses the existing authentication query.
- Event listing and search require authentication; event mutations require administrator privileges.

### Events

- Event codes must be unique.
- Ticket prices must be non-negative.
- Available seats must never be negative.
- Past events cannot be booked.
- Seat additions use atomic database increments.
- Ordinary event updates must not replace available-seat counts.
- Unique event codes are enforced by the database on creation and update.

Approved Stage 4 contracts:

- Trim event-code input, preserve its case, and reject blank codes. Uniqueness is case-sensitive.
- Name, venue and category are required nonblank text; category is not a closed enumeration.
- INR is the single currency. Use Decimal and NUMERIC(12,2), with prices from 0.00 to 9999999999.99. Serialize prices as decimal strings; reject nonfinite, negative, excessive-precision and out-of-range inputs rather than silently rounding.
- Initial availability is a non-negative INTEGER. Seat additions require positive integers, reject booleans/fractions, and must not overflow the stored integer.
- Timestamp inputs require an explicit timezone offset and are stored as TIMESTAMPTZ. Administrator operations have no additional future-only restriction; booking a started event remains prohibited.
- Listing and search return only upcoming events (starts_at strictly after database time), including sold-out events, ordered by starts_at then id. No pagination initially.
- Search name/venue as case-insensitive literal substrings and category as a case-insensitive exact match. Combine supplied filters with AND; escape literal SQL wildcard characters. Price bounds are inclusive; date_from <= starts_at < date_to. Reject reversed ranges.
- PUT replaces editable metadata: event_code, name, venue, category, starts_at and ticket_price. Reject seats_available and client-supplied identity fields.
- Reject physical deletion or a changed start time with 409 once any booking record exists, including cancelled bookings. These restrictions are now enforced with restrictive foreign keys and event-row coordination in Stages 5–6.
- Event mutations reuse require_admin; discovery reuses get_current_user. Preserve independent authentication reads and service-owned write transactions.

### Event Persistence — Checkpoint 4.1

- PostgreSQL generates BIGINT identity primary keys; every event field is non-null.
- The database enforces event-code uniqueness, finite non-negative prices and non-negative availability. Zero price and zero seats are valid.
- A reversible events-only migration follows the users revision and preserves existing user records on upgrade, downgrade and re-upgrade.
- Registered Event metadata must match the migrated schema. Input trimming, nonblank checks and excessive-precision rejection are boundary validation in later endpoint checkpoints, rather than silent database coercion.

### Booking

- Ticket quantity must be a positive integer.
- Requested quantity cannot exceed available seats.
- Total price is calculated by the backend.
- Booking records preserve the price at the time of purchase.
- Booking creation and seat deduction must succeed or fail together.

### Cancellation

- Only the booking owner may cancel.
- Cancellation must occur before the event starts.
- A booking cannot be cancelled twice.
- Successful cancellation restores the booked quantity.
- Status changes and seat restoration must succeed or fail together.
- Concurrent requests must not restore the same booking's seats more than once.

## 5. Non-Functional Requirements

| ID | Functional dependency | Concern | Expected guarantee |
|---|---|---|---|
| NFR-01 | FR-01, FR-02 | Security | Credentials are protected |
| NFR-02 | FR-03, FR-06–08 | Authorization | Only administrators can modify events |
| NFR-03 | FR-08, FR-09, FR-11 | Concurrency | Seat mutations cannot oversell or lose concurrent changes |
| NFR-04 | FR-09, FR-11 | Atomicity | Booking and cancellation mutations succeed or roll back together |
| NFR-05 | FR-10, FR-11 | Privacy | Customers access only their own bookings |
| NFR-06 | FR-11 | Concurrency | Concurrent cancellations restore seats only once |
| NFR-07 | FR-01, FR-03, FR-06 | Data integrity | Duplicate identifiers are rejected |
| NFR-08 | FR-04, FR-05 | Performance | Filtering occurs efficiently at the database level |
| NFR-09 | All | Reliability | Failures produce controlled responses |
| NFR-10 | All | Maintainability | Components have clear responsibilities |
| NFR-11 | All | Testability | Business rules are independently verifiable |
| NFR-12 | All | Usability | Responsive interface with meaningful feedback |

## 6. Acceptance Criteria

### FR-01 — Register a Customer

- Public POST /api/auth/register accepts only JSON email and password fields.
- Valid inputs create one persisted customer and return 201 with id, canonical email and role only.
- Reuse email validation/normalization and the unchanged-password creation policy; store an Argon2id hash rather than plaintext.
- Invalid, missing, wrongly typed or extra fields return 422 with meaningful field errors and no echoed input or exception context.
- Client-provided identity, role and password_hash fields are rejected, including a supplied customer role.
- Duplicate canonical emails return 409 without changing the existing account; concurrent attempts commit exactly one account.
- Registration owns its write transaction. Persistence failures roll back and return a generic 500; unrelated database errors must not become duplicate-email conflicts.
- Responses and application logs contain no passwords or password hashes.

### FR-02 — Login and JWT Issuance

- Public POST /api/auth/login accepts only JSON email and password fields, using the same email validation and trim/lowercase normalization as registration.
- Passwords remain unchanged. Login verifies stored credentials without applying the new-password creation-length policy, including existing shorter/longer credentials.
- Valid credentials return 200 with access_token and token_type (bearer) only. HS256 is fixed server-side; JWT claims are only sub (persistent user ID as a string) and exp (UTC expiration 30 minutes after issuance).
- Incorrect passwords, nonexistent accounts and malformed stored hashes return the same 401 detail: Invalid email or password. Include WWW-Authenticate: Bearer.
- Missing-account attempts verify against a process-local dummy Argon2id hash, avoiding an unnecessary fast path compared with incorrect passwords. This is not a constant-time guarantee.
- Invalid input and client-supplied identity/role/expiration fields return redacted field-level 422 errors.
- JWT_SIGNING_SECRET is required for issuance, held as a masked secret and never defaulted or exposed. Reject missing, blank or fewer than 32 UTF-8 bytes; operators must generate it from at least 32 cryptographically random bytes (256 bits). Length validation cannot prove randomness.
- Invalid signing configuration fails closed with a generic 500 detail: Unable to log in. Registration, migrations, app import, health and OpenAPI do not require JWT configuration.
- Login reads use a short independent session, do not commit writes and release resources before returning verified identity. No password, stored hash, signing secret or issued token is written to application logs.
- Token validation and administrator authorization are separate checkpoints (3.6 and 3.7 respectively).

### Protected-Request Identity — Checkpoint 3.6

- Extract access tokens from the Authorization bearer header; accept the scheme case-insensitively.
- Verify signatures with the configured secret and the explicitly allowed HS256 algorithm. Require subject and expiration claims; reject expired, malformed, tampered, unsigned or incorrectly signed tokens.
- The subject must be a string identifying a positive PostgreSQL BIGINT user ID. Reject missing, invalid or out-of-range values before querying PostgreSQL. Expiration must be a valid future JWT NumericDate.
- Resolve the existing user by primary key on each request. A deleted/nonexistent user is unauthenticated. Return only the verified ID and current database role, ignoring identity/role claims other than the verified subject.
- Missing/invalid authentication returns 401 with {"detail": "Invalid authentication credentials."} and WWW-Authenticate: Bearer. Tokens, signing secrets and password hashes are not exposed in responses or logs.
- Authentication uses an independent, short-lived read session, closes it before dependent business work and never commits. It must not observe or commit another transaction's uncommitted changes. Cleanup also occurs on lookup errors; database failures remain server errors rather than invalid-credential responses.
- This checkpoint tests dependency wiring with a test-only protected route. Administrator permission enforcement and production event/booking routes remain later checkpoints; public health/OpenAPI behavior is unchanged.

### Administrator Authorization — Checkpoint 3.7

Related requirements: FR-03, FR-06–08, NFR-02.

- A reusable require_admin dependency consumes the identity returned by get_current_user; authentication and authorization remain separate.
- Permit the authenticated user only when the current database role is admin, returning the verified ID/role unchanged. Reject authenticated customers with 403 and {"detail": "Administrator access required."}, without a Bearer challenge or execution of the protected handler.
- Preserve generic 401/Bearer responses from authentication, including missing/invalid tokens and deleted users. Client role/identity fields in JWT claims, query parameters or headers cannot grant administrator access.
- Committed role changes affect the next request using the same token. Authorization performs no additional authentication, database reads or commits; existing authentication-session cleanup and service-owned transactions remain intact.
- Use test-only protected endpoints here. Apply the dependency to real administrator operations and verify each endpoint during event management. Administrator provisioning remains Checkpoint 3.8.

### Local Administrator Provisioning — Checkpoint 3.8

- Provide a trusted-operator CLI as python -m app.create_admin --email EMAIL. No provisioning HTTP endpoint, public role assignment, default administrator or hardcoded credentials are introduced.
- Obtain the password with getpass, never from arguments. Stop if hidden input is unavailable or entry is interrupted; do not fall back to echoed input.
- Reuse registration's email normalization/EmailStr validation and unchanged 15–128-character password creation policy at the CLI boundary. Hash with existing Argon2id utilities.
- Create only a new admin in one service-owned transaction using the existing repository and database uniqueness constraint. Duplicate customer/admin accounts are rejected without promotion, password replacement or any other modification. Persistence errors roll back the entire insert.
- Use DATABASE_URL through existing configuration, engine and session builders; dispose the CLI-owned engine after the operation. Provisioning needs no JWT secret and does not apply migrations automatically.
- Print generic success/failure messages without passwords, hashes, connection credentials or validation input. Return 0 on creation, 2 for invalid arguments/input, and 1 for duplicate accounts, configuration/persistence errors, interrupted input or unavailable hidden input. Native --help exits successfully without database/JWT configuration.
- A provisioned administrator must authenticate through the existing login flow.

### FR-03–FR-08 — Event Management

- Administrator POST requires all seven event attributes and returns 201 with exactly id, event_code, name, venue, category, starts_at, ticket_price and seats_available.
- Price input accepts validated decimal strings or JSON numbers in INR; responses use two-decimal strings. Availability must be a JSON integer from 0 through 2147483647. Unknown/generated fields return 422.
- Timestamp inputs are ISO 8601 strings with an explicit offset. Past administrator-created events are valid but excluded from upcoming discovery.
- Authenticated listing/search returns arrays in the approved database-filtered order; an empty result is an empty array. Customers and administrators may discover events.
- PUT requires complete editable metadata, applies the same text/price/time validation and rejects identity/availability fields. DELETE returns 204 without a body.
- Add-seats accepts only a positive integer seats field; capacity overflow returns 409 without changing availability. Missing mutation targets return 404.
- Only the named event-code uniqueness violation maps to duplicate-code 409. Other persistence failures return safe JSON 500 after rollback and cleanup. Repositories never independently commit.
- Booking-history deletion/rescheduling restrictions are enforced, including cancelled records.

### FR-09 — Book Tickets

Given an upcoming event with five available seats:

- Booking two tickets succeeds.
- Remaining availability becomes three.
- A confirmed booking is persisted.
- The booking belongs to the authenticated customer.
- Booking six tickets is rejected.
- Invalid requests leave availability unchanged.
- Concurrent requests cannot sell more than five tickets.

Define each feature's remaining acceptance criteria before its first RED test.
This includes mandatory assessment behavior; deferral changes the timing of
design work, not the required scope.

## 7. Assessment Constraints

- Persistent database required.
- React and Tailwind CSS frontend.
- Genuine Red-Green-Refactor development.
- Meaningful Git commit history.
- AI-assisted commits require attribution.
- Complete AI conversation histories must be preserved.
- README must contain the My AI Usage section.
- Screenshots and actual test results are required.

## 8. Proposed Assumptions

- Approved Stage 4 policy: events with any booking records cannot be physically deleted or rescheduled to a different start time.
- Dates and times are stored using timezone-aware timestamps.
- Payment processing is not part of booking.

The Stage 4 event contracts above are approved. Other new assumptions require approval and must be checked against the original assessment.

Approved authentication decision: administrators are provisioned through a
controlled local CLI command, never through public registration.

## 9. Out of Scope

- Payment gateways
- Email notifications
- Google OAuth
- Distributed infrastructure
- Ticket resale
- Recommendation systems

## Implemented Booking Contracts — Stages 5–6

- POST /api/events/{id}/book requires authentication and accepts only a strict integer `tickets` from 1 through 2147483647. Success returns 201 with id, event_id, ticket_count, total_price (two-decimal INR string), booked_at and status.
- Missing events return 404; insufficient seats or an event at/after its start returns 409. Seats and the backend-calculated purchase total persist together or roll back together.
- GET /api/bookings/me returns 200 with only the authenticated user's records, newest first, including confirmed/cancelled status and nested public event information. The stored purchase total remains unchanged when event prices change.
- POST /api/bookings/{id}/cancel returns 200 with the updated booking. Missing bookings return 404, another owner's booking returns 403, and repeated or late cancellation returns 409.
- Authentication failures retain 401/Bearer; invalid request input returns 422; persistence failures return safe JSON 500 responses without raw database errors.
- Available seats plus outstanding confirmed tickets must fit PostgreSQL INTEGER capacity. Seat additions reserve room for future cancellation restoration.
- Clients must not automatically retry booking or cancellation after an uncertain network response; first inspect booking history. No idempotency-key feature is introduced.

## Implemented Frontend — Stage 7

- React/TypeScript SPA routes: /login, /register, /events, /bookings and /admin. The homepage redirects to discovery; private routes require a session.
- Registration creates customers only. Passwords remain unchanged; the browser applies the creation-length policy only during registration, never login.
- Access tokens stay in React memory, expire with the backend JWT and are cleared on logout, reload or protected-request 401. No token is stored in localStorage/sessionStorage. Administrator navigation uses the verified /auth/me role; every backend operation still enforces authorization independently.
- Discovery displays the actual upcoming-event fields and supports all seven backend search parameters. Date/time inputs use the browser's timezone and are sent with an explicit UTC offset.
- Booking validates whole positive quantities against displayed availability and disables sold-out/started events. Purchase previews use integer paise arithmetic; successful totals come from the backend. No mutation is automatically retried after an uncertain response.
- My Bookings displays server-filtered history, stored purchase totals and both statuses; eligible cancellation refetches history and discovery refetches availability when revisited.
- Administrator forms create events, edit metadata, confirm deletion and add seats through the dedicated endpoint. Editing never submits availability and preserves the original precise timestamp when the displayed start field is unchanged.
- Forms have labels, keyboard focus states, loading/error/empty feedback and responsive layouts. Browser verification covers desktop and a 390px mobile viewport.
- Submission deadline confirmed by the user: December 13, 2026 at 22:00 IST. Stage 8, deployment, push and merge remain outside this stage's authorization.
