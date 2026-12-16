---
title: 'Players create and join tables in the web app'
type: feature
ticket: '4'
created: '2026-12-16'
status: built
baseline_revision: '95e3abff163515e28c764d0f0b93dc2e6d8eca34'
route: full
route_source: auto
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

**Traces:** E01-REQ-02, E01-REQ-03, E01-REQ-04, E01-REQ-05, OKR-1

**Problem:** The DM service can create and join tables, but there is no web app, so players cannot do it from a browser.

**Approach:** Create `apps/web` (React, TypeScript, Vite): a create-table form, a join screen at `/join/<table id>`, and a members list read from Supabase under the player's own anonymous token. Add CORS to the DM service for the web origin.

## Boundaries & Constraints

**Always:** AD-1 (the web app holds only the anon key and writes no game table; it acts through the DM service). AD-8 (anonymous sign-in per player). AD-9 (presentation only). Spine errors shape `{ "error": { "code", "message" } }` is read from the service. Display name 1 to 50 characters after trimming. Service origin and Supabase settings come from Vite environment variables; no secret in the app. CORS allows only the configured origin.

**Never:** Installability or manifest (story 3). Restoring membership on reopen (story 3). Hosting. Any in-session play. Revoking a link. Any change to the create or join behavior of the DM service beyond CORS. Any write to a game table from the browser.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E01-REQ-02 | Create | Name "Dragon's Rest" submitted | Anonymous sign-in, create request, join link shown | No error expected |
| E01-REQ-02 | Create failure | Service returns an error | Error shown, no link | Message from the error body |
| E01-REQ-03 | Open link | Valid `/join/<id>` | Anonymous sign-in, name prompt | No error expected |
| E01-REQ-03 | Join | Name "Ayla" submitted | Join request sent, members list shows every member | No error expected |
| E01-REQ-04 | Name bounds | Empty or 51-character name | Error shown, no join request sent | Inline error |
| E01-REQ-05 | Invalid link | Service returns 404 `table_not_found` | Invalid-link error, no members list | Members list unchanged |
| E01-REQ-05 | Service down | Request cannot reach the service | Error shown, entered name kept | Retry possible |
| E01-REQ-03 | Browser access | Preflight from the configured origin; from another origin | First allowed; second refused | n/a |

</frozen-after-approval>

## Code Map

- `services/dm/src/dm/main.py` -- `create_app` builds the app; add `CORSMiddleware` there. Keep `create_table` and `join_table` unchanged.
- `services/dm/src/dm/config.py` -- `Settings.from_env`. `PUBLIC_BASE_URL` is already the web origin and the join-link base, so reuse it as the allowed origin; add no setting.
- `services/dm/tests/test_tables_unit.py` -- `client()` helper builds the app with fakes; add CORS tests beside it.
- `services/dm/.env.example` -- already holds `PUBLIC_BASE_URL=http://localhost:5173`, the Vite dev origin. No change expected.
- `apps/web/` -- does not exist. Create with Vite's React-TS layout, `@supabase/supabase-js`, Vitest and Testing Library.
- `supabase/migrations/20261216100000_join_and_member_reads.sql` -- read policies the members list relies on (members of own tables). Do not change.
- `.gitignore` -- add `node_modules/` and `apps/web/dist/`.
- `AGENTS.md` -- add the web app's install, test and run commands once they exist.

## Tasks & Acceptance

**Execution:**
- [x] `services/dm/src/dm/main.py` -- add CORS for `public_base_url` only; allow `POST`, `GET` and the `Authorization` and `Content-Type` headers -- E01-REQ-03
- [x] `services/dm/tests/test_tables_unit.py` -- preflight from the web origin is allowed, from another origin is not -- E01-REQ-03
- [x] `apps/web/` -- scaffold Vite React-TS with pinned dependencies, env-driven config (`VITE_DM_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`), `.env.example` -- AD-9
- [x] `apps/web/src/api.ts` -- DM client: `createTable(name)` and `joinTable(tableId, displayName)` with the bearer token; parse the error shape; network failure becomes a distinct error -- E01-REQ-02/03/05
- [x] `apps/web/src/session.ts` -- Supabase client with anonymous sign-in (reuse an existing session) and `listMembers(tableId)` -- E01-REQ-03
- [x] `apps/web/src/` -- create screen at `/`, join screen at `/join/:tableId` (name prompt, bounds check, members list, error states) -- E01-REQ-02/03/04/05
- [x] `apps/web/src/*.test.tsx` -- one component test per matrix row with a stubbed API -- E01-REQ-02/03/04/05
- [x] `AGENTS.md`, `.gitignore` -- web commands, ignore build output -- housekeeping

