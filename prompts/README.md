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

## Exact unresolved gaps

1. Research Take-Home Tests has two assistant messages capped by the native tool
   at 20,000 characters: turn `2c0c4a66-d3da-426a-a86b-996aaa940aa2`
   (`turns-009.json`, item 1), and turn
   `5712215a-6384-42f2-85d4-bbed26802f5d` (`turns-017.json`, item 1).
   Both retain the provider's `truncated: true` marker. Their omitted tails
   require a complete original export or accessible full-conversation share.
2. The original screenshot `image(10).webp` is not published for privacy reasons.
   Do not treat its attachment placeholder as complete original visual evidence.
3. The newly supplied Codex share resolves the earlier Stage 4–8 snapshot gap:
   anonymous Edge returned HTTP 200 and displayed 242,020 characters, including
   booking completion, frontend completion and final-audit/compliance exchanges
   through the user's offer to help. Exchanges after that snapshot require a
   subsequent append-only record or new share before final submission. Two local runtime records for logical Codex
   session `01a268f2-e4a6-7233-9a8c-46cbef45cca6` were found and left intact
   outside Git. They contain internal runtime material and cannot simply be
   published as complete user-facing conversation exports. The native read tool
   also returns capped tool records; that output has not been represented as
   complete or committed indiscriminately.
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

**The additional links do not resolve the remaining Research/history gaps.** The
two capped Research responses, withheld original screenshot and Codex exchanges
after its verified snapshot remain outstanding as detailed above. The previously
verified Codex snapshot continues to cover Stages 4–8 through its recorded cutoff.
All earlier native exports, attachments and share-link files remain unchanged.
