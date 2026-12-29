---
title: 'The view shows a log of every model decision'
type: feature
ticket: 'story-the-view-shows-a-log-of-every-model-decision'
created: '2026-12-29'
status: built
baseline_revision: 'addf6bf735cab41d1c5e524a26bdfe22e7f342e0'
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

**Traces:** E17-REQ-08, E17-REQ-09, E17-REQ-10, E17-REQ-11, E17-REQ-12, E17-REQ-13, E17-REQ-14, E17-REQ-15, E17-REQ-16, INV-5, INV-12, OKR-1

**Problem:** The admin view shows the DM's context but not what the DM and the model decided, so the site owner cannot tell why the DM did something without server logs.

**Approach:** The DM service stores one admin-only entry for every model call and every ceiling or cap stop, with its input, output, model, tokens, cost and outcome, and the admin view shows them newest first, relevance verdicts included.

## Boundaries & Constraints

**Always:** Recording is best effort: a failed write logs an error label and never changes a reply, verdict, spend or notice. The stored input is exactly what the model received for the dynamic part of the call (the user prompt: table talk, characters, roster, or the judged message), which holds no whisper. The static system prompt is not stored. Input and output are each cut to 30,000 characters and the entry marked cut. A failed call or invalid output stores the error label and no output. A ceiling or cap stop stores an entry naming the cause, with no input or output. The log table has row-level security on and no policy, no grant to `anon` or `authenticated`, and is not in the realtime publication; only the service role writes and reads it. Entries are deleted with their table. Logs hold labels and counts only, never entry text.

**Never:** Replay, editing, search, export, expiry jobs, a log for players, any change to replies, verdicts, spend or the notices from stories 3.1 to 3.3.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E17-REQ-08 | Calls | Scripted opening scene, reply and judgment with known tokens | One entry each: kind, model and tier, input, output, tokens, cost, outcome, time | — |
| E17-REQ-09 | Failed call | A call raises; another returns invalid output | Entry names the error, output empty | — |
| E17-REQ-10 | Stops | Ceiling reached; cap 1 and a needed retry; judge at the ceiling | Entry naming `spend_ceiling` or `call_cap`, no call made | — |
| E17-REQ-11 | Bounds | A 40,000-character output | First 30,000 stored, entry marked cut | — |
| E17-REQ-12 | Storage | A member reads the log by REST and the live feed | Nothing returned | — |
| E17-REQ-13 | Whispers | A whisper exists, a reply runs | No entry holds the whisper | — |
| E17-REQ-14 | Retention | A table is deleted | Its entries are gone | — |
| E17-REQ-15 | Shown | Admin opens a table with mixed entries | Newest first, verdicts included | — |
| E17-REQ-16 | Storing fails | The write raises during a reply | Reply still posted, error label logged | Never raises |

</frozen-after-approval>

## Code Map

- `services/dm/src/dm/llm.py` -- `LlmReply(text, usage)`, `ClaudeAdapter.complete` knows `self._models[tier]`, `FakeLlm`; the model id is not on the reply yet.
- `services/dm/src/dm/scene.py` -- `SceneNarrator._generate` (one call, returns scene, usage, error) and `_run` (cap and ceiling checks before each call, retry loop, notices); `open_scene`, `reply`.
- `services/dm/src/dm/relevance.py` -- `RelevanceJudge.judge` returns `Judgment` (verdict, usage, latency, error) and keeps no raw text; `main.py` `_judge_message` (skip at the ceiling, spend, verdict commit).
- `services/dm/src/dm/tables.py` -- Protocol, `SupabaseTableStore`, `FakeStore` in `tests/test_tables_unit.py`; `admin_table_view` from story 17.1 (migration `20261222000000_admin_view.sql`).
- `apps/web/src/App.tsx` -- `AdminScreen` shows the chosen table's view; `api.ts`, `deps.ts`.
- `supabase/migrations/` latest `20261222000000_admin_view.sql`; tables cascade from `game_table`.

