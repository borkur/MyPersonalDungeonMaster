---
title: "The creator manages the table's join link"
type: feature
ticket: '2'
created: '2026-12-16'
status: built
baseline_revision: '4d0bc1392b497e169ed3d42867cbe1cce6bdd755'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: ['_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E02-REQ-24, E02-REQ-25, E02-REQ-26, E02-REQ-27, E02-REQ-28, E02-REQ-29, E02-REQ-30, E02-REQ-31; OKR-1

**Problem:** The join link is the bare table id, so it can never be withdrawn, and anyone who holds it can join forever. The creator needs to revoke it, get a new one, and close the table to new guests, while existing members keep their access.

**Approach:** A service-only `table_join_link` row per table holds a revocable token and a closed flag. The join link carries the token, and the DM service joins by token. Three creator-only endpoints revoke the link, close and open the table. The table view shows the creator the current link and the controls.

## Boundaries & Constraints

**Always:** The web app writes no game table (AD-1). Reads stay keyed on membership (AD-2, AD-8), so existing members still read the table after a revoke or close, and a member who joined before this change still reopens at the root and sees it. The display-name bounds and the `{error: {code, message}}` shape from stories 1.2 and 1.4 stay. The token is never readable by the browser's own token.

**Never:** removing a member, deleting a table, link expiry, several links per table, accounts, telling members the link changed. Do not touch messages, the DM's turn or Realtime (story 2.1), whispers (2.3) or the side chat (2.4).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E02-REQ-24 | Link token | A table is created | The join link ends in a token, not the table id | No error expected |
| E02-REQ-24 | Revoke | The creator revokes | A new link is returned and shown; the old token no longer works | No error expected |
| E02-REQ-25 | Revoked link | Join with the old token, or with a bare table id | No member added | 404 `invalid_link`; the app shows an invalid-link error |
| E02-REQ-26 | Close | The creator closes; a non-member joins with the current link | No member added | 403 `table_closed` |
| E02-REQ-27 | Closed table | A player opens a closed table's link | Closed-table error shown, no member added | App error text |
| E02-REQ-28 | Open again | The creator opens; the guest joins | Joined | No error expected |
| E02-REQ-29 | Creator only | Another member, or a non-member, revokes, closes or opens | Nothing changes | 403 `not_creator` |
| E02-REQ-30 | Link controls | The creator and another member view the table | Link and controls shown to the creator only | No error expected |
| E02-REQ-31 | Members keep access | Revoke, then close | Members still read the table; a member renames on the closed table | No error expected |

</frozen-after-approval>

## Code Map

- `supabase/migrations/` -- last is `20261216200000_messages_and_dm_turn.sql`; add a later one. Pattern: RLS on with no policy, `revoke all` from anon/authenticated, service-role functions with `revoke ... from public, anon, authenticated`, custom SQLSTATE (`DM404` not found; `DM403` not a member). `is_table_member` stays untouched. `20261216100000_join_and_member_reads.sql` holds the `join_game_table(table_id, ...)` upsert to replace.
- `services/dm/src/dm/tables.py` -- `TableStore`, `SupabaseTableStore.create_table/join_table`, `build_join_link(base, table_id)`, `StorageError`/`TableNotFound`/`NotAMember`.
- `services/dm/src/dm/main.py` -- `create_table`, `join_table` (`POST /tables/{id}/members`), `_table_action(table_id, request, action)` wrapper (token, UUID parse, `NotAMember` to 403, `StorageError` to 503). `allow_methods` is POST and GET, enough since every new endpoint is a POST.
- `services/dm/tests/test_tables_unit.py` -- `FakeStore`, `FakeVerifier`, `client()`; `test_integration.py` -- `anonymous_token`, `table_with_two_members`, `read_as`, `rest`.
- `apps/web/src/api.ts` (`request`, `joinTable(tableId, ...)` void), `deps.ts`, `session.ts` (`getAccessToken`, `getTable`), `App.tsx` (`errorMessage`, `JoinPanel`, `CreateScreen`, `JoinScreen`, `TableView`), `App.test.tsx` (`makeDeps`).
- Do not change: `is_table_member`, the member and message read policies, `create_game_table`, the member upsert semantics, the messages and DM-turn endpoints.

## Tasks & Acceptance

**Execution:**
- [x] `supabase/migrations/20261216300000_join_link_token.sql` -- table `table_join_link(game_table_id pk fk cascade, token uuid unique default gen_random_uuid(), closed boolean default false)`, RLS on, no policy, no grants to anon or authenticated, full to service_role; backfill a row for every existing table; trigger on `game_table` insert adds the row; functions (service-role only) `join_game_table_by_token(token, user, name)` (unknown token raises `DM404`; closed and caller not yet a member raises `DM409`; otherwise the member upsert, returning the table id), `get_join_link(table, user)`, `revoke_join_link(table, user)` (new token), `set_table_closed(table, user, closed)`; the last three raise `DM403` unless the user is `game_table.created_by`. Drop `join_game_table(uuid, uuid, text)`.
- [x] `services/dm/src/dm/tables.py`, `main.py` -- `build_join_link` takes the token; create returns the token link; `POST /join/{token}` replaces `POST /tables/{id}/members` and returns the member including `table_id`; `POST /tables/{id}/join-link` (current link and closed state), `/join-link/revoke` (new link), `/close`, `/open`, all creator only. Errors: `invalid_link` 404, `table_closed` 403, `not_creator` 403, plus the existing 401 and 503. A malformed token is `invalid_link`. Log table id only, never the token.
- [x] `services/dm/tests/` -- update the join tests to tokens; unit and integration tests for every matrix row, including a bare table id as the link, the old token after a revoke, a guest refused then admitted after open, a closed-table rename, a non-creator member and a non-member refused with nothing changed, and an existing member still reading after revoke and close.
- [x] `apps/web/src/api.ts`, `deps.ts`, `session.ts` -- `joinTable(token, name)` returns the member's `table_id`; `getJoinLink`, `revokeJoinLink`, `setTableClosed`; `getTable` also returns `created_by`; a `getUserId`.
- [x] `apps/web/src/App.tsx` -- `/join/<token>` joins with the token and then shows `TableView` for the returned table id; `CreateScreen` joins the creator with the token from the new link; `errorMessage` maps `invalid_link` to an invalid-link text and `table_closed` to a closed-table text, and `JoinPanel` disables Join on either; `TableView` shows the link, Revoke, and a Close or Open button to the creator only.
- [x] `apps/web/src/*.test.*` -- component tests for the web rows of the matrix; keep the existing tests green, adjusting only the join-by-id ones.

**Acceptance Criteria:**
- E02-REQ-24: WHEN the creator revokes the link, the web app shall show the creator the new link.
- E02-REQ-25: IF the DM service reports an invalid link, THEN the web app shall show an invalid-link error.
- E02-REQ-31: WHEN a member of a closed table submits a new display name, the DM service shall accept it.
- AD-1: The web source shall contain no insert, update, upsert, delete or rpc call.
- E02-REQ-24: The token shall not be readable through any browser-token read.

## Implementation Notes

## Plan Change Log

## Review Triage Log

Pass 1 (quick lens). Verdicts: 0 high, 5 medium, 1 low, 2 rejected.

| Verdict | Route | Finding and evidence |
| --- | --- | --- |
| medium | patch | uvicorn's default access log writes `POST /join/<token>`, so the live token lands in the service logs (Dockerfile CMD; nothing disables the access log). |
| medium | patch | `create_table` is now two calls (`create_game_table`, then `get_join_link`); a failure of the second leaves a table with no returned link and a retry makes a second one. The "single function" comment is stale. |
| medium | patch | The "Share this link" paragraph in `CreateScreen` keeps showing the original link after the creator revokes it in `TableView` (E02-REQ-24). |
| medium | patch | `getJoinLink` sits inside `TableView.load`'s try, so a DM service outage fails the creator's whole table view although messages and members read straight from Supabase. |
| medium | patch | `linkAction` writes data without the `latest` sequence guard, so an in-flight `load()` can put the revoked link or old closed state back. |
| low | patch | The integration test rebinds `token` (the access token) to the link token; rename. Direct fix. |
| low | rejected | Malformed table id returns `not_creator` where messages return `not_a_member`: intended; both refuse and reveal nothing. |
| n/a | rejected | Unticked task boxes and empty Implementation Notes: bookkeeping done at step 5. |

## Design Notes

- The token lives in its own service-only table, not on `game_table`: members may read `game_table`, and Realtime broadcasts its rows, so a column there would leak the link to every member and break creator-only control. The creator reads the current link through `POST /tables/{id}/join-link`; the web app learns who the creator is from `created_by`, which members already read.
- A closed table refuses only people who are not yet members; closing and opening keep the same token, and revoking always issues a new one and leaves the closed state alone.
- New error codes `invalid_link` and `table_closed` replace `table_not_found` on join; the shape is unchanged. A bare table id fails as an invalid link because it matches no token.

## Verification

**Commands:**
- `cd services/dm && uv run pytest` -- expected: all pass
- `supabase db reset`, export `supabase status -o env` values, then `cd services/dm && uv run pytest tests/test_integration.py` -- expected: pass (set `supabase/.temp/rest-version` to v16.8 first and restore v17.1 afterwards; stop Supabase)
- `cd apps/web && npm test && npm run build` -- expected: pass
- `grep -rnE '\.(insert|update|upsert|delete|rpc)\(' apps/web/src --include='*.ts' --include='*.tsx' --exclude='*.test.*'` -- expected: no output

**Manual checks (if no CLI):**
- Follow the story's Verify steps in two or three browser profiles. After a build, unregister any old service worker on `localhost:5173` first.
