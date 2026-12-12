# AI Development Instructions

## 1. Sources of Truth

Before implementation, consult:

- Original assessment specification
- SPEC.md — Requirements
- ARCHITECTURE.md — Technical design
- DECISIONS.md — Architectural decisions
- TEST_PLAN.md — Verification
- TASKS.md — Implementation sequence

If documents conflict, report the conflict before proceeding.

## 2. Development Principles

- Follow SOLID pragmatically.
- Maintain separation of concerns.
- Prefer simple, readable implementations.
- Avoid speculative abstractions.
- Do not introduce unnecessary dependencies.
- Do not modify unrelated components.
- Follow existing architectural conventions.

Initially prioritize transactions, atomic seat mutations, Argon2 hashing,
JWT validation, role/ownership checks, database constraints, meaningful
concurrency tests and genuine TDD.

Preserve all assessment requirements. Refine other valid concerns during the
owning feature's TDD and track them in TASKS.md before dependent implementation.

## 3. Before Implementation

For the current task, explain:

- Requirement being implemented.
- Relevant requirement identifiers.
- Component dependencies.
- Proposed implementation.
- Files affected.
- Security and data-integrity concerns.
- Relevant failure scenarios.
- Technical assumptions.

Wait for approval before implementing a new stage or changing architecture.

## 4. TDD Protocol

RED:
Write meaningful tests first, run focused tests and verify intended failures.
Under the user's deadline-mode authorization, commit RED without pausing.

GREEN:
Implement the minimum functionality, run focused tests and commit GREEN after they pass.

REFACTOR:
Refactor only where necessary and verify affected behavior. Avoid nonessential changes.

Within an approved stage, continue through its dependency-ordered checkpoints
without individual approval pauses. Run the complete regression suite once and
update documentation at stage completion. Stop for significant architectural
ambiguity, unexpected failures, destructive operations or stage completion.
Do not begin a new stage, push or merge without explicit authorization.

Do not fabricate failing tests or reconstruct TDD history.

## 5. Architectural Restrictions

- API routes handle HTTP concerns.
- Services implement business rules.
- Repositories handle database access.
- Services coordinate transaction boundaries.
- Repositories must not independently commit shared transactions.
- Authentication identity must originate from verified credentials.
- PostgreSQL remains the source of truth for seat availability.
- Follow the transaction and lock-order conventions in ARCHITECTURE.md.
- Authentication reads must not implicitly begin service-owned write transactions.
- Use atomic database arithmetic for seat mutations.
- Verify concurrency using independent PostgreSQL connections and persisted outcomes.

## 6. Security Requirements

- Never store plaintext passwords.
- Never trust client-provided identity or roles.
- Never commit secrets.
- Use parameterized queries.
- Validate request data.
- Enforce resource ownership.
- Avoid exposing sensitive information in logs.

## 7. Code Review Protocol

After implementation, report:

- Files changed.
- Purpose of each significant change.
- How the components interact.
- Tests executed and actual results.
- Assumptions and unresolved problems.
- Recommended next task.

Do not claim completion without evidence.

## 8. Git Workflow

- Use small, descriptive commits.
- Preserve genuine TDD history.
- The user's standing deadline-mode approval authorizes RED/GREEN and completion-documentation commits within the approved stage.
- Do not push, merge or begin another stage without approval; do not rewrite history without separate authorization.
- Include required AI attribution on every AI-assisted commit.

For Codex-assisted commits, use exactly:

Co-authored-by: Codex <AI@users.noreply.github.com>

Place exactly two empty lines before the declaration in the raw commit message.
Use git commit --cleanup=verbatim to preserve those lines; verify the stored raw
message after each approved commit. Do not rely on rendered Git log spacing.

Follow the exact formatting specified in the assessment.

## 9. AI Conversation Records

Preserve complete AI conversation histories under prompts/ or use assessment-approved share links.

Do not summarize, fabricate or rewrite conversation histories.

Only redact information where permitted.

## 10. Scope Restrictions

Do not introduce:

- Microservices
- Redis
- Kafka
- Kubernetes
- Payment processing
- Unrequested product features
- Unnecessary design patterns

## 11. Documentation Maintenance

Update affected documentation when an approved decision changes.

Mark tasks complete only after verification.

Record new architectural decisions in DECISIONS.md.

## 12. Current Development Stage

Consult TASKS.md for the current stage.

Implement only the approved task.

Stop at stage completion or another user-required review boundary.
