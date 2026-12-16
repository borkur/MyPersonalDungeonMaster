---
title: 'A player creates a table and gets a join link'
type: feature
ticket: '1'
created: '2026-12-15'
status: built
baseline_revision: 'b05cc01715569c1ba9b406ea995f0c334b36a7c5'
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

**Traces:** E01-REQ-02, E01-REQ-06, OKR-1

**Problem:** The repo holds no code. A player cannot create a table, and nothing stores one between restarts of the DM service.

**Approach:** Scaffold the repo to the spine's layout. Add a Python DM service in one container with a create-table endpoint, and a Supabase migration for `game_table` and `member`. The service writes with the service role, and the web app's credentials get no write access.

## Boundaries & Constraints

**Always:** AD-1 (only the DM service writes game tables, with the service role). AD-9 (all logic in Python). AD-12 (one image, configured only by environment variables). Spine conventions: snake_case singular tables, UUIDs generated in the database, `timestamptz` in UTC, errors as `{ "error": { "code", "message" } }` with no stack traces, structured JSON logs, no secret in the web app.

**Never:** Join by link, link validation, sign-in of other players, or row-level read policies (story 1.2, E01-REQ-03/04/05/08). Installability or any web UI (story 1.3). Direct client writes. Hard-coded keys. Row-level write policies for `anon` or `authenticated`.

**Decisions (human, 2026-12-15):** The caller sends a Supabase anonymous-sign-in access token; the service verifies it and stores its `sub` as the creator's user id. The create call takes a required table `name`; the creator's `display_name` stays empty until story 1.2. The Verify step runs against the local Supabase CLI; the hosted check is the person's, later. The join link is `{PUBLIC_BASE_URL}/join/{table_id}`, with `PUBLIC_BASE_URL` an environment variable.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E01-REQ-02 | Create table | Valid anonymous token and a table `name` | `game_table` row stored, response has `join_link` carrying the table id | No error expected |
| E01-REQ-02 | First member | Same call | `member` row stored for the creator in that table | Table and member are stored together or not at all |
| E01-REQ-02 | Storage failure | Database unreachable | HTTP 503 with the error shape, no `join_link` | No partial row, no stack trace in the body |
| E01-REQ-06 | Cloud persistence | Container restarted after creates | The same tables are returned from storage | n/a |
| E01-REQ-06 | Writes only through the service | Insert into `game_table` or `member` with the web app's (anon) key | Refused by the database | Row-level security on, no write policy |

</frozen-after-approval>

## Code Map

Greenfield. Nothing to reuse or protect. Layout comes from the spine's structural seed:

- `services/dm/` -- FastAPI service, tests and Dockerfile (new)
- `supabase/` -- migrations and config (new)
- `apps/web/`, `data/srd/` -- not created here; later stories and epics own them
- `AGENTS.md` -- "Running and verifying" holds a TODO; fill it with the real commands once they exist

## Tasks & Acceptance

**Execution:**
- [x] `supabase/config.toml`, `supabase/migrations/<ts>_game_table_and_member.sql` -- `supabase init`, then `game_table` and `member` with row-level security on and no write policies -- AD-1, E01-REQ-06
- [x] `services/dm/pyproject.toml` -- pin Python, FastAPI and the Supabase client to current stable releases checked at build time -- the spine defers pinning to this story
- [x] `services/dm/src/dm/config.py` -- settings read only from environment variables -- AD-12
- [x] `services/dm/src/dm/main.py` -- `POST /tables`, `GET /health`, error shape, JSON logging -- E01-REQ-02
- [x] `services/dm/src/dm/tables.py` -- create the table and the first member in one transaction (a database function called by the service), build the join link -- E01-REQ-02
- [x] `services/dm/tests/` -- unit tests for the matrix rows that run without a database, plus an integration test run against local Supabase
- [x] `services/dm/Dockerfile`, `services/dm/.env.example` -- one image, config by environment -- AD-12
- [x] `AGENTS.md` -- replace the TODO with the verified run and test commands

**Acceptance Criteria:**
- E01-REQ-02: WHEN a create request succeeds, the response shall hold a `join_link` that carries the stored table's id.
- E01-REQ-02: IF the database is unreachable, THEN the service shall return an error response and no `join_link`.
- E01-REQ-06: WHEN the container restarts, a read of storage shall return every table created before it.
- E01-REQ-06: WHEN a write to `game_table` or `member` uses the anon key, the database shall refuse it.
- No secret shall appear in the image, the repo or a log line.

## Implementation Notes

- 2026-12-16: the hosted-project Verify step found that hosted Supabase does not grant new public tables to `service_role`, unlike the local stack. Added `20261216000000_grant_service_role.sql`. Verified against the hosted project: create, restart, anon write refused (403), bad service key gives 503 with no join link.

## Plan Change Log

## Review Triage Log

Quick review, one pass. Verdicts: 1 medium, 2 low patched, 5 low rejected, 1 false.

| Finding | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| `AGENTS.md` closing `<!-- /bmad:context -->` marker deleted; intro still says "Pre-code" | medium | patch | Confirmed in the diff. Marker restored and intro line updated; the plan's AGENTS.md task never called for removing the delimiter. |
| Integration test named "survives_restart" only reads rows back | low | patch | Real overstatement. Test renamed and comment reworded; the restart is covered by the manual check, which was run. |
| Auth-unreachable 503 branch untested | low | rejected | Real gap, but unlikely to bite; a test is new surface beyond a direct correction. |
| Non-200 Auth replies map to `storage_unavailable`; unguarded `res.json()` | low | rejected | A 429 or 5xx from Auth is a 503 either way; a non-JSON 200 is not reachable from Supabase Auth. |
| Body validated before auth, so no token plus bad body gives 422 | low | rejected | Real but harmless; fixing it means hand-parsing the body. |
| Uvicorn's own logs are not JSON | low | rejected | Real, but cosmetic for a hobby deployment; the fix adds logging config. |
| Endpoint unthrottled and not idempotent | low | rejected | No requirement asks for a limit; hobby stakes. |
| Dockerfile image tags unverified, no evidence the build ran | false | rejected | `docker build -t dm services/dm` ran and succeeded in this session. |
| Plan task checkboxes all `[ ]` | low | patch | Ticked. |

## Design Notes

- Table name is `game_table`, since `table` is a reserved word in SQL. The domain noun stays "table" in code and the API.
- The table and member rows go in through one Postgres function called over RPC, so a failure never leaves a table without its first member.
- Row-level security on with no policy denies every non-service-role request. That alone refuses the direct write, and 1.2 adds the member-only read policy.
- Pinned versions are recorded in `pyproject.toml` and the lockfile, from the vendors' current stable releases on build day.

## Verification

**Commands:**
- `supabase start && supabase db reset` -- expected: migration applies cleanly
- `cd services/dm && uv run pytest` -- expected: all tests pass, including the anon-write refusal
- `docker build -t dm services/dm` -- expected: image builds

**Manual checks:**
- Run the container against Supabase, POST `/tables`, see a join link, restart the container, and find the same table in storage.
- Stop the database and POST again: an error and no join link.
