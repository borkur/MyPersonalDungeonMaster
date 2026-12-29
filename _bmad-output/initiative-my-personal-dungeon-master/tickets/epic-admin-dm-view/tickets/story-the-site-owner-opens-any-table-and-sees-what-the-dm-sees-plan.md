---
title: 'The site owner opens any table and sees what the DM sees'
type: feature
ticket: 'story-the-site-owner-opens-any-table-and-sees-what-the-dm-sees'
created: '2026-12-29'
status: built
baseline_revision: 'f5fed0b9e03335e97d4b0aea36614f0a4c3463fd'
route: full
route_source: auto
risk: medium
review: thorough
review_source: pinned
lenses_ran: [quick, security]
review_loop_iteration: 0
context: [_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md, _bmad-output/initiative-my-personal-dungeon-master/tickets/epic-admin-dm-view/epic-admin-dm-view.md, _bmad-output/initiative-my-personal-dungeon-master/deferred-work.md]
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E17-REQ-01, E17-REQ-02, E17-REQ-03, E17-REQ-04, E17-REQ-05, E17-REQ-06, E17-REQ-07, INV-5, INV-11, INV-12, OKR-1

**Problem:** The site owner cannot see a table from the DM's side; nothing shows the context the DM works from.

**Approach:** An `ADMIN_EMAILS` list gates read-only admin requests that list every table and show one table's DM context, plus an admin screen in the web app, shown to admins only. Whispers and side chat never appear.

## Boundaries & Constraints

**Always:** Admin means a signed-in, non-anonymous account with a confirmed email on `ADMIN_EMAILS` (case-insensitive; unset means nobody; fail closed), reusing `identify` as the creator allowlist does. Every admin request is a read; nothing is marked answered or claimed. The unanswered talk uses the same filter as the DM's reply input (member-authored, table scope, relevance kept or unset, not yet replied, open session) but changes nothing. Whisper and side-chat rows are never read. The admin data functions are `service_role` only with `search_path = public`; members and anon cannot call them.

**Never:** Any write through the view, admin roles per table, the decision log (story 2), changes to sign-in, the creator allowlist, or what the DM reads when it replies.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E17-REQ-01 | Admin list | `ADMIN_EMAILS` unset; or "A@x.com" and caller "a@X.com" | Nobody admin; then admin | — |
| E17-REQ-02 | Not admin | Member not listed; anonymous token; unconfirmed email; no token | 403 `forbidden` (401 with no or bad token); no body data | Fail closed |
| E17-REQ-03 | Table list | Admin, two tables, one with an open session | Both with name, creator, member count, session open flag | — |
| E17-REQ-04 | One table | Admin opens a table | Characters, NPC roster, unanswered kept talk, session state, spend and ceiling | 404 `not_found` for an unknown table |
| E17-REQ-05 | Whispers | A whisper and a side-chat question exist | Neither appears | — |
| E17-REQ-06 | Read only | Any write method on the admin paths | 405 or 404; nothing changes | — |
| E17-REQ-07 | Screen | Admin and non-admin member signed in | Link and screen for the admin only | — |

</frozen-after-approval>

## Code Map

- `services/dm/src/dm/config.py` -- `Settings`; `creator_allowlist` parsing is the pattern for `admin_emails` (comma-separated, case-insensitive).
- `services/dm/src/dm/main.py` -- `may_create(identity)` and `create_table` show the `identify` pattern and the 401/403 shapes; `create_app` takes `creator_allowlist`; limits/pricing sit beside it.
- `services/dm/src/dm/tables.py` -- `Identity`, `identify`, the `TableStore` Protocol and `SupabaseTableStore` (RPC pattern); `FakeStore` in `tests/test_tables_unit.py`.
- `supabase/migrations/` (latest `20261221000000_session_end_and_spend.sql`; `reply_context` in `20261220000000_dm_reply.sql` holds the talk filter) -- new migration for read-only admin functions.
- `apps/web/src/` -- `App.tsx` (screens by state), `api.ts`, `deps.ts` and their tests; `session.ts` holds the signed-in session.

## Tasks & Acceptance

**Execution:**
- [ ] `supabase/migrations/<next>_admin_view.sql` -- `admin_list_tables()` (name, creator display name, member count, open session id) and `admin_table_view(table)` (characters, NPC roster, unanswered kept table talk with the reply filter and its caps, session state, spend micros), read-only, `service_role` only, `security invoker`; whisper and side-chat tables are not read
- [ ] `services/dm/src/dm/config.py` -- optional `ADMIN_EMAILS`; `services/dm/.env.example`, `deploy/.env.example`, `deploy/deploy.sh` (pass it through like `CREATOR_ALLOWLIST`), `deploy/README.md`, `HOWTO.md`, `AGENTS.md` document it
- [ ] `services/dm/src/dm/tables.py`, `tests/test_tables_unit.py` -- Protocol, store methods, `FakeStore` twins
- [ ] `services/dm/src/dm/main.py` -- `GET /admin/tables` and `GET /admin/tables/{id}`, behind an `admin_only` check; the view includes the ceiling from `Limits`
- [ ] `services/dm/tests/` -- unit tests for the list parsing and the gate (unset, case, anonymous, unconfirmed, no token); integration tests on local Supabase including a whisper and a side-chat question that must not appear, and that the functions are closed to members and anon
- [ ] `apps/web/src/` -- admin link shown when the table-list request succeeds, an admin screen listing tables and showing the chosen table's view, deps and tests

**Acceptance Criteria:**
- E17-REQ-02: A request from any account not on the admin list returns no table data.
- E17-REQ-05: The response and the stored rows read for it hold no whisper or side-chat text.

## Implementation Notes

## Plan Change Log

## Review Triage Log

Thorough review (quick and adversarial security). Nothing high or medium; gate, whisper privacy, read-only and grants confirmed by inspection and tests.

| Verdict | Route | Finding and evidence |
|---|---|---|
| low | patch | A blank creator display name showed as "by ". Fixed: `nullif` in the SQL and `||` in the screen. |
| low | patch | The "closed to members and anon" test passed even if the migration were missing (404). Now first checks the function answers 200 to the service role. |
| low | defer | Email match uses `lower()`, not NFKC casefold (Kelvin sign); needs a confirmed mailbox, so not exploitable today; same as the creator allowlist. |
| low | defer | The Admin link probes the list on every home load; an admin downloads the whole unpaginated list; a cheap `GET /admin/me` and paging would fix both. |
| low | rejected | Extra unused fields in the response; a failed open leaves the previous table on screen. Harmless. |

## Design Notes

The web app learns whether the account is an admin from the table-list request succeeding, so there is no separate "am I admin" request; a 403 hides the link. The talk shown is what the next reply would read, computed without recording ids or touching the claim. The decision log arrives in story 2, so this screen shows context only. The owner sets `ADMIN_EMAILS` on the DM service and in `deploy/.env`.

## Verification

**Commands:**
- `cd services/dm && uv run pytest` -- expected: pass
- `cd apps/web && npm test && npm run build` -- expected: pass
- With local Supabase (set `supabase/.temp/rest-version` to v16.8 first, restore v17.1 after): `cd services/dm && uv run pytest` and `cd apps/web && npm test` -- expected: pass

**Manual checks (if no CLI):**
- Set `ADMIN_EMAILS` to your address, open the admin screen as that account and as a member, and whisper a secret.
