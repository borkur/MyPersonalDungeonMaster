# Walkthrough: story 1.4, players create and join tables in the web app

Target: commits `95e3abf..b53e9f0` on `main` (pushed). Current block: 7.

- [x] **1. Intent**
- [x] **2. Broad strokes**
- [x] **3. Slice: the web app talks to the DM service and Supabase**
- [x] **4. Slice: the two screens**
- [x] **5. Slice: CORS on the DM service**
- [x] **6. Slice: tests**
- [ ] **7. Periphery** — current

## 1. Intent

A player creates a table in the web app and shares the join link. Others open the link, enter a display name and see who is at the table. This is the first web screen; it runs locally against the DM service and local Supabase.

Source: the refined story, [story file](../tickets/epic-table-app/tickets/story-players-create-and-join-tables-in-the-web-app.md), Description. It exists now because story 1 built no web app, so story 2's join could only be checked with API calls.

## 2. Broad strokes

- [`apps/web/src/main.tsx`](../../../apps/web/src/main.tsx): mounts `App` with the live dependencies.
- [`apps/web/src/App.tsx`](../../../apps/web/src/App.tsx): picks the create screen or the join screen from the URL path.
- [`apps/web/src/deps.ts`](../../../apps/web/src/deps.ts): the four operations the screens use, wired to the real service and Supabase.
- [`apps/web/src/session.ts`](../../../apps/web/src/session.ts): anonymous sign-in and the members read.
- [`services/dm/src/dm/main.py`](../../../services/dm/src/dm/main.py): the one service change, CORS for the web origin.

## 3. Slice: the web app talks to the DM service and Supabase

Writes go to the DM service with the player's bearer token; reads go straight to Supabase under that same token, so row-level security limits the members list. Errors from the service keep their code, and a failed request is a separate network error.

- [`api.ts`](../../../apps/web/src/api.ts): `request`, `createTable`, `joinTable`, `ApiError`, `NetworkError`.
- [`session.ts`](../../../apps/web/src/session.ts): `getAccessToken` reuses a session or signs in anonymously, with one shared in-flight call; `listMembers`.
- [`deps.ts`](../../../apps/web/src/deps.ts): the `Deps` interface, which is what tests replace.

## 4. Slice: the two screens

`App` matches `/join/<id>`; anything else is the create screen. After creating, the create screen shows the link and reuses the join form, so the creator sets a name the same way others do.

- [`App.tsx`](../../../apps/web/src/App.tsx): `CreateScreen`, `JoinScreen`, `JoinPanel` (name check, join, members list, invalid-link state), `validName`.

## 5. Slice: CORS on the DM service

The browser app runs on a different origin, so the service now answers preflights, for the one origin in `PUBLIC_BASE_URL` only.

- [`main.py`](../../../services/dm/src/dm/main.py): `CORSMiddleware` added in `create_app`.

## 6. Slice: tests

- [`App.test.tsx`](../../../apps/web/src/App.test.tsx): seven component tests with a stubbed `Deps`, one per row of the plan's edge-case matrix.
- [`test_tables_unit.py`](../../../services/dm/tests/test_tables_unit.py): a CORS preflight allowed for the web origin and refused for another.

## 7. Periphery

- [`apps/web/package.json`](../../../apps/web/package.json) and lockfile: dependencies, `test`, `build`, `dev` scripts.
- [`apps/web/.env.example`](../../../apps/web/.env.example): the three `VITE_` settings.
- [`AGENTS.md`](../../../AGENTS.md): web install, test, build and run commands.
- [`.gitignore`](../../../.gitignore): `node_modules`, build output, `*.tsbuildinfo`.
- [Plan](../tickets/epic-table-app/tickets/story-players-create-and-join-tables-in-the-web-app-plan.md): built, with the review triage log.
