---
title: 'A player joins a table by link and only members can read it'
type: feature
ticket: '2'
created: '2026-12-16'
status: built
baseline_revision: 'b3952169ea2ca51481867f07dc75d4f8d2e5679e'
route: full
route_source: pinned
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E01-REQ-03, E01-REQ-04, E01-REQ-05, E01-REQ-08, OKR-1

**Problem:** A table exists, but only its creator is a member, no one else can join, and nothing limits who can read it.

**Approach:** Add `POST /tables/{table_id}/members` to the DM service, backed by one database function that upserts the member with the sent display name. Add row-level read policies so a signed-in player reads only the tables and members of tables they belong to.

## Boundaries & Constraints

**Always:** AD-1 (the service writes with the service role). AD-8 (reads key on membership, not on the anonymous claim). AD-9, AD-12. Spine conventions: errors as `{ "error": { "code", "message" } }`, no stack traces, structured JSON logs. A display name is 1 to 50 characters after trimming.

**Never:** Any web screen (story 4). Installability (story 3). Revoking a link, expiring a link or closing a table (open question, not this story). Any write policy for `anon` or `authenticated`. Any change to the create-table call's behavior. A read policy that checks `is_anonymous`.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E01-REQ-03 | Join | Valid token, stored table id, name "Ayla" | 200, `member` row for that user and table | No error expected |
| E01-REQ-03 | No account | Anonymous-sign-in token | Accepted as proof of identity | No error expected |
| E01-REQ-03 | Join again | Same user joins twice | One member row | No duplicate |
| E01-REQ-03 | Unsigned join | No token, or a bad token | 401 with the error shape | No member row |
| E01-REQ-04 | Display name | Name "Ayla" | Stored name is "Ayla" | n/a |
| E01-REQ-04 | Rename on join | Member joins again with a new name | Stored name is the new one | n/a |
| E01-REQ-04 | Name required | Empty, blank, or 51-character name | 422 with the error shape | No member row |
| E01-REQ-05 | Invalid link | Valid identifier naming no table | 404 `table_not_found` | No member row |
| E01-REQ-05 | Malformed link | `not-an-id` | Same 404 and body as the unknown table | No member row |
| E01-REQ-05 | Storage failure | Database unreachable | 503 `storage_unavailable` | No member row, no stack trace |
| E01-REQ-08 | Members read | Member queries `game_table` and `member` with their token | Only their tables and those tables' members | n/a |
| E01-REQ-08 | Non-member | Signed-in non-member queries both | No rows | n/a |
| E01-REQ-08 | Membership is the key | Anonymous member queries with their token | Their rows are returned | n/a |

</frozen-after-approval>

## Code Map

- `services/dm/src/dm/main.py` -- `create_app` wires `POST /tables`; add the join route beside it. Reuse `error_response`, `log`, the bearer-header parsing (extract it into a helper rather than copy it) and the `AuthError` / `StorageError` mapping. Do not change `POST /tables`.
- `services/dm/src/dm/tables.py` -- `TableStore` protocol, `SupabaseTableStore` (RPC call, `except Exception` becomes `StorageError`), `SupabaseTokenVerifier`. Add `join_table` to both, and a `TableNotFound` exception.
- `supabase/migrations/20261215000000_game_table_and_member.sql` -- RLS on, no policies, privileges revoked from `anon` and `authenticated`. Never edit it; add a new migration. `create_game_table` is the pattern for the new function (`security invoker`, execute granted to `service_role` only).
- `supabase/migrations/20261216000000_grant_service_role.sql` -- service_role table grants; the new function needs none beyond execute.
- `services/dm/tests/test_tables_unit.py` -- `FakeVerifier`, `FakeStore`, `client()` helpers to extend. `test_integration.py` -- `anonymous_token()`, `rest()` helpers to reuse.

## Tasks & Acceptance