**Acceptance Criteria:**
- E01-REQ-02: WHEN the create request fails, the web app shall show no join link.
- E01-REQ-04: WHEN the name is empty or over 50 characters, the web app shall send no join request.
- E01-REQ-03: The web app shall hold no Supabase service-role key and issue no write to a game table.
- E01-REQ-03: WHEN the browser origin is not the configured one, the DM service shall refuse the preflight.

## Implementation Notes

- 2026-12-16: `uv run pytest` 11 passed, 6 skipped; `npm test` 7 passed; `npm run build` succeeds. The two-profile manual check was not run (Docker not running).
- Dependencies resolved to current majors (Vite 8, TypeScript 7, Vitest 5); `package-lock.json` pins the tree.

## Plan Change Log

## Review Triage Log

Quick review, one pass. 2 patched, 8 rejected.

| Finding | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| `tsconfig.tsbuildinfo` committed build cache | low | patch | Deleted; `apps/web/*.tsbuildinfo` ignored. |
| Two anonymous sign-ins under StrictMode (`getAccessToken` race) | medium | patch | Shared in-flight promise added to `session.ts`. |
| No lockfile | false | rejected | `apps/web/package-lock.json` exists; the reviewer's diff left it out. |
| Join succeeds but members read fails, retry re-joins | low | rejected | Join is idempotent (story 2); fix needs new state handling. |
| Unset `VITE_*` gives a raw TypeError | low | rejected | Developer-only misconfiguration; `.env.example` documents the values. |
| UTF-16 vs code-point name length | low | rejected | Only for 26+ non-BMP characters; fix adds logic. |
| CORS: 500 responses carry no CORS header; path in `PUBLIC_BASE_URL` | low | rejected | Env value is a bare origin by convention; 500 handling is existing behavior. |
| CORS test covers POST preflight only | low | rejected | Plan's AC (refuse other origin) is covered. |
| Create tests do not assert sign-in, network failure or create-then-name path | low | rejected | Matrix rows are covered; extra tests are not defects. |
| No record of verification | false | rejected | Recorded in Implementation Notes; commands re-run by the builder. |

## Design Notes

- Routing is two paths, so use `window.location` with a tiny matcher or `react-router`; pick the smaller. No state library.
- The creator is already a member from story 1 with an empty name; after creating, the create screen should offer the same name prompt path (join again sets the name) rather than a separate rename route.
- Members list read: `from('member').select('display_name').eq('game_table_id', id)` under the user's session; row-level security does the filtering.

## Verification

**Commands:**
- `cd apps/web && npm test` -- expected: all component tests pass
- `cd apps/web && npm run build` -- expected: type-check and build succeed
- `cd services/dm && uv run pytest` -- expected: all tests pass (integration tests skip without Supabase)

**Manual checks:**
- Start local Supabase (Docker), the DM service and `npm run dev`. In two browser profiles create a table in one, open the link in the other, enter a name and see both members. Open a link with a made-up table id and see the error. Docker is not running in this session, so this check is left to the owner.

## Code Review

### 2026-12-16 — block 3 (api.ts, session.ts, deps.ts): 0 decision-needed, 2 patch, 0 defer, 17 rejected

- [x] [Review][Patch] The transport, session and wiring layers have no tests, so a changed path, header, error mapping, sign-in reuse or swapped `joinTable` arguments would pass the suite [apps/web/src/api.ts, apps/web/src/session.ts, apps/web/src/deps.ts]
- [x] [Review][Patch] `fetchAccessToken` ignores a `getSession()` error and falls through to anonymous sign-in, which can orphan the player's identity and memberships [apps/web/src/session.ts:25]

**Rejected**
- 2xx with an empty or non-JSON body: false, the service always returns JSON on success.
- Non-JSON or unexpected error body gives generic `http_error`: low, intended fallback; the service's 422 handler already uses the error shape.
- Unset `VITE_*` gives a raw `TypeError`: low, developer-only misconfiguration documented in `.env.example`.
- No fetch timeout: low, the user can reload; adds complexity.
- Error classes lack `this.name` or prototype fix: false, `instanceof` works at this target and in the tests.
- No retry on a stale token or 401: low, `supabase-js` refreshes; recovery belongs to story 3.
- Untyped client and `any`: low, no defect shown.
- No name validation in `api.ts`: false, `App.tsx` validates before calling.
- Unordered members list: low, cosmetic.
- `listMembers` without a session: false, join and create always fetch a token first.
- Not-a-member looks like an empty table: low, the caller is always a member after joining.
- No CORS test: false, `test_cors_preflight_allowed_only_for_web_origin` exists.
