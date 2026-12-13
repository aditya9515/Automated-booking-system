# Final Git operations — prepared, not executed

Baseline: `chore/final-verification` at `2c1da0cf869370730b45bfdf8e7699f736cb0fe4`.
The application remains unchanged. Recovery and preparation files are deliberately
left for review before the final evidence commit and authorized history repair.

## Recovery protection already verified

- All 11 local branch heads were copied to
  `refs/backups/attribution-20261213T071950Z/<original-branch>` atomically.
  Original branch heads were compared before/after and are unchanged.
- A complete `pre-attribution.bundle` was created under the owner's private
  `.codex/backups/incubyte-attribution/20261213T071950Z/` directory, outside the
  repository. SHA-256:
  `a1223362885be95154004598ffafdde76d7e4c1c8602109849c95ec0be25aebc`.
- `git bundle verify` passed. A separate mirror clone restored the current HEAD
  and all 11 branch heads exactly. The bundle and restore-check mirror are retained.
  This is a pre-repair recovery bundle, not the final submission bundle: it does
  not contain currently uncommitted recovery/evidence files.

## One controlled message-only repair

[JSON mapping](ATTRIBUTION_REPAIR_MAP.json) and [CSV mapping](ATTRIBUTION_REPAIR_MAP.csv)
cover all 81 baseline commits. Candidate IDs were computed in memory from exact
Git commit bytes; candidate payloads remain in private files. No rewritten commit
objects were inserted into the project object database and no project branch ref
was moved. Proposed baseline HEAD: `5d8e80286e21dd2c997f333e13dbb07064f855bb`.

Only these 15 messages change: `1df4e15`, `0032c20`, `d4a116f`, `6cdd56c`,
`cf7beca`, `0505381`, `7284bb6`, `9e8bfe0`, `8a608f5`, `6cecf23`, `91c64aa`,
`c0d861b`, `fed8b78`, `6205243`, `1adad9b`.

The repair closes the malformed email bracket in `6cdd56c` and inserts exactly
two empty lines before each existing co-author declaration in the selected
messages. Both actual tool declarations in `1df4e15` are retained. No subject or
description text is changed. The two uncertain messages, `1d3acd2` and `806d767`,
receive no attribution; a descendant ID may still change with its parent ID.

For every mapped candidate, the tree ID, author/committer headers, dates and other
non-parent headers are byte-identical. Parent ordering and topological ordering
are preserved. All 32 original RED/GREEN pairs map in the same order. No affected
signed commit was encountered. Raw-message spacing was verified programmatically
on the proposed payloads, without Git's default message cleanup.

## Proposed final operations

1. Finish the active conversation's final history snapshot and review the privacy
   disclosures. Commit only the prepared histories/documentation with the canonical
   Codex declaration and exactly two preceding empty lines, using
   `git commit --cleanup=verbatim -F <message-file>`. Verify its raw stored message.
2. Refresh the backup refs and verified bundle at the resulting HEAD. Extend the
   mapping for new evidence commits; do not apply a stale-baseline plan. Keep the
   final mapping outside the commits it maps to avoid a self-referential artifact.
3. **Only after explicit authorization:** verify the expected HEAD, branch, clean
   index/worktree and absence of active Git writers/locks; write the verified
   candidate commit payloads as commit objects; atomically compare-and-swap only
   the approved branch ref from its expected old HEAD to the mapped new HEAD.
   Do not run interactive rebase, squash, recreate trees or change identity/date
   environment variables. Abort on any mismatch.
4. Verify every old/new tree, unchanged headers/descriptions, complete parent
   order, all 32 RED/GREEN pairs and every raw attribution declaration. Confirm
   the two uncertain messages are untouched and the working tree is unchanged.
   Retain old-to-new mapping and backups. Historical CI SHA references and native
   conversation contents remain historical evidence; do not rewrite those records.
5. Publishing is a separate approval. Only if explicitly authorized, publish the
   approved corrected branch with an exact expected-remote-SHA lease, verify hosted
   CI at the final submitted SHA, and obtain any required merge/submission approval.
   Do not force-push main or another branch as an incidental part of repair.

The requested repair includes `1adad9b`; execution approval must explicitly
supersede the earlier instruction to leave it unchanged. No rewrite, force-push,
merge or submission has been performed.
