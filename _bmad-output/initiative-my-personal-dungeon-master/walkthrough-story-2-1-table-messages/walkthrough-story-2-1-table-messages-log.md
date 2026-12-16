# Review log: story 2.1 table messages and DM's turn

Target: commit cf2a817 (local)

## 1 — setup — start

Session: unavailable · Timestamp: 2026-12-16

- Action: created narrative and log for the walkthrough of commit cf2a817.
- Open: Realtime delivery under RLS is untested end to end (see deferred-work.md); the manual two-profile check is still to run.

## 2 — whole change — draw

Session: unavailable · Timestamp: 2026-12-16

- Action: drew a sequence diagram of one message from typing to another member's screen.
- Evidence: draw-message-flow.html in this folder.

## 3 — block 1 intent — second opinion

Session: unavailable · Timestamp: 2026-12-16

- Action: fresh subagent asked whether cf2a817 delivers the intent for real players.
- Result: binding rules hold. Two open findings: (a) subscribeTable has no status callback, so no re-read after a websocket drop/reconnect (apps/web/src/session.ts:106-123); (b) listMessages has no limit and PostgREST max_rows=1000 (supabase/config.toml:18), so message 1001+ never shows. Both open, not fixed.
- Open: decide whether to patch (a) and (b) now or defer; (b) overlaps the story's "paging comes later" assumption.

## 4 — block 1 intent — patch

Session: unavailable · Timestamp: 2026-12-16

- Action: patched both second-opinion findings in apps/web/src/session.ts.
- Result: fixed. (a) subscribeTable now calls onChange on each SUBSCRIBED status, so a reconnect re-reads. (b) listMessages reads the newest 1000 (order desc, limit 1000) and returns them oldest first, so history past PostgREST max_rows still shows the latest. Web tests 64 pass, build ok. Block 1 done per user.
- Evidence: session.ts subscribeTable/listMessages; session.test.ts.
- Open: story assumption "history loads every message" now means the newest 1000; real paging is still later. Realtime end-to-end still untested.

## 5 — block 2 broad strokes — drive

Session: unavailable · Timestamp: 2026-12-16

- Action: user drove the app in two browser profiles against local Supabase, DM service (8000) and web app (5173).
- Result: first run showed the old layout (stale PWA service worker on localhost:5173); after unregistering it, create, join, the table view, sending and live messages between two members work per the user. Steps 4 to 7 (reopen history, DM's turn notice, clearing it, empty-message error) not yet reported.
- Open: join screen does not show the table's name before joining (a non-member cannot read the table under RLS; needs a service endpoint; outside story 2.1). Local services still running; rest-version must be restored to v17.1 when stopped.

## 6 — block 2 broad strokes — done

Session: unavailable · Timestamp: 2026-12-16

- Result: user confirmed reopen history, DM's turn notice in both profiles, and the empty-message error work. Local services stopped, rest-version restored to v17.1. Block 2 accepted.

## 7 — block 3 database — test

Session: unavailable · Timestamp: 2026-12-16

- Action: reset local Supabase; ran the 10 integration tests; probed the database directly with psql.
- Result: 10 integration tests pass. Probes: one read policy (`message_table_scope_read`); `authenticated` has SELECT only, `service_role` full; `message` and `game_table` are in the Realtime publication; an unknown table raises DM403; a 2001-character body is rejected by the check; `start_dm_turn` sets the flag, a following `post_message` clears it and stores the message.
- Not tested: Realtime delivery under RLS as a rule (only seen working in the manual drive); an update with the flag already false firing no Realtime event.
- Evidence: services/dm/tests/test_integration.py. Supabase stopped, rest-version restored to v17.1.

## 8 — block 3 database — formal review

Session: unavailable · Timestamp: 2026-12-16

- Action: bmad-code-review of the migration (four lenses), triaged: 3 patch, 1 decision, 17 rejected.
- Result: fixed all three patches. Added integration tests for cross-table isolation (post, dm-turn, read, unknown table), 2000/2001 bounds as a real member, and the database refusing blank bodies; added `btrim(body) <> ''` to the check. Full suite: 49 pass with local Supabase. Decision: Realtime publication test deferred by the user, because the manual drive covered it (deferred-work.md).
- Evidence: plan `## Code Review`; services/dm/tests/test_integration.py; migration line 10. Supabase stopped, rest-version v17.1.

## 9 — block 3 database — done

Session: unavailable · Timestamp: 2026-12-16

- Result: user accepted block 3 after the test move and the formal review fixes (commit e45dc5e).

## 10 — block 4 DM service — test

Session: unavailable · Timestamp: 2026-12-16

- Action: ran the DM service against local Supabase and called both endpoints with curl as two anonymous users.
- Result: member post 201 (injection text stored verbatim, scope table); no token and bad token 401; non-member, unknown table and malformed id all 403 not_a_member; blank, 2001 characters and NUL all 422; dm-turn member 200, repeat 200, non-member 403. One row stored. The service log has the table id and scope but none of the message text.
- Not tested: storage outage giving 503 (covered by a unit test only). Services stopped, rest-version v17.1.

## 11 — block 4 DM service — second opinion

Session: unavailable · Timestamp: 2026-12-16

- Action: fresh subagent asked whether the endpoints' error handling and trust boundary are sound.
- Result: trust boundary sound (user id only from the verified token; same 403 for non-member, unknown and malformed ids; no message text in logs). Findings: (a) no rate limiting, and any junk bearer token costs one Auth call; pre-existing pattern on every endpoint, open and not fixed; (b) a non-JSON 200 from Auth would give a 500 without CORS headers (tables.py:168, `res.json()` in SupabaseTokenVerifier, pre-existing code); open, not fixed; (c) lone surrogate in the body: checked, pydantic already rejects it with 422, so not real.
- Open: whether to defer (a) and (b) to deferred-work.md.

## 12 — block 4 DM service — draw

Session: unavailable · Timestamp: 2026-12-16

- Action: drew the ordered checks a request to either endpoint passes and the error each failure returns.
- Evidence: draw-endpoint-checks.html in this folder.
- Result: user chose to defer both; added to deferred-work.md.
