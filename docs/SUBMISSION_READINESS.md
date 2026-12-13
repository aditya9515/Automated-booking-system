# Submission readiness — December 13, 2026

**Application verified; all 15 known attribution-formatting defects are repaired
locally. Publication remains withheld pending separate approval and final history
review.** Deadline: 22:00 IST.

The implementation audit used committed main at
`4cfbd6c79ccb7413bba2b42f3409b75efe2a39ec`. Final-verification changes are limited
to evidence/documentation, recovered conversations, four text colors and refreshed
real-browser screenshots. No backend code, tests, dependencies or migrations were
changed. The approved message-only history rewrite is now verified locally; no
push, merge, deployment or submission was performed.

## Verified evidence

| Check | Actual result |
|---|---|
| Fresh isolated backend regression | 353 passed, one known Starlette/HTTPX warning, 87.17s |
| Latest frontend regression after contrast changes | 36 passed in eight files, 26.72s |
| TypeScript / ESLint | Both pass after contrast changes |
| Production build | Pass; JS 286.07 kB, CSS 21.48 kB; latest source build Vite phase 838ms |
| Migrations | Three revisions, head `93c03a9f2841`; upgrade/check/current/downgrade and metadata consistency pass in isolated PostgreSQL |
| Backend contention | Seven independent workers: bookings, duplicate cancellation and seat addition; exactly one seat restoration; persisted capacity invariant holds |
| Real browser after contrast change | Required customer/admin journeys pass with real FastAPI/PostgreSQL; mobile overflow check passes; disposable database returned to original base/empty bookkeeping state |
| Contrast | Filter note, event venue/date, per-ticket label and event code computed at 6.10:1 against white, previously 2.88–3.89:1; four CSS color declarations only |
| Browser verification setup/build/journeys/cleanup | 21.72s on the successful rerun; separate disposable Docker project/volume, no development-data changes |
| Screenshots | All four refreshed from the actual browser using synthetic disposable data; desktop/mobile/admin/bookings images visually inspected |
| Reproducibility | Fresh locked dependency installs, migrations, secure admin CLI, servers, tests and build verified in a committed-source temporary copy; anonymous public clone matched audited main |
| Hosted backend CI | Exact audited main SHA passed [run 49059823334](https://github.com/aditya9515/Automated-booking-system/actions/runs/49059823334), 353 tests/one warning in 22.59s, metadata check clean |
| Hosted frontend CI | Not configured; local frontend verification is not represented as hosted evidence |
| TDD | 32 ordered RED/GREEN pairs; historical spot-check reproduced four intended RED failures followed by the same four passing GREEN tests |

The first contrast/browser run completed all journeys and contrast checks but its
cleanup assertion failed because a brand-new database initially lacked the Alembic
bookkeeping table. The disposable rerun initialized that empty bookkeeping first
and passed cleanup. Existing application code and verification script were not
altered to obtain passing results. All temporary containers, volumes and generated
environment files from both runs were removed.

The earlier 19-minute regression result remains historical evidence. A read-only
probe measured the same PostgreSQL target at 2.071s via localhost versus 0.020s via
127.0.0.1. Database connection/statement/lock timeout configuration is still an
open follow-up; no optimization or timeout changes were introduced.

## Remaining submission actions and resolved attribution findings

- [AI-history inventory](../prompts/README.md): both previously capped Research
  responses are now recovered from the owner's original supplied files, preserved
  byte-for-byte at 41,585 and 45,044 characters. No known text tail of those two
  messages remains missing. One additional original API page preserves five newer
  Research turns, bringing known coverage to 171 distinct turns, with no new caps.
  Prior native exports and share records remain unchanged.
  The alternative `cx_6b1e43cca200819185aa358fc44351d2` share is accessible but is
  the Codex conversation, not Research; it ends after the `2c1da0c` completion.
  Two source runtime files for the same logical Codex session were found. Their
  full raw snapshots remain private; 1,871 native user-visible message/tool records
  are preserved under prompts/codex, including append-only continuations through
  07:42:48.243 UTC (13:12:48.243 IST), including the approved repair and verification
  and extending beyond that share. Internal
  instructions/reasoning/runtime bookkeeping and one tool result
  embedding internal material are excluded; privacy redactions are disclosed.
  These are not falsely described as complete unmodified internal runtime files.
  Remaining history actions: capture the ongoing conversation's final tail before
  submission, confirm no other assessment sessions exist, and review the disclosed
  withholding of the original private Research screenshot `image(10).webp`.
- [Historical 78-commit audit](COMMIT_ATTRIBUTION_AUDIT.md) remains original
  evidence. All 15 formatting departures, including `6cdd56c` and `1adad9b`, are
  now resolved on the rewritten branch. The [executed mapping](ATTRIBUTION_REPAIR_EXECUTED_MAP.json)
  covers all 83 pre-rewrite commits. Every tree, identity, date, non-attribution
  message and commit/parent order matches; all 32 RED/GREEN pairs are preserved.
  All 81 known AI-assisted commits pass exact raw-declaration verification.
  Original `1d3acd2` and `806d767` remain unattributed because AI involvement is
  unconfirmed; no unsupported attribution was added.
- [Recovery and publication operations](FINAL_GIT_OPERATIONS.md): refreshed
  11-head backup refs and bundle were verified and mirror-restored before repair.
  Only the approved local branch moved from `dda859f455f9c39e36b6f7eab237487f03d1d7ba` to
  `b4f8e4206ba656f9d5c3f00d7f8a5722e91fcac7`. Ten other local branch heads and all backup refs
  remain intact. A new documentation receipt follows the verified rewrite;
  application and test content remain unchanged. Publication requires approval.
- Final-verification evidence changes have not been pushed. Hosted verification
  covers the audited main implementation, not an unpublished compliance commit.

## Important follow-ups; no added features

- Administrator listing uses the upcoming-only backend contract. A past event
  remains manageable in its creation/edit session but is absent after reload.
  This limits administrator usability; the required upcoming-events REST contract
  is implemented. No new past-events API was introduced.
- Memory-only authentication requires login after reload; this is the approved
  storage trade-off, not a missing assessment session-persistence requirement.
- Database timeouts remain tracked in TASKS.md. No formal full WCAG audit or
  cross-browser certification is claimed by the focused contrast check.

README now lists all three migrations and all three registered models, links
verified backend CI, preserves historical results, contains the exact
`## My AI Usage` heading, and documents setup/screenshots/submission instructions.
The public repository can be cloned; submit only after the owner resolves the
remaining evidence/attribution decisions and authorizes publishing.

## Submission-material presence check

This checks the existing package, without rerunning functional audits or tests.

| Mandatory material | Present evidence | Remaining action |
|---|---|---|
| Complete application source | Tracked backend and frontend source, three migrations, both dependency lockfiles | Include the final evidence commit when publishing |
| Reproducible setup | README, compose.yaml, initialization script, backend/frontend environment examples and setup commands | None identified beyond disclosed limitations |
| My AI Usage | Exact `## My AI Usage` heading with tools, approach, contributions and reflection | Retain current recovery disclosure |
| Actual test results | Existing 353-backend/36-frontend results and real migration/browser evidence above; no new functional test run claimed | Hosted CI must correspond to the final published SHA |
| Screenshots | Four tracked, previously verified real-browser PNGs under docs/images, linked by README | None identified |
| AI histories and share links | Existing records untouched; both full Research response files; five newer Research turns; native user-visible Codex recovery and manifests | Final active-tail snapshot, owner confirmation of other sessions and review of privacy omissions |
| Limitations | History provenance/cutoffs, private-image withholding, database timeout and administrator/session behavior disclosed | No additional feature work proposed |

The two missing Research text tails are resolved. The remaining actions are
final history/privacy review, provenance confirmation for the two uncertain commits,
and separately approved publication/CI verification in FINAL_GIT_OPERATIONS.md. Do not publish the private raw runtime
backups or mistake the pre-repair recovery bundle for the final submission bundle.