**Execution:**
- [x] `supabase/migrations/20261216100000_join_and_member_reads.sql` -- add `join_game_table(p_table_id, p_user_id, p_display_name)` that raises when the table does not exist and otherwise upserts the member, replacing the name (execute for `service_role` only); add `is_table_member(uuid)` as `security definer` with a fixed `search_path`, and `select` policies on `game_table` and `member` for `authenticated` using it; grant `select` on both tables to `authenticated` only -- E01-REQ-03/04/08
- [x] `services/dm/src/dm/tables.py` -- `TableNotFound`; `join_table(table_id: UUID, user_id, display_name)` on the protocol and `SupabaseTableStore`, mapping the function's not-found error to `TableNotFound` and every other failure to `StorageError` -- E01-REQ-03/05
- [x] `services/dm/src/dm/main.py` -- `POST /tables/{table_id}/members` with a body `display_name` (trimmed, 1 to 50); parse the id as a UUID and treat a malformed one as `TableNotFound`; verify the token before touching storage; return the `member` fields -- E01-REQ-03/04/05
- [x] `services/dm/tests/test_tables_unit.py` -- the matrix rows that need no database: join, join again, unsigned, name bounds, unknown and malformed ids give the same body, storage failure -- E01-REQ-03/04/05
- [x] `services/dm/tests/test_integration.py` -- create as user A, join as B, join again and rename, read as A, B, a non-member C and the anon key alone, anonymous member reads, unknown table, unreachable storage -- E01-REQ-03/04/05/08
- [x] `AGENTS.md` -- only if a run or test command changed; expected none

**Acceptance Criteria:**
- E01-REQ-03: WHEN a member joins a table again, the database shall hold exactly one member row for that user and table.
- E01-REQ-05: WHEN the table identifier is unknown or malformed, the service shall return the same status and error body in both cases.
- E01-REQ-08: WHEN a request uses the anon key alone, the database shall return no `game_table` or `member` rows.
- E01-REQ-08: WHEN a write to `game_table` or `member` uses the anon key or a player token, the database shall refuse it.
- The read policies shall not reference `is_anonymous` or any token claim other than the user id.
- `POST /tables` shall behave as before.

## Implementation Notes

- 2026-12-16: local Supabase would not start with the CLI's pinned `postgrest:v17.1` (image not found in any registry). Setting `supabase/.temp/rest-version` to `v16.8` (gitignored) let it start. With that, `supabase db reset` and the full suite pass against the local stack: 16 passed, 0 skipped. This confirms the `DM404` to 404 mapping against the real supabase-py error.
- Before that run, the migrations were also checked in a bare Postgres container.

## Plan Change Log

## Review Triage Log

Quick review, one pass. Verdicts: 1 medium, 2 low patched, 3 low rejected.

| Finding | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| Anon read assertions expect `[]` but anon has no privileges, so PostgREST refuses | medium | patch | Migration 1 revokes all from anon. Test now accepts a 401/403 refusal or no rows. |
| No test of a player-token write refusal | low | patch | Added to the integration test; the AC names it. |
| Import order and blank-line slips | low | patch | Tidied. |
| `POST /tables` unchanged has no dedicated check | low | rejected | Existing create tests cover the path; reviewer found no defect. |
| Parse failure after RPC maps to 503; FK race maps to 503 | low | rejected | Follows the plan's mapping; no delete path exists. |
| Plan checkboxes unticked | low | rejected | Housekeeping, ticked. |

## Design Notes

- The `member` read policy cannot select from `member` directly without recursing; `is_table_member` as `security definer` avoids that. It returns a boolean only, so it leaks nothing a member could not already read.
- The not-found case is raised inside `join_game_table` (a custom SQLSTATE the service maps), so lookup and insert are one atomic call and there is no check-then-insert race.
- Join is `insert ... on conflict (game_table_id, user_id) do update set display_name`. This also lets the story-1 creator, stored with an empty name, set one.
- Story 1 built the 401/503 mapping inline in the route. This story extracts the bearer-token parsing into a helper because a second route now needs it.

## Verification

**Commands:**
- `supabase start && supabase db reset` -- expected: both migrations apply cleanly
- `cd services/dm && uv run pytest` -- expected: all tests pass, with the integration tests run using values from `supabase status -o env`
- `docker build -t dm services/dm` -- expected: image builds

**Manual checks:**
- Run the container against local Supabase. Create as user A, join as B with a name, read as B (table and both members), as C (no rows) and with the anon key alone (no rows). Join a made-up table id and see the error.
- Stop the database and POST a join: 503 and no member row.
