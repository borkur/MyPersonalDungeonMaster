---
title: 'Only allowlisted emails can create a table'
type: feature
ticket: 'story-only-allowlisted-emails-can-create-a-table'
created: '2026-12-29'
status: built
baseline_revision: '6abb610f01ba8743e328257b14fff8cf90a15515'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: [_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md, _bmad-output/initiative-my-personal-dungeon-master/tickets/epic-accounts/epic-accounts.md]
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E16-REQ-10, E16-REQ-11, E16-REQ-12, E16-REQ-13, E16-REQ-14, INV-11, OKR-1

**Problem:** Any signed-in account can create a table, so anyone who can get an email link can start spending model tokens.

**Approach:** The DM service reads a creator allowlist from configuration and lets only a listed, auth-confirmed email create a table; the web app tells everyone else that creating a table is by invitation.

## Boundaries & Constraints

**Always:** INV-11 — the DM service serves a table or model call only to a signed-in, non-anonymous account (the anonymous refusal from story 16.1 stays). The allowlist is one environment variable of comma-separated emails, read at start, compared ignoring case. An empty or unset list lets no one create a table. Keep the current token verification method.

**Never:** A screen to edit the allowlist, invitations sent by the app, per-member spend limits; any change to joining, the join link controls, or any endpoint other than create-table; the admin list (epic-admin-dm-view).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E16-REQ-10 | Unlisted email | Signed in, email not on the list | 403 `forbidden`, no table, no member | — |
| E16-REQ-10, E16-REQ-11 | Listed, other case | Email `Me@X.com`, list `me@x.com` | Table created | — |
| E16-REQ-12 | Fail closed | List empty, then unset | 403 for every caller | — |
| E16-REQ-13 | Unconfirmed email | Auth reply has no confirmed email | 403, no table | — |
| E16-REQ-14 | Notice | Create refused as forbidden | Web app shows "Creating a table is by invitation." | No table shown |
| E16-REQ-14 | Join unaffected | Unlisted account opens a valid join link | Joins as a member | — |

</frozen-after-approval>

## Code Map

- `services/dm/src/dm/config.py` -- `Settings.from_env`: add optional `creator_allowlist` (tuple of lowercased emails) from `CREATOR_ALLOWLIST`; unset or empty is valid and means no one.
- `services/dm/src/dm/tables.py` -- `TokenVerifier` Protocol (l.~117) and `SupabaseTokenVerifier.verify` (l.~340) return only the user id; the auth reply also has `email` and `email_confirmed_at`. Add an `identify` method returning id, email and confirmed flag; keep `verify` for every other endpoint.
- `services/dm/src/dm/main.py` -- `create_table` (l.~204) calls `verifier.verify` then `store.create_table`; check the allowlist between them. `error_response(status, code, message)` for the 403.
- `services/dm/tests/test_tables_unit.py` -- `FakeVerifier` (l.28) and `OtherVerifier`; extend for `identify`. `tests/test_integration.py` -- admin-created password users from story 16.1; creation helper needs a listed email.
- `apps/web/src/App.tsx` -- `errorMessage` (l.5) maps `ApiError` codes to text; `CreateScreen` (l.~334) shows it. `api.ts` -- `ApiError` carries `code`.
- `services/dm/.env.example`, `deploy/.env.example`, `deploy/deploy.sh` (l.85 `--set-env-vars`), `deploy/README.md` -- carry the new variable.

## Tasks & Acceptance

**Execution:**
- [ ] `services/dm/src/dm/config.py` -- read `CREATOR_ALLOWLIST` into a lowercased tuple, optional -- the list is configuration
- [ ] `services/dm/src/dm/tables.py`, `main.py` -- `identify` plus the allowlist check in `create_table`, using a confirmed email only; 403 `forbidden` before any write -- INV-11 and E16-REQ-10 to 13
- [ ] `services/dm/tests/` -- unit tests for the matrix rows (case, empty, unset, unconfirmed, no table written); integration tests for unlisted refused, listed in another case created, unlisted join works
- [ ] `apps/web/src/App.tsx` (+ test) -- map code `forbidden` to the invitation notice on create -- E16-REQ-14
- [ ] `services/dm/.env.example`, `deploy/.env.example`, `deploy/deploy.sh`, `deploy/README.md` -- add `CREATOR_ALLOWLIST` (optional in the script, with a warning when empty since no one can then create) and the hosted step plus the Verify

**Acceptance Criteria:**
- E16-REQ-10: IF the caller's email is not on the allowlist, THEN the DM service shall create no table and no member and return `forbidden`.
- E16-REQ-12: IF `CREATOR_ALLOWLIST` is empty or unset, THEN the DM service shall start normally and refuse every create.

## Implementation Notes

## Plan Change Log

## Review Triage Log

Quick review, one pass.

| Verdict | Route | Finding and evidence |
|---|---|---|
| medium | patch | The real-verifier branch for a confirmed timestamp with a missing or empty email had no test. Added one. |
| low | rejected | `create_app` takes the settings list only when it builds its own store and verifier: production does, and an injected set fails closed. |
| low | rejected | The integration test counts all `game_table` rows: tests run in order against a freshly reset database. |
| low | rejected | The shared `LISTED` set in the integration tests: no other caller depends on it. |
| low | rejected | A dead call in `test_a_bad_token_still_gets_401_on_create`: harmless. |
| low | rejected | The `^|^` separator in `deploy.sh` would split a value containing `|`: none of the existing values has one; the syntax matches gcloud's documented form but the real deploy has not run. |

## Design Notes

`verify` stays as is so no other endpoint changes; only create-table needs the email. A reply whose `email_confirmed_at` is null or missing counts as unconfirmed (fail closed). The service starts with an empty list so local development and the 16.1 tests still run; the deploy script warns instead of stopping.

## Verification

**Commands:**
- `cd services/dm && uv run pytest` -- expected: pass (integration skips without env)
- `cd apps/web && npm test && npm run build` -- expected: pass
- With local Supabase: `cd services/dm && uv run pytest` -- expected: integration tests pass

**Manual checks (if no CLI):**
- A person sets `CREATOR_ALLOWLIST` on the Cloud Run `dm` service and redeploys, then runs the story's Verify on the deployed URL.
