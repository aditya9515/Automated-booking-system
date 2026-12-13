# AI conversation records

These files preserve recovered native records; this inventory is not a substitute
for the conversations. **Complete assessment-wide coverage is not yet verified.**
Existing share-link files have not been overwritten.

## Recovered ChatGPT sessions

The user identified these private conversation URLs. They are provenance links,
not publicly accessible share links:

- [Research Take-Home Tests](https://chatgpt.com/c/6b1a9fe0-52b4-83ee-aac2-239286a47d11): 166 turns in 17 native response pages.
- [Format Commit Text](https://chatgpt.com/c/6b1d4646-1da0-83ee-8c96-4a9c75469582): 89 turns in nine pages.
- [Explain database tests](https://chatgpt.com/c/6b1d2718-8edc-83ee-9e22-9ed0e2ebe84d): ten turns in one page.

Two adjacent one-turn discussions, Define Specs First and Building From Customer
To Code, are also preserved. Their assessment involvement is unconfirmed. An
unrelated assignment conversation was inspected for relevance and excluded.

`chatgpt/native-2026-12-13/` contains the original native `read_thread` JSON response
text. Pages are in the provider's **newest-first** order; page 001 is newest.
Messages have not been summarized, rewritten or reordered. Only permitted privacy
redactions remove local user paths, personal names/emails and credentials where
present. Original native responses remain outside the repository. The
[machine-readable inventory](coverage-2026-12-13.json) records original/stored
SHA-256 hashes, redaction counts, pages, provider caps and attachment provenance.
This is a paginated provider record, not a claim that an official full ChatGPT
account export was obtained.
Native attachment line endings and original whitespace are preserved; `.gitattributes`
prevents Git newline conversion. Whitespace checks exclude this immutable archive
rather than editing original conversation attachments to satisfy a code formatter.

Original attachments are included after privacy review. `image(10).webp` from
Research Take-Home Tests is withheld because its original screenshot contains
personal account/host details; it has not been edited or replaced with a
fabrication. Its private original remains available to the owner.

## Recovery status

1. **Resolved:** Research Take-Home Tests has two assistant messages capped by the native tool
   at 20,000 characters: turn `2c0c4a66-d3da-426a-a86b-996aaa940aa2`
   (`turns-009.json`, item 1), and turn
   `5712215a-6384-42f2-85d4-bbed26802f5d` (`turns-017.json`, item 1).
   Both retain the provider's original `truncated: true` marker. The owner supplied
   the complete native Copy responses, now preserved byte-for-byte as
   [Research guide](chatgpt/recovered-2026-12-13/research-guide-full-response.txt)
   (41,585 characters) and
   [planning documents](chatgpt/recovered-2026-12-13/planning-documents-full-response.txt)
   (45,044 characters). Their openings and stable boundary anchors match the
   original turns and both continue to complete endings. The
   [recovery manifest](chatgpt/recovered-2026-12-13/manifest.json) records source hashes
   and representation differences: the guide's UI copy contains the rendered
   12-hour planner while the API prefix contains an unavailable-selection fallback.
   Neither version was edited to manufacture byte-identical formatting.
2. The original screenshot `image(10).webp` is not published for privacy reasons.
   Do not treat its attachment placeholder as complete original visual evidence.
3. The earlier Codex share resolves the Stage 4–8 snapshot gap:
   anonymous Edge returned HTTP 200 and displayed 242,020 characters, including
   booking completion, frontend completion and final-audit/compliance exchanges
   through the user's offer to help. The alternative share and native runtime
   recovery below extend that coverage through later remediation. Original local
   runtime records remain intact outside Git; the published records are explicitly
   user-visible extracts, not unmodified complete internal runtime files.
4. No claim is made that unlisted/deleted/unavailable sessions do not exist.
   Local/native history discovery identified the sessions above, but final
   completeness still requires the owner's confirmation and the missing exports.

## New public shares supplied by the owner

These records are appended in dated files, leaving both original link files intact:

| Session | Public share | Anonymous verification |
|---|---|---|
| Format Commit Text | [New share](https://chatgpt.com/share/6b1e3fa3-5fd4-83e8-be1c-1106b5fdb876) | HTTP 200; correct title; 32,001 visible characters. Accessible, but not used to claim every native branch is represented. |
| Explain database tests | [New share](https://chatgpt.com/share/6b1e3fb0-2700-83e8-981c-a65392c716f9) | HTTP 200; correct title; 40,687 visible characters. |
| Research Take-Home Tests | [New share](https://chatgpt.com/share/6b1e3fb9-905c-83ee-971a-aec37ea72a2f) | HTTP 503 on initial check and fresh-context retry; “Details could not be loaded.” Content and completeness remain unverified. |
| Codex development session | [New share](https://chatgpt.com/s/cx_6b1e3fcb982c8191940d04c7a5702936) | HTTP 200; “Build the ticket booking system incrementally”; Stage 5–8 completion and audit markers present, plus native tool cards. |

See `chatgpt/share-links-2026-12-13.txt` and
`codex/share-links-2026-12-13.txt`. The earlier three public links were also opened
anonymously in Edge; their accessibility and limited snapshot coverage were verified.
The three `/c/` links require account access and remain provenance links only.
Do not invent histories or replace missing text with summaries.

## Additional shares — December 13, 2026

All three additional URLs are retained in
[a separate append-only record](chatgpt/share-links-2026-12-13-additional.txt).
Each was opened in a new unsigned-in Edge context without an existing browser
profile or stored cookies. The first URL was retried; the other two were compared
against the earlier verified shares' complete captured visible text.

| Additional public share | Anonymous result | Coverage finding |
|---|---|---|
| [First supplied link](https://chatgpt.com/share/6b1e41e0-8bb0-83ec-b503-f1e65c0a4e98) | HTTP 503 on both attempts; “Details could not be loaded.” | Conversation identity and content cannot be verified. It does not provide verified Research coverage. |
| [Explain database tests](https://chatgpt.com/share/6b1e41e8-912c-83ec-8a9c-4a90fac923e0) | HTTP 200; correct title; 40,687 visible characters. | Captured visible content is identical to the earlier `6b1e3fb0` share; no additional coverage established. |
| [Format Commit Text](https://chatgpt.com/share/6b1e41ef-0290-83e8-907c-c6a9c4f9eefc) | HTTP 200; correct title; 32,001 visible characters. | Captured visible content is identical to the earlier `6b1e3fa3` share; no additional coverage established. |

[Supplemental verification metadata](share-verification-2026-12-13-additional.json)
records HTTP attempts, titles, content hashes and comparisons. This metadata is an
audit record, not a replacement conversation transcript. A successful HTTP status
alone is not treated as proof of complete native branch or attachment coverage.

At that check, the additional links did not resolve the Research/history gaps.
The subsequent owner-supplied full responses now resolve both text-truncation gaps;
the failed HTTP checks remain accurate historical observations. All earlier native
exports, attachments and share-link files remain unchanged.

## Final remediation recovery

The [alternative supplied share](https://chatgpt.com/s/cx_6b1e43cca200819185aa358fc44351d2)
returned HTTP 200 anonymously, titled “Build the ticket booking system incrementally,”
with 245,806 visible characters. It is the **Codex project conversation**, not
Research; neither missing Research response opening occurs in its contents.
It extends the earlier Codex snapshot through the `2c1da0c` completion response.
Its URL and [verification metadata](codex/alternative-share-verification-2026-12-13.json)
are appended separately; prior link records are unchanged.

Local discovery found two physical JSONL files for one logical Codex session,
`01a268f2-e4a6-7233-9a8c-46cbef45cca6`. No additional project-matching session or
archived-session file was found. The active second file includes implementation,
verification and remediation after the latest public snapshot. Byte-for-byte raw
snapshots are retained privately outside Git, including their original internal
runtime material. Original source files were not edited.

[Native user-visible records](codex/native-visible-20261213T071752Z/manifest.json)
preserve 1,802 original JSONL message/tool records across both files, in source
order through **2026-12-13 07:17:51.747 UTC (12:47:51.747 IST)**. Retained records
receive only privacy redactions. The manifest records original/stored hashes,
source line numbers, timestamps, record categories and redaction counts. There
are no invented messages, reconstructed tool outputs or replacement summaries.

An append-only continuation in the same directory adds 36 subsequent original
records, including recovery and Git-preparation work, for **1,838 total records**
through **2026-12-13 07:32:20.769 UTC (13:02:20.769 IST)**. Its manifest links the
original source prefix, tail byte range, timestamps and hashes. The earlier frozen
JSONL files were not replaced by a later snapshot.

These are **not complete unmodified raw runtime exports**: internal instructions,
private reasoning, compaction/bookkeeping and one history-inspection tool result
embedding internal material are excluded. The latter is original line 6670 of the
second source file, call `call_d16b7199b18146fc9b38e37bc113edfa`. Four embedded
private-image data occurrences and credential/personal/path values are redacted.
Tool output already truncated in a native record is retained as captured; absent
stdout is not fabricated. Raw internal material cannot simply be published as a
complete user-facing conversation export.

[A new original Research page](chatgpt/native-followup-2026-12-13/manifest.json)
preserves five additional turns, plus five overlapping prior turns in the original
newest-first page. Combined known Research coverage is **171 distinct turns**.
This page introduces no new tool-imposed message caps; its named attachments are
already represented in the original inventory.

Remaining limits: the original private `image(10).webp` is withheld; internal
runtime omissions are disclosed above; an active conversation's exchanges after
the recorded cutoff still require a final append-only snapshot before submission.
The owner must confirm whether any other assessment sessions exist. Complete
assessment-wide coverage is therefore not asserted without qualification.

The approved-repair continuation adds 19 original records, including the owner's
explicit authorization and the prepared-evidence commit, bringing the total to
**1,857 records through 07:37:31.105 UTC (13:07:31.105 IST)** on December 13.
Previous JSONL files remain unchanged; the manifest appends a new source-byte
range and stored hash. The repair operation itself will be recorded separately
after its verification.

## Local repair capture and final cutoff

The post-repair continuation adds 14 original records containing
the approved local rewrite and its verification, for **1,871 total
records through 07:42:48.243 UTC (13:12:48.243 IST)** on December 13.
Earlier history files remain unchanged. The final documentation-commit result and
this turn's later exchanges fall after this cutoff and require a subsequent
record before final submission; they are not represented as already captured.
Existing privacy/internal-runtime omissions remain disclosed above. No original
runtime source file was edited by the Git repair.
