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
