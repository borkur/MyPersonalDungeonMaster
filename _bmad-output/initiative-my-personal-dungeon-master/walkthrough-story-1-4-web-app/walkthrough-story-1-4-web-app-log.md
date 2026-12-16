# Review log: story 1.4 web app

Target: commits 95e3abf..b53e9f0 on main

## 1 — setup — narrative written

Session: unavailable · Timestamp: 2026-12-16

- Action: wrote narrative with 7 blocks; no blocks accepted yet
- Evidence: walkthrough-story-1-4-web-app.md

## 2 — block 1 — draw

Session: unavailable · Timestamp: 2026-12-16

- Action: drew create/join sequence diagram
- Result: shown as private artifact; source in sequence-create-and-join.html
- Evidence: walkthrough-story-1-4-web-app/sequence-create-and-join.html

## 3 — block 1 — second opinion

Session: unavailable · Timestamp: 2026-12-16

- Action: fresh subagent read diff 95e3abf..b53e9f0 against intent, AD-1, AD-8 (read only, nothing run)
- Result: intent met, no rule broken. Minor, accepted as-is: creator shows as (unnamed) until naming; members list fetched once, no refresh. CORS needs localhost vs 127.0.0.1 to match PUBLIC_BASE_URL.
- Open: manual two-profile check still unrun (Docker off)

## 4 — block 1 — accepted

Session: unavailable · Timestamp: 2026-12-16

- Result: user marked block 1 done

## 5 — block 2 — drive

Session: unavailable · Timestamp: 2026-12-16

- Action: user drove the app against local Supabase, DM service, Vite dev server
- Result: create, link, join, two-profile members list, invalid link all worked as expected. Closes the open manual check.
- Open: block 2 not yet accepted

## 6 — block 2 — accepted

Session: unavailable · Timestamp: 2026-12-16

- Result: user marked block 2 done

## 7 — block 3 — formal review

Session: unavailable · Timestamp: 2026-12-16

- Action: bmad-code-review of api.ts, session.ts, deps.ts (4 lenses)
- Result: 2 patches applied: tests for api/session/deps (16 new tests, 23 total pass), session read error no longer creates a new anonymous user. 17 rejected. Findings in the plan Code Review section.
- Open: block 3 not yet accepted; changes uncommitted

## 8 — block 3 — accepted

Session: unavailable · Timestamp: 2026-12-16

- Result: review patches committed (not pushed); user marked block 3 done

## 9 — block 4 — draw

Session: unavailable · Timestamp: 2026-12-16

- Action: drew JoinPanel state diagram (state-join-panel.html); user gave standing permission to draw without asking

## 10 — block 4 — second opinion

Session: unavailable · Timestamp: 2026-12-16

- Action: fresh subagent read App.tsx against requirements
- Result: requirements met on happy and failure paths. Open: (1) JoinPanel has no key, so a second create on the same screen keeps the old name and members list (App.tsx:112, verified by reading); (2) join ok but members read fails shows error, rejoin is idempotent (already triaged low, story 2 upsert); (3) invalid link stays disabled until reload, matches intent; (4) UTF-16 length, already rejected low.
- Open: user decides whether to fix (1) with key={created.table_id}

## 11 — block 4 — fixed and accepted

Session: unavailable · Timestamp: 2026-12-16

- Result: fixed stale JoinPanel after second create with key={created.table_id}; new test fails without the fix, passes with it (24 tests). Other second-opinion items accepted as-is. User marked block 4 done. Uncommitted.

## 12. Block 5 (CORS): second opinion and origin normalisation

Session: unavailable · Timestamp: 2026-12-16

- Result: second opinion found the CORS config correct and minimal. User asked for origin normalisation now: added `web_origin()` (scheme://host[:port], lowercased, default ports dropped; relative URL raises). Committed in 1a2bad0 and pushed. Separate `CORS_ORIGINS` setting and a 500-response CORS test deferred to hosting. User marked block 5 done.

## 13. Block 6 (tests): second opinion and four added tests

Session: unavailable · Timestamp: 2026-12-16

- Result: second opinion found gaps: session gating, name bounds, Join disabled after invalid link, real POST carrying the CORS header. Added 7 web test cases and 1 Python test (web 31 passed, Python 19 passed 6 skipped). Mutation check: removing the session gate fails 2 tests; widening the create bound fails 1. Remaining gaps accepted: joinTable Authorization assertion, listMembers rejecting after a successful join, deps wiring tests. User marked block 6 done.

## 14. Block 7 (periphery) done; walkthrough complete

Session: unavailable · Timestamp: 2026-12-16

- Result: periphery accepted. Pushed a6dfc36 to main. Local `.env` files (demo keys, gitignored) left in place.
