---
title: 'An installable app shows a returning member their table'
type: feature
ticket: '3'
created: '2026-12-16'
status: built
baseline_revision: '2eb7493ae71342bdba913b5f5afa38a77e13a693'
route: full
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E01-REQ-01, E01-REQ-07, OKR-1

**Problem:** The web app cannot be installed, and a member who reopens it at the root sees the create screen instead of their table.

**Approach:** Add a Vite PWA plugin (manifest, service worker, placeholder icons). At `/`, look up the member's table through the anon-key client under their stored session and show it. Add a container image that serves the built site.

## Boundaries & Constraints

**Always:** AD-1 (the web app holds only the anon key and writes no game table). AD-8 (reuse the stored anonymous session; the lookup never signs in a new user). The lookup is read-only and relies on the existing row-level read policies. One table per member in v1.

**Never:** Hosting, HTTPS and Cloud Run (story 1.5). Restoring on a new device or after clearing browser data. Offline play or cached game data. Several tables per member. Any change to the DM service or the migrations. Any change to the join screen's behavior.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E01-REQ-01 | Manifest | Production build | Manifest with name, icons (192 and 512) and standalone display in the output | Build check |
| E01-REQ-01 | Service worker | Built app on localhost | Service worker registers, browser reports installable | Browser check |
| E01-REQ-01 | Web image | `docker build` and run | Built site served on the configured port, `/join/<id>` falls back to the app | Local request |
| E01-REQ-07 | Restore | Session is a member of "Dragon's Rest" | Table name and every member's display name shown | No error expected |
| E01-REQ-07 | No table | No session, or a session with no membership | Create-table screen shown | No error expected |
| E01-REQ-07 | Lookup failure | Lookup or members read fails | Error with a retry control | Retry repeats the lookup |
| E01-REQ-07 | Same session | A stored session exists | No new anonymous sign-in | n/a |

</frozen-after-approval>

## Code Map

- `apps/web/src/session.ts` -- `getSession` is read in `fetchAccessToken`; add `findMyTable()`: read the stored session without signing in (none: return null), then `from('member').select('game_table_id, game_table(id, name)').eq('user_id', session.user.id)`. Reuse `listMembers`.
- `apps/web/src/deps.ts` -- `Deps` interface and `liveDeps`; add `findMyTable`.
- `apps/web/src/App.tsx` -- `App` picks `JoinScreen` or `CreateScreen` by path; add a root screen that looks up the table, then shows `TableScreen` or `CreateScreen`. Keep `JoinPanel`, `JoinScreen`, `errorMessage` and `validName` unchanged.
- `apps/web/src/App.test.tsx`, `session.test.ts`, `deps.test.ts` -- `makeDeps` gets `findMyTable` resolving null; root tests now await the create form.
- `apps/web/vite.config.ts`, `package.json` -- add `vite-plugin-pwa` (pinned); manifest and service worker config.
- `apps/web/public/` -- new; two placeholder PNG icons (192, 512).
- `apps/web/Dockerfile`, `apps/web/nginx.conf`, `apps/web/.dockerignore` -- new; build stage then nginx with an SPA fallback.
- `apps/web/.env.example`, `AGENTS.md` -- note image build args and the preview command.

## Tasks & Acceptance

**Execution:**
- [x] `apps/web/src/session.ts`, `deps.ts` -- add `findMyTable` (no session returns null, never signs in) -- E01-REQ-07
- [x] `apps/web/src/App.tsx` -- root screen: loading, restored table (name, members), create screen, error with retry -- E01-REQ-07
- [x] `apps/web/src/*.test.*` -- tests for restore, no table, lookup failure, retry, same session; update existing root tests -- E01-REQ-07
- [x] `apps/web/vite.config.ts`, `package.json`, `public/` -- PWA plugin, manifest (name, standalone, 192 and 512 icons), service worker -- E01-REQ-01
- [x] `apps/web/Dockerfile`, `nginx.conf`, `.dockerignore` -- one image serving the built site, `VITE_*` as build args, SPA fallback -- E01-REQ-01
- [x] `AGENTS.md`, `.env.example` -- document build, preview and image commands -- housekeeping

**Acceptance Criteria:**
- E01-REQ-07: WHEN no session is stored, the web app shall make no anonymous sign-in during the lookup.
- E01-REQ-07: The web app shall hold no service-role key and issue no write to a game table.
- E01-REQ-01: WHEN the production build runs, the output shall contain a manifest and a service worker.

## Implementation Notes

- 2026-12-16: `npm test` 40 passed; `npm run build` emits `manifest.webmanifest`, `sw.js`, `registerSW.js` and both icons (192 and 512, verified with `file`). The image built and served `/`, `/join/abc`, `/manifest.webmanifest` and `/sw.js` locally. The Chrome install offer and the two-profile reopen check were not run.
- `vite-plugin-pwa` 2.0.0 with `workbox-build` and `workbox-window` 7.4.1, all pinned. The service worker precaches the app shell only; no runtime caching.
- The image bakes `VITE_*` in at build time, so a change needs a rebuild.

## Plan Change Log

## Review Triage Log

Quick review, one pass. 1 patched, 7 rejected.

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| `findMyTable` takes the first row with no order; a second joined table makes `/` unstable | medium | patch | One session can join a second table by link (unique only on table and user). Added `.order('created_at', ascending)` and a test assertion. |
| Session read error leaves the member on the error screen | maybe-false | rejected (low) | supabase-js drops a session whose refresh fails permanently, so Retry reads null and shows the create screen. Within the matrix (error with retry). |
| `ensureSession not called` assertion cannot fail | low | rejected | Weak by itself; the real guard is the `session.test.ts` no-session and stored-session cases with `signInAnonymously` mocked. |
| No App-level test of create after restore reusing the session | low | rejected | Covered at the session layer; no behavior at risk. |
| PNG icon sizes unverified | false | rejected | `file` reports 192 x 192 and 512 x 512. |
| Image builds with empty `VITE_*` args | low | rejected, noted for story 1.5 | Plan asks only for build args; the hosting story does the real build. Noted on story 1.5. |
| `workbox-*.js` and `registerSW.js` lack no-cache | low | rejected | Workbox file is content-hashed; `sw.js` and `index.html` are no-cache. |
| Pinned versions unverified, lockfile omitted from diff | false | rejected | `package-lock.json` pins them (3 matches); install, tests and build ran. |

## Design Notes

Lookup shape, as one read: `member` rows for `user_id = session.user.id`, embedding `game_table(id, name)` (the foreign key exists). Row-level security already limits both tables to the member's own. Take the first row; v1 has one table per member. Then `listMembers(id)` for the display names.

## Verification

**Commands:**
- `cd apps/web && npm test` -- expected: all tests pass
- `cd apps/web && npm run build` -- expected: succeeds; `dist/` holds `manifest.webmanifest` and a service worker file
- `docker build -t web apps/web` and run it on a local port -- expected: site served, `/join/<id>` returns the app

**Manual checks (if no CLI):**
- Run local Supabase, the DM service and `npm run build && npm run preview`; create a table, close and reopen the tab at `/`, see the same table and members and no new member; open a fresh profile and see the create screen; see Chrome offer install.
