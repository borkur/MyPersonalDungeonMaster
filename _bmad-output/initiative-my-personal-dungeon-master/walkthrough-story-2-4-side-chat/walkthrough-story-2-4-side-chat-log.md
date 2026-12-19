# Review log: story 2.4 side chat

Target: commits 291e155..4a19a5e

<!-- Append-only. See the log template. -->

## 1 — Intent — Draw

Session: unavailable · Timestamp: 2026-12-18T23:35:00+00:00

- Action: sequence diagram of the message flow (message, 201, background judge, marker or question, Realtime, answer).
- Result: user shown the diagram; background part marked as new.
- Evidence: [draw-message-flow.svg](draw-message-flow.svg); rendered as a private artifact.

## 1 — Intent / judge safety — Second opinion

Session: unavailable · Timestamp: 2026-12-18T23:40:00+00:00

- Action: fresh read-only subagent reviewed relevance.py, llm.py, `_judge_message`, answer endpoint, side_chat migration.
- Result: sound: verdict parsing, JSON-escaped input, whispers never judged, one-message input, no body in logs, double-processing and answer guards, grants. Findings, all open: (1) judge calls and endpoints share the ~40-thread pool, so a burst plus a slow API can starve the service (medium); (2) no per-member or per-table cap on calls (medium; AD-10 deferred, rate limiting already on the deferred list); (3) pending rows never swept after restart or commit failure (low, accepted earlier); (4) question text embeds the raw message in quotes, so a crafted message can look like a DM line (low); (5) message text can steer its own verdict (accepted; matters if kept talk later feeds DM context).
- Open: user decides which to fix or defer.

## 1 — judge safety — Decision

Session: unavailable · Timestamp: 2026-12-18T23:50:00+00:00

- Action: fixed finding 1 (judge calls shared the web server's thread pool): judging now runs in its own 4-worker pool (`JUDGE_WORKERS` in main.py); the background task only queues it. Findings 2-5 deferred to deferred-work.md.
- Result: unit test proves a burst of 8 blocked messages runs at most 4 judge calls and /health still answers. Tests wait for judging via `app.state.drain_judging` and tests/judging.py. Service 116 passed, 2 skipped (integration run twice from a fresh reset).
- Open: the fix is uncommitted until the user says so.

## 2 — Broad strokes — Test

Session: unavailable · Timestamp: 2026-12-19T09:00:00+00:00

- Action: ran tests/test_relevance_live.py three times against the real API with the pool change in place; ran the unit suite.
- Result: live 2 passed x3 (16 examples across the three verdicts, plus the injection check); unit 86 passed, 32 skipped (integration skips without Supabase).
- Unverified: the manual drive was not repeated after the pool change; the hosted deploy has the pre-pool code.

## 3 — Database — Second opinion

Session: unavailable · Timestamp: 2026-12-19T09:20:00+00:00

- Action: fresh read-only subagent reviewed 20261218000000_side_chat.sql against the earlier migrations.
- Result: no blocking findings. Sound: RLS reads, no browser writes, whispers carry null relevance, Realtime filtering, service-role-only grants with no overloads, post_message body unchanged apart from the marker, locking and unique(message_id) races, no leave-table path. Open, all low: (1) p_relevant null raises raw 23514, not a DM code; (2) side_chat_question.body has no length cap or null guard in the function (caller builds it, at most about 2100 chars); (3) pending and asked never expire (already deferred); (4) rows from before the migration have null relevance, so a later story that reads the marker must treat null as old/kept.
- Open: user decides; a fix needs a new migration because the current one is applied on the hosted database.

## 3 — Database — Decision

Session: unavailable · Timestamp: 2026-12-19T09:30:00+00:00

- Action: added second-opinion findings 4 (null marker on old rows), and notes on 1 and 2, to deferred-work.md as one entry.
- Result: deferred; no migration change.

## 4 — The judge — Formal review (thorough, 4 lenses)

Session: unavailable · Timestamp: 2026-12-19T10:30:00+00:00

- Action: bmad-code-review on llm.py, relevance.py and their tests; I verified each claim, then applied the patches before the user chose (process slip, flagged to the user; changes uncommitted).
- Result: high: adapter sent `thinking: disabled`, rejected by sonnet-5-5, opus-5-5, fable-5-2 (only haiku accepted); fixed by sending no thinking setting and max_tokens 512, verified live on all four ids. medium: production wiring untested (test added). low: empty-reply cause, vacuous injection test, sleep-based pool test, unasserted invalid_reply label (all patched). Many rejected; reasons in the plan's Code Review section.
- Evidence: plan file `## Code Review`; service 89 passed, 32 skipped; live test passed 3 times; four-model live check. Observation: sonnet-5-5 returned invalid_reply once on an Icelandic message (fails safe to unsure).
- Open: user to accept or revert the uncommitted patches, and commit.

## 5 — DM service — Test

Session: unavailable · Timestamp: 2026-12-19T11:15:00+00:00

- Action: full service suite against a fresh local Supabase reset, after 47ce3b4 (pool, adapter without thinking).
- Result: 119 passed, 2 skipped (the live model tests, no key in this run's env); the 51 message, whisper, side-chat and answer tests passed on their own too. Supabase stopped, rest-version v17.1.

## 7 — Wrap-up

Session: unavailable · Timestamp: 2026-12-19T12:00:00+00:00

- Action: all 7 blocks gone through; user asked to wrap up.
- Result: accepted. Changes made during the review are in 4a19a5e, e8f781c, ff66ba7 and 47ce3b4 (pushed up to 47ce3b4); the walkthrough files are uncommitted.
- Open: nothing new. Deferred items are in deferred-work.md. Redeploy done by the user after 47ce3b4.
