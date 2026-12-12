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

Setup instructions will be added and verified after infrastructure implementation.

`.env.example` documents the expected `DATABASE_URL` format using placeholder
values. The configuration loader reads the process environment; it does not
automatically load `.env` files.

Planned prerequisites:

- Python
- uv
- Node.js
- Docker
- Git

## Running Tests

From `backend/`, run `uv run --locked pytest -v`.

Checkpoint 3 GREEN result: the complete backend suite passed, with 13 tests
and 1 dependency deprecation warning from Starlette's HTTPX test-client integration.

## Screenshots

Application screenshots will be added after frontend implementation.

## My AI Usage

### Tools Used

- ChatGPT — Requirements analysis, architectural planning and technical explanations.
- Codex — Architecture review, documentation revisions, backend environment setup, and application bootstrap and configuration tests and implementation.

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
