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
