# Final Git operations — local repair verified, publication withheld

The owner explicitly authorized all 15 historical message corrections, including
`1adad9b`, superseding the earlier instruction to leave it unchanged. Only
`chore/final-verification` was rewritten locally. No push, merge or submission occurred.

## Completed local operations

1. Prepared evidence and recovered histories were committed at original
   `0beb84d96fd78e868b20055c75df5e36fa14b8b4`; an authorized conversation continuation
   was committed at original `dda859f455f9c39e36b6f7eab237487f03d1d7ba`.
   Both raw messages were verified with the canonical Codex declaration and exactly
   two preceding empty lines. Their rewritten IDs are in the executed mapping.
2. All 11 branch heads were backed up under `refs/backups/attribution-20261213T073749Z/`.
   The refreshed private bundle and a mirror restore verified HEAD and all 11 heads.
   Bundle: `%USERPROFILE%\.codex\backups\incubyte-attribution\20261213T073749Z\pre-attribution.bundle`.
   SHA-256: `b5d191711c6594616b51f920674320410b88978a1540a768c309f2e79b6f97ad`. Earlier backup refs/bundles remain intact.
3. Git commit objects were written from exact verified payload bytes. An atomic
   expected-old-value ref update moved only the approved branch from
   `dda859f455f9c39e36b6f7eab237487f03d1d7ba` to `b4f8e4206ba656f9d5c3f00d7f8a5722e91fcac7`.
   The full HEAD tree was identical immediately before and after the ref update.
4. All 83 old/new commits were read back and verified.
   Every tree, author/committer identity and date, other non-parent header, subject
   and non-attribution message byte is unchanged. Parent order and all 32 RED/GREEN
   pairs are intact. Exactly 15 messages changed. All 81 known AI-assisted commits
   have canonical declarations with exactly two preceding empty lines (82 declarations
   because one commit retains both actual AI tools). The two uncertain messages
   received no attribution. Ten other project branch heads stayed unchanged.
5. The executed mappings and this receipt are recorded in a subsequent documentation
   commit; that adds evidence after the verified 83-commit rewrite and is not a
   modification of any mapped commit tree. Application source/tests are unchanged.

[Executed JSON mapping](ATTRIBUTION_REPAIR_EXECUTED_MAP.json),
[executed CSV mapping](ATTRIBUTION_REPAIR_EXECUTED_MAP.csv), and
[verification results](ATTRIBUTION_REPAIR_VERIFICATION.json) contain actual IDs.
The earlier 81-commit proposal is retained as preparation evidence; it is not the
executed mapping. Historical CI SHAs and native conversation text are not rewritten.

## Publication commands — do not run without separate approval

Read-only remote inspection found no `refs/heads/chore/final-verification` and
found `main` at `4cfbd6c79ccb7413bba2b42f3409b75efe2a39ec`. Recheck immediately
before publication. Run from the repository root in PowerShell.

First publish the new verification branch only, after approval:

```powershell
git switch chore/final-verification
git status --short
$finalSubmissionHead = git rev-parse HEAD
git ls-remote --heads origin refs/heads/chore/final-verification refs/heads/main
git push --set-upstream origin chore/final-verification
git ls-remote --heads origin refs/heads/chore/final-verification
```

The remote branch SHA must equal `$finalSubmissionHead`. If the verification
branch has appeared or remote main changed, stop and review the new remote state;
do not substitute an unguarded force push. Check the
[Backend tests workflow](https://github.com/aditya9515/Automated-booking-system/actions/workflows/backend.yml)
for that exact final SHA and wait for success. No hosted result is claimed before
the approved push. GitHub CLI is not installed locally; no new tool is required.

Only after a separate explicit approval to replace default-branch history and
successful final-SHA CI, the exact currently expected-main lease command is:

```powershell
git push --force-with-lease=refs/heads/main:4cfbd6c79ccb7413bba2b42f3409b75efe2a39ec origin chore/final-verification:refs/heads/main
git ls-remote --heads origin refs/heads/main
```

This main update has not been authorized or executed. A normal merge with old
main would retain the old defective ancestry; it does not publish a solely
corrected history. Keep all recovery refs and bundles, and never use `--force`,
`--mirror` or deletion commands as substitutes. Submit only after the owner has
reviewed the final history/privacy disclosures and the final public SHA/CI result.
