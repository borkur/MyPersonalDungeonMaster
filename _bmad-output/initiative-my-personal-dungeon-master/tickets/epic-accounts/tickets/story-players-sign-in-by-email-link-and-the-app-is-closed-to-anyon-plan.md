---
title: 'Players sign in by email link and the app is closed to anyone else'
type: feature
ticket: 'story-players-sign-in-by-email-link-and-the-app-is-closed-to-anyon'
created: '2026-12-19'
status: built
baseline_revision: 'a146a9fa8da1579c4e4f797feb58921f3a0f7497'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: [_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md, _bmad-output/initiative-my-personal-dungeon-master/tickets/epic-accounts/epic-accounts.md]
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E16-REQ-01, E16-REQ-02, E16-REQ-03, E16-REQ-04, E16-REQ-05, E16-REQ-06, E16-REQ-07, E16-REQ-08, E16-REQ-09, INV-11, OKR-1

**Problem:** Anyone with the URL signs in anonymously, creates a table and spends model tokens.

**Approach:** The web app signs in only by email link and never signs in anonymously; the DM service refuses any token of an anonymous user on every endpoint but health; local and hosted auth config disable anonymous sign-in.

## Boundaries & Constraints

**Always:** INV-11 — the DM service serves a table or model call only to a signed-in, non-anonymous account. Access rules and Realtime keep keying on membership (AD-8). Keep the current token verification method (call the auth service's user endpoint).

**Never:** The creator allowlist (story 16.2); passwords or other providers; sign out; migrating anonymous members; rate limits; policy or migration changes.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E16-REQ-01 | Signed out | No session | Sign-in screen only, no table data, no anonymous request | — |
| E16-REQ-02 | Request link | Valid email submitted | Link requested; "check your email" notice | Request failure shows an alert and keeps the form |
| E16-REQ-03, E16-REQ-04 | Open link | Valid link; same email on a second profile | Signed in; same user id both times | — |
| E16-REQ-05 | Bad link | Expired or used link (error in URL) | Error shown with the form for a new link | — |
| E16-REQ-06 | Join signed out | `/join/<token>` with no session | Sign-in first; link returns to `/join/<token>` and shows that join screen | — |
| E16-REQ-07 | Reopen | Stored session | Still signed in, no sign-in screen | — |
| E16-REQ-08 | Anonymous sign-in | Against local or hosted project | Refused | Hosted: a person sets it (README) |
| E16-REQ-09 | Anonymous token | Any endpoint but health | 401, nothing stored, no model call | — |

</frozen-after-approval>

## Code Map

- `apps/web/src/session.ts` -- `fetchAccessToken` calls `signInAnonymously` (the only one); `getUserId` depends on it; `findMyTable` is already session-only. Client uses default auth options (persistSession, detectSessionInUrl on): keep.
- `apps/web/src/deps.ts` -- `Deps.ensureSession`, `liveDeps`; every call awaits `getAccessToken`.
- `apps/web/src/App.tsx` -- `App({deps,path})` matches `/join/<token>` (l.~478); `JoinScreen` calls `ensureSession`; `RootScreen`; `role="alert"` and `errorMessage` pattern, plain markup, no CSS.
- `apps/web/src/session.test.ts`, `App.test.tsx` (`makeDeps`) -- mock supabase auth; rewrite and extend.
- `apps/web/src/realtime.test.ts` -- uses `signInAnonymously` (l.25, 127, 195); needs non-anonymous users.
- `services/dm/src/dm/tables.py` -- `SupabaseTokenVerifier.verify` (l.~340) returns only `id`; `AuthError`.
- `services/dm/src/dm/main.py` -- every endpoint except `/health` calls `verifier.verify`.
- `services/dm/tests/test_tables_unit.py` (`FakeVerifier`, l.683 builds the real verifier), `tests/test_integration.py` (`anonymous_token()` used ~40 times).
- `supabase/config.toml` -- `enable_anonymous_sign_ins` (l.179), `site_url`, `additional_redirect_urls` (https typo, l.164), `[auth.rate_limit] email_sent=2`; mail catcher at http://127.0.0.1:54324.
- `deploy/README.md` -- step 2 enables anonymous sign-ins; replace.

## Tasks & Acceptance

**Execution:**
- [ ] `services/dm/src/dm/tables.py` -- `verify` raises `AuthError` when the user response has `is_anonymous` true -- one choke point covers every endpoint; keep return type `str` (16.2 widens it)
- [ ] `services/dm/tests/test_tables_unit.py` -- real verifier test with a stubbed user endpoint: anonymous refused, normal user accepted; per-endpoint refusal test with a verifier that raises `AuthError`
- [ ] `services/dm/tests/test_integration.py` -- replace `anonymous_token()` with an admin-created confirmed user plus password sign-in; add anonymous-refused-per-endpoint and anonymous-signup-refused cases
- [ ] `supabase/config.toml` -- anonymous off; `site_url` and redirect URLs allow `http://localhost:5173` and `/join/*`; raise `email_sent` for local testing
- [ ] `apps/web/src/session.ts` -- remove anonymous sign-in; `getAccessToken` throws when no session; add `getSession`, `requestSignInLink(email, redirectTo)`, `onAuthChange`
- [ ] `apps/web/src/deps.ts`, `App.tsx` -- add the new Deps members; gate the app on a session: sign-in screen (email form, sent notice, alert on failure), read an `error` in the URL hash as the bad-link case, redirect target is the current path so a join link returns to its join screen; drop `ensureSession` anonymous use
- [ ] `apps/web/src/session.test.ts`, `App.test.tsx`, `realtime.test.ts` -- cover the matrix; realtime uses password users from the admin API
- [ ] `deploy/README.md` -- replace step 2: email provider on, anonymous off, Site URL and redirect URLs for the Cloud Run web address, mail sender if the built-in is too limited (check current Supabase docs); add the manual Verify

**Acceptance Criteria:**
- E16-REQ-01: WHILE no session exists, the web app shall make no request to the DM service or table data and no anonymous sign-in call.
- E16-REQ-09: IF a token belongs to an anonymous user, THEN the DM service shall return 401 on every endpoint except health.

## Implementation Notes

## Plan Change Log

## Review Triage Log

Quick review, one pass.

| Verdict | Route | Finding and evidence |
|---|---|---|
| medium | patch | A leftover anonymous browser session passed the gate and got stuck on 401s. Fixed: `getSession` treats `is_anonymous` as signed out, with a test. |
| low | rejected | No test compares user ids across profiles (E16-REQ-04): needs a real mailbox; covered by the manual Verify. |
| low | rejected | Any URL-hash error shows the "expired or used" text: unlikely in use, fix adds branches. |
| low | rejected | E16-REQ-01 test does not assert `requestSignInLink` is unused on load: the form only calls it on submit. |
| low | rejected | The per-endpoint anonymous integration test rewrites the user reply: no real anonymous token can be minted once the provider is off; unit tests cover the verifier. |
| false | rejected | `tables.py` verify and `config.toml` raise no bug. |

## Design Notes

Keep the default implicit flow: the link works on a different device or browser than the request, and the session lands in the URL hash. `emailRedirectTo = location.origin + location.pathname`, so `/join/<token>` survives the round trip. The hosted dashboard steps are a person's (hitl); the builder only documents them.

## Verification

**Commands:**
- `cd services/dm && uv run pytest` -- expected: pass (integration skips without env)
- `cd apps/web && npm test && npm run build` -- expected: pass
- With `supabase start` and its env: `cd services/dm && uv run pytest` and `cd apps/web && npm test` -- expected: integration and realtime tests pass

**Manual checks (if no CLI):**
- Locally read the link in the mail catcher at http://127.0.0.1:54324, sign in, then open a join link in a second profile and land on the join screen. On the deployed URL run the story's Verify, including the old anonymous profile being refused.
