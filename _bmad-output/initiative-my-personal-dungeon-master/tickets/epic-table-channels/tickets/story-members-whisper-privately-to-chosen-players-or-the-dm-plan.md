---
title: 'Members whisper privately to chosen players or the DM'
type: feature
ticket: '3'
created: '2026-12-17'
status: built
baseline_revision: 'd53585a18f848f23265b1c2ad3d3e200bd60cff7'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: ['_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E02-REQ-07, E02-REQ-08, E02-REQ-09, E02-REQ-10, E02-REQ-11; INV-5; OKR-1

**Problem:** Members can only talk to the whole table. They need to whisper to chosen members or to the DM alone, with the database, not app code, deciding who can read it (INV-5). Two gaps from stories 1 and 2 ride along: live delivery under row-level security has never been tested automatically, and a non-JSON reply from Supabase Auth gives an unhandled 500.

**Approach:** The existing `message` scope values `members` and `dm_only` get a recipient table and read policies. A service-role function stores a whisper and its recipients in one transaction. A new DM service endpoint calls it. The web app lists whispers apart from the shared area, with a form to pick recipients. An automated Realtime test subscribes as members and an outsider.

## Boundaries & Constraints

**Always:** INV-5 — only the sender and the named members read a whisper, and a DM-only whisper only its sender, enforced by row-level policies on the database. The web app writes no game table (AD-1); the DM service logs no whisper text and no recipient list; reads use the member's token (AD-2, AD-8); no model call reads a whisper (AD-6); the shared area (`table` scope) shows only table messages.

**Never:** the DM replying to or reading a DM-only whisper (epic-scene-play); relevance judgment of whispers (2.4); editing or recalling a whisper; named groups of recipients; searching whispers; changing the shared area, the DM's turn or the join behaviour (2.1, 2.2); rate limiting; a whisper ending the DM's turn.

**Decisions:** 2026-12-17 — a whisper that names its own sender is refused as a bad recipient; only a shared message ends the DM's turn. Both taken as recommended when the human approved the plan.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E02-REQ-07 | Whisper to members | A names B at a table of A, B, C | Stored with scope `members`; A and B read it, C does not | No error expected |
| E02-REQ-07 | Whisper form | A picks recipients and submits | One request to the service with A's token | No error expected |
| E02-REQ-07 | Bounds | Empty, whitespace only, 2001 characters, NUL | Nothing stored | 422 |
| E02-REQ-07 | Sender not a member | Non-member or unsigned request | Nothing stored | 403 / 401 |
| E02-REQ-08 | Whisper to the DM | A names no one | Stored with scope `dm_only`; only A reads it | No error expected |
| E02-REQ-09 | Bad recipient | Names a member of another table, an unknown id, or a malformed id | Nothing stored | 422 `bad_recipient` |
| E02-REQ-10 | Whisper reads | C reads messages, recipients, by REST and Realtime | C sees neither the whisper nor its recipients; B sees both | No error expected |
| E02-REQ-10 | DM-only reads | B reads after A whispers to the DM | B sees nothing | No error expected |
| E02-REQ-10 | Outsiders | A user with no membership reads | Nothing returned | No error expected |
| E02-REQ-11 | Display | B has the table open, A whispers to B | B sees it apart from the shared area, with sender and recipients, no reload | A sender with no name shows "(unnamed)" |
| E02-REQ-11 | Shared area | A whispers | The shared message list does not show it, for A or B | No error expected |
| E02-REQ-11 | Realtime test | Two members and an outsider subscribe; messages and whispers are stored | Members get table messages and the DM's-turn change; only recipients get a whisper; the outsider gets nothing | Test fails if a publication line is dropped |
| E02-REQ-11 | Auth reply guard | Supabase Auth answers 200 with a non-JSON body | 503 `storage_unavailable` | Not an unhandled 500 |

</frozen-after-approval>

## Code Map

- `supabase/migrations/` -- last is `20261216300000_join_link_token.sql`; add a later one. `message` already has `scope` enum (`table`, `members`, `dm_only`) and one policy `message_table_scope_read`, in `20261216200000_messages_and_dm_turn.sql`; `is_table_member` (security definer, `20261216100000`) is the pattern for a helper that avoids policy recursion. Add `message_recipient(message_id fk cascade, member_id fk member, primary key both)`, RLS on, select-only for `authenticated`, service-role writes; a security-definer stable helper that answers "may this caller read this whisper"; read policies on `message` (scopes `members`, `dm_only`) and on `message_recipient` that use it; `whisper(p_table_id, p_user_id, p_body, p_recipient_ids uuid[])` service-role function: sender must be a member (`DM403`), each recipient must be a member of the same table and not the sender (`DM422`), empty list gives `dm_only`, otherwise `members`; inserts the message and recipients in one transaction and does not touch `dm_turn_started`.
- `services/dm/src/dm/tables.py` -- `TableStore`, `SupabaseTableStore`, `StoredMessage`, `NotAMember`; add `BadRecipient`, a `whisper` store method mapping `DM403` and `DM422`. `SupabaseTokenVerifier.verify` (~line 205) calls `res.json()` unguarded: map `ValueError` to `StorageError`.
- `services/dm/src/dm/main.py` -- `post_message` and `_table_action` are the pattern; add `POST /tables/{table_id}/whispers` (body `{body, recipient_ids: list[str]}`, 1..2000 characters by code point, whitespace-only and NUL are 422, at most 50 recipient ids, 201 with the message id and scope); 422 `bad_recipient`; log table id and scope only.
- `services/dm/tests/test_tables_unit.py` -- `FakeStore`, `FakeVerifier`, `client()`; extend. `test_integration.py` -- `anonymous_token()`, `rest()`, `make_client()`; add the whisper-leak tests here.
- `apps/web/src/session.ts` -- `listMembers` returns names only: change it to return `{id, name}`. `listMessages` must now filter `scope = 'table'`, because the policy returns whispers too. Add `listWhispers` (scope `members` or `dm_only`, sender name, recipient names from `message_recipient`/`member`). `subscribeTable` already fires on every message insert, so whispers need no new channel. Reads only, no insert/update/upsert/delete/rpc.
- `apps/web/src/api.ts`, `deps.ts` -- `request()` and `Deps`; add `sendWhisper(tableId, body, recipientIds)`.
- `apps/web/src/App.tsx` -- `TableView` renders the members list, the shared area and the send form; add a "Whispers" list (`aria-label="Whispers"`, apart from Messages, each with sender and "to ..." recipients or "to the DM") and a whisper form (a Message box, a checkbox per other member, none checked means the DM alone, Send whisper). Client-side bounds as for messages. Every `listMembers` caller must adapt to the new shape.
- `apps/web/src/*.test.*` -- extend `makeDeps()`; new real-Supabase Realtime test (`apps/web/src/realtime.test.ts`), skipped unless `SUPABASE_URL`, `SUPABASE_ANON_KEY` and `SUPABASE_SERVICE_ROLE_KEY` are set; it uses `supabase-js` (already a dependency): three anonymous clients, service-role calls to set up a table and members and to store messages. Check that vitest's environment has a WebSocket (use `// @vitest-environment node` if not).
- Do not change: join, create, close/open and link endpoints; `post_message`; `start_dm_turn`; existing policies and grants.

## Tasks & Acceptance

**Execution:**
- [x] `supabase/migrations/<next>_whispers.sql` -- `message_recipient`, the readability helper, policies, `whisper(...)` function with grants as above; recipients live in their own table so a whisper's visibility is data (AD-2).
- [x] `services/dm/src/dm/tables.py` -- `BadRecipient`; store `whisper`; map `DM403` and `DM422`; guard the Auth reply parse.
- [x] `services/dm/src/dm/main.py` -- the whispers endpoint and its errors.
- [x] `services/dm/tests/` -- unit: bounds (0, whitespace, 2000, 2001, NUL), 401, 403, bad recipient, malformed recipient id, recipient list cap, text and recipients absent from logs, Auth non-JSON reply gives 503. Integration with three members: whisper to B reads for A and B and not C (REST, messages and recipients); DM-only reads for the sender only; outsider reads nothing; cross-table recipient refused with nothing stored; naming yourself refused; whisper leaves `dm_turn_started` alone; a table message still reads for all.
- [x] `apps/web/src/session.ts`, `api.ts`, `deps.ts` -- members with ids, `listMessages` filtered to `table`, `listWhispers`, `sendWhisper`.
- [x] `apps/web/src/App.tsx` -- Whispers list and form.
- [x] `apps/web/src/*.test.*` -- component tests for the web rows of the matrix; session tests for the query shapes (the `scope` filter and the whisper query).
- [x] `apps/web/src/realtime.test.ts` -- the automated Realtime-under-RLS test from the matrix.

**Acceptance Criteria:**
- E02-REQ-10: The database shall return a whisper and its recipient list to its sender and named members only, by REST and by Realtime.
- E02-REQ-07: WHEN the service stores a whisper, it shall make no model call and write no whisper text or recipient to its logs.
- E02-REQ-11: WHEN a whisper is stored, the web app shall show it to its recipients without a reload, apart from the shared area.
- AD-1: The web source shall contain no insert, update, upsert, delete or rpc call.

## Implementation Notes

## Plan Change Log

## Review Triage Log

Pass 1. Verdicts: 0 high, 1 medium, 4 low or false, all patched or rejected. Source: quick lens plus one failure the author saw while verifying.

| Verdict | Route | Finding and evidence |
| --- | --- | --- |
| medium | patch | `realtime.test.ts` failed on its first run after `supabase db reset` (reproduced twice, also after restarting the Realtime container) and passed on every rerun: Realtime delivers nothing for a while after a reset, and AGENTS.md's own flow resets first. Patched with a warm-up loop of probe messages, then the events are cleared; passes straight after a reset. |
| low | rejected | Malformed recipient id from a non-member gives 422, not 403 (`post_whisper` parses ids before the store call). Nothing is stored or leaked; the fix reorders validation and adds a branch. |
| low | rejected | `message_recipient` has no table-match constraint, so a direct service-role insert could name a recipient from another table. Every write goes through `whisper()` (AD-1) and no other writer exists; a composite-key or trigger guard is new schema surface. Worth revisiting when a second writer appears. |
| false | rejected | `me` and `data` set in separate calls could render the sender's own checkbox: both are set in one async callback and React 18 batches them. |
| low | rejected | The shared-area row is only mocked in `App.test.tsx`; the real guarantee is the `scope = 'table'` filter, asserted in `session.test.ts`, and the integration test reads a table message and whispers together. |
| n/a | fixed | Task checkboxes were unticked; ticked. |

## Design Notes

- Recipients are member ids, not display names, because names can repeat or be empty. The form takes them from the members list.
- A whisper shows its recipients to everyone who can read it. A whisper to the DM alone has none.
- The read policy runs for Realtime as well as REST, so the web app subscribes to `message` as before and a non-recipient simply never gets the event.
- A whisper is stored in one function so the message and its recipients commit together; Realtime therefore never announces a whisper whose recipients are missing.

## Verification

**Commands:**
- Local Supabase: before `supabase start`, run `echo -n v16.8 > supabase/.temp/rest-version` (local PostgREST needs it); when finished run `supabase stop` and `echo -n v17.1 > supabase/.temp/rest-version`. Use inline env overrides; do not edit any `.env` file.
- `cd services/dm && uv run pytest` -- expected: all pass (integration ones skip without Supabase env)
- `supabase db reset`, export `supabase status -o env` values (`API_URL`, `ANON_KEY`, `SERVICE_ROLE_KEY` as `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`), then `cd services/dm && uv run pytest tests/test_integration.py` -- expected: pass
- same environment, `cd apps/web && npm test && npm run build` -- expected: pass, including `realtime.test.ts`
- `grep -rnE "\.(insert|update|upsert|delete|rpc)\(" apps/web/src --include=*.ts --include=*.tsx --exclude=*.test.*` -- expected: no output

**Manual checks (if no CLI):**
- Run local Supabase, the DM service and the web app (see AGENTS.md). With three profiles A, B, C at one table: whisper from A to B shows in A and B under Whispers and never in C or the shared area; a whisper from A to nobody shows only in A; a shared message still shows for all.

## Code Review

### 2026-12-17 Formal thorough review of the whispers migration and its tests: 0 decision-needed, 3 patch, 0 defer, 24 rejected.

- [x] [Review][Patch] `message_recipient` accepts a recipient from another table or the sender when written outside `whisper()`; add a before-insert trigger raising DM422 [supabase/migrations/20261217000000_whispers.sql]
- [x] [Review][Patch] No test whispers to two recipients or sends a repeated recipient id; add both to the integration tests [services/dm/tests/test_integration.py]
- [x] [Review][Patch] The Realtime test's warm-up waits only for member a, so b and c's "nothing arrived" checks could pass vacuously; wait for a, b and c [apps/web/src/realtime.test.ts]

Rejected: embed ambiguity (false, `session.ts` already uses `member!member_id`); no endpoint or UI in the diff, DM as a reader, edited story 1 test, extra recipient rules (false, scope of the narrowed diff or decided in the plan); member FK `on delete`, concurrent member delete, orphaned sender row (false, removing members is a non-goal and `member_id` is not null); whisper() not bounding the body or the id array, an index or performance note, Realtime test hygiene (channels, `URL` shadow, silent `waitFor`, `CHANNEL_ERROR`, join statuses, an unused variable), `message_recipient` not in Realtime, tests skipped without env (low, rejected: fixes add complexity or follow the repo convention).