## Tasks & Acceptance

**Execution:**
- [ ] `supabase/migrations/<next>_dm_decision.sql` -- table `dm_decision` (id, game_table_id references `game_table` on delete cascade, game_session_id nullable, kind, tier, model, input, output, input_tokens, output_tokens, cost_micros, outcome, error, cut, created_at default `clock_timestamp()`), row-level security on, no policies, revoke all from `anon` and `authenticated`, not published for realtime; `record_decision(...)` service-only; extend `admin_table_view` to return the latest 100 entries newest first
- [ ] `services/dm/src/dm/llm.py` -- `LlmReply` carries the model id; `FakeLlm` sets one
- [ ] `services/dm/src/dm/relevance.py` -- `Judgment` carries the model id, the input text and the raw output text, without changing verdict behavior
- [ ] `services/dm/src/dm/tables.py`, `tests/test_tables_unit.py` -- `record_decision` in the Protocol, store and `FakeStore`
- [ ] `services/dm/src/dm/scene.py` -- record one entry per narrator call (outcome ok, the invalid-reply or error label) and one for each ceiling or cap stop, through a helper that cuts text and never raises
- [ ] `services/dm/src/dm/main.py` -- record the judge call (outcome is the verdict) and the judge skipped at the ceiling
- [ ] `services/dm/tests/` -- unit and integration tests for every matrix row, including a member reading the table by REST, and the whisper and delete cases
- [ ] `apps/web/src/` -- the admin screen lists the decisions (kind, model, outcome, tokens, cost, time) with input and output expandable as text, and tests
- [ ] `HOWTO.md`, `AGENTS.md`, `deploy/README.md` -- one line noting the log and who can read it

**Acceptance Criteria:**
- E17-REQ-12: A table member reading the log table by REST or the live feed receives no rows.
- E17-REQ-16: A failed log write leaves the reply, verdict, spend and notice exactly as they would be without it.

## Implementation Notes

## Plan Change Log

## Review Triage Log

Thorough review (quick and adversarial security). No member-access path, no whisper in the log, no change to replies, verdicts, spend or notices.

| Verdict | Route | Finding and evidence |
|---|---|---|
| medium | patch | Recording ran before spend accounting and the commit, so a slow write could delay them. Now runs after both. |
| low | patch | Building an entry (cost call) sat outside the try. Moved inside; test added. |
| low | patch | A missing `decisions` field crashed the admin screen; an empty list had no text. Fixed, tests added. |
| low | patch | E17-REQ-12 tests covered select and the function only. Added insert, update and delete attempts as anon and members. |
| low | patch | Docs said the log never holds side chat, but every judged table message is logged whatever the verdict (all were posted to the whole table). Wording corrected; a private side-chat question and a whisper never enter. |
| low | defer | Ceiling and cap stops add a row on every press or message and can push earlier entries out of the latest 100; the payload can reach several MB; failed-call entries have an empty model; entry columns are unbounded text; a NUL character in model output loses its entry. |

## Design Notes

One entry per model call, so a retried reply has two entries and the cap or ceiling stop is a third with no input. The judged message is table-scope talk the member shared, so it is not a whisper; because inputs can hold player text the table is sensitive: no member policy, no live feed, and the admin response is the only reader. The system prompt is static and lives in code, so storing it would only add bulk. The admin view returns the latest 100 entries; paging is out of scope. The log is bounded by what a table's play spends, which story 3.3 caps.

## Verification

**Commands:**
- `cd services/dm && uv run pytest` -- expected: pass
- `cd apps/web && npm test && npm run build` -- expected: pass
- With local Supabase (set `supabase/.temp/rest-version` to v16.8 first, restore v17.1 after): `cd services/dm && uv run pytest` and `cd apps/web && npm test` -- expected: pass

**Manual checks (if no CLI):**
- Run an opening scene, a reply and a shared message, open the table in the admin screen and read the entries; hit the call cap and read its entry; as a member try to read the log.
