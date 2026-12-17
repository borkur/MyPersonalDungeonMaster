---
title: "The join screen shows the table's name"
type: feature
ticket: '5'
created: '2026-12-17'
status: built
baseline_revision: '839b362697737dbdf7ad9f7630e34997025d470a'
route: full
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: ['_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E02-REQ-32, E02-REQ-33; OKR-1

**Problem:** A player opening a join link cannot tell which table it is for: the name sits behind the member-only read policy, so the join screen cannot read it.

**Approach:** A service-role SQL function maps a link token to the table's name. A new DM service endpoint returns it (the DM service holds the service role, AD-1). The join screen asks for it on load and shows it; a bad link shows an error and no name.

## Boundaries & Constraints

**Always:** `game_table` read policies do not change (AD-2, AD-8). The browser never reads the token from the database. The endpoint returns the name only: no token, member list or creator. The service logs neither the token nor the name. The endpoint needs a bearer token like the other endpoints.

**Never:** showing any other table detail before joining; rate limiting the lookup (deferred); changing the join call or the creator's own join panel (2.1, 2.2); hiding the name of a closed table on a valid link (the closed-table error appears on joining, E02-REQ-27).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E02-REQ-32 | Valid link | `GET /join/{token}` with a bearer token, token of an existing table | 200 `{"name": "<table name>"}`; the join screen shows the name above the form | No error expected |
| E02-REQ-32 | Closed table, valid link | Same, table closed | 200 with the name | Joining still refuses with `table_closed` |
| E02-REQ-33 | Revoked or unknown link | Old token, random UUID, or a non-UUID | 404 `{"error":{"code":"invalid_link",...}}`, no name | The join screen shows "This join link is not valid." and no join form |
| E02-REQ-33 | No bearer token | Header missing | 401 `unauthorized` | As for the other endpoints |
| E02-REQ-32 | Storage down | Supabase unreachable | 503 `storage_unavailable` | The join screen shows the error message; the join form still renders |

</frozen-after-approval>

## Code Map

- `supabase/migrations/20261216300000_join_link_token.sql` -- `table_join_link(game_table_id, token, closed)`; `join_game_table_by_token` shows the style (service-role execute only, `DM404` for an unknown token). Do not edit; add a new migration.
- `services/dm/src/dm/tables.py` -- `TableStore` protocol and `SupabaseTableStore.join_table` (maps `DM404` to `InvalidLink`, else `StorageError`); add `table_name_for_link`.
- `services/dm/src/dm/main.py:209` -- `POST /join/{link_token}` handler: bearer check, `verifier.verify`, `UUID` parse to `InvalidLink`, error mapping. Add `GET /join/{link_token}` beside it in the same style.
- `apps/web/src/api.ts` -- `joinTable`, `request` helper; add `getJoinTarget`. `apps/web/src/deps.ts` -- `Deps` and `liveDeps`; add `getJoinTarget(linkToken)` returning the name.
- `apps/web/src/App.tsx:351` -- `JoinScreen` (ensures a session, then renders `JoinPanel`); `errorMessage` already maps `invalid_link`.
- Tests: `services/dm/tests/test_tables_unit.py` (fake store), `test_integration.py` (real Supabase), `apps/web/src/App.test.tsx`, `api.test.ts`, `deps.test.ts` (fake deps and fetch).

## Tasks & Acceptance

**Execution:**
- [x] `supabase/migrations/20261217100000_join_link_table_name.sql` -- `join_link_table_name(p_token uuid) returns text`, sql, stable, security invoker; revoke from public, anon, authenticated; execute to `service_role` only -- unknown token gives null
- [x] `services/dm/src/dm/tables.py` -- `table_name_for_link(token) -> str` on the protocol and Supabase store; null result raises `InvalidLink`, other failures `StorageError` -- E02-REQ-33
- [x] `services/dm/src/dm/main.py` -- `GET /join/{link_token}` returning `{"name": ...}`; 401, 404 `invalid_link`, 503 as above; log nothing of the token or name -- E02-REQ-32, E02-REQ-33
- [x] `apps/web/src/api.ts`, `deps.ts` -- `getJoinTarget` client call and dep -- plumbing
- [x] `apps/web/src/App.tsx` -- `JoinScreen` loads the name after the session is ready, shows it in a heading, shows `errorMessage` and no `JoinPanel` on `invalid_link`; other errors show the message and keep the form -- E02-REQ-32, E02-REQ-33
- [x] Tests for every Matrix row in the unit, integration and web test files; the integration test covers a revoked token and a closed table

**Acceptance Criteria:**
- E02-REQ-32: WHEN a player opens a valid join link, the join screen shall show the table's name before the player joins.
- E02-REQ-33: IF a join link is revoked, unknown or not a UUID, THEN the endpoint shall return 404 `invalid_link` and the body shall hold no table name.
- E02-REQ-33: The response of the endpoint shall hold no key other than `name`.
- Browser database reads shall not touch `table_join_link` (AD-1, AD-8): the AD-1 grep stays empty.

## Implementation Notes

## Plan Change Log

## Review Triage Log

### Pass 1 (quick): 0 high, 1 medium, 3 low, 2 false, 0 maybe-false. 1 patch, 0 defer, 5 rejected.

| # | Finding | Verdict | Route | Evidence |
|---|---------|---------|-------|----------|
| 1 | `JoinScreen` renders the join form while the name lookup is pending, so a bad link flashes a form | medium | patch | `setReady(true)` ran before `getJoinTarget`; E02-REQ-33 says no join form. Gated the form on a `looked` flag set after the lookup settles; added a pending-lookup test. |
| 2 | A failed session leaves "Join a table" and an error with no name | low | rejected | Same as before this change; the lookup cannot run without a session. |
| 3 | `request` has an optional body and a method default, unguarded for a future POST without a body | low | rejected | No caller omits the body; a guard adds branches for a case nobody reaches. |
| 4 | Migration: no defect found | false | rejected | Reviewer reported no bug; the integration test reads the name through the function. |
| 5 | `table_name_for_link` maps an unexpected payload to `InvalidLink` instead of `StorageError` | low | rejected | PostgREST returns a string or null for a scalar function; another shape is not reachable. |
| 6 | Endpoint and AD-1 grep meet the plan | false | rejected | Reviewer reported no defect. |

## Design Notes

The function returns the name, not a row, so a caller cannot get the token or creator by accident. The join page already requires a session (`ensureSession`), so the web client sends its bearer token as for every other call; no new auth path. Heading shape: `Join a table` stays, with the name in an `<h2>` beneath it.

## Verification

**Commands:**
- Local Supabase: before `supabase start`, run `echo -n v16.8 > supabase/.temp/rest-version`; when finished run `supabase stop` and `echo -n v17.1 > supabase/.temp/rest-version`. Use inline env overrides; do not edit any `.env` file.
- `cd services/dm && uv run pytest` -- expected: all pass
- `supabase db reset`, export `supabase status -o env` values (`API_URL`, `ANON_KEY`, `SERVICE_ROLE_KEY` as `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`), then `cd services/dm && uv run pytest tests/test_integration.py` -- expected: pass
- same environment, `cd apps/web && npm test && npm run build` -- expected: pass
- `grep -rnE "\.(insert|update|upsert|delete|rpc)\(" apps/web/src --include='*.ts' --include='*.tsx' --exclude='*.test.*'` -- expected: no output

**Manual checks (if no CLI):**
- Open a valid join link in a second profile: the table's name shows above the form. Revoke the link in the creator's profile and reload: "This join link is not valid." and no form.
