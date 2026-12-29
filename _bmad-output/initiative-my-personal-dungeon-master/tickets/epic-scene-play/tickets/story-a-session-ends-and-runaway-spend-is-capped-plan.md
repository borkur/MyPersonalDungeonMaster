---
title: 'A session ends and runaway spend is capped'
type: feature
ticket: 'story-a-session-ends-and-runaway-spend-is-capped'
created: '2026-12-29'
status: built
baseline_revision: '7c3cec0427d6d2750a34a3c770bdb18f022d864c'
route: full
route_source: auto
risk: medium
review: thorough
review_source: pinned
lenses_ran: [quick, adversarial]
review_loop_iteration: 0
context: [_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md, _bmad-output/initiative-my-personal-dungeon-master/tickets/epic-scene-play/epic-scene-play.md, _bmad-output/initiative-my-personal-dungeon-master/deferred-work.md]
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E03-REQ-11, E03-REQ-12, E03-REQ-13, E03-REQ-14, E03-REQ-32, E03-REQ-33, E03-REQ-34, E03-REQ-35, INV-4, OKR-1

**Problem:** A session can never end, and nothing limits what a session or one press of the DM's turn can spend on model calls.

**Approach:** The creator ends the session, after which the DM creates nothing. Each model call's cost, judge calls included, is added to the open session's spend; at the ceiling no model call is made, and a turn stops at its call cap, each with a notice that names the cause.

## Boundaries & Constraints

**Always:** INV-4 — while no session is open the DM service creates no reply, NPC or event. Cost is computed in code from configured per-token prices and the call's reported tokens. The ceiling and call cap come from configuration (defaults $5 and 3 calls). A retry counts as a model call toward the cap. Judge calls made with no open session are neither counted nor blocked. Notices are stored table-scope DM messages assigned by code, like "The DM pauses." Logs hold counts, costs and error labels, never message text. Behavior under both limits stays as in stories 3.1 and 3.2.

**Never:** Per-member or per-table request rate limiting, resuming after a ceiling, a recap or cliffhanger at session end, a refund or reset of spend, any change to whispers, the side chat or joining.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E03-REQ-11 | End | Creator ends an open session | Session closed; in-flight claim released | — |
| E03-REQ-12 | Not creator | A member ends | Nothing changed | 403 `not_creator` |
| E03-REQ-14 | Frozen | Turn pressed after the end | No reply, no model call | 409 `no_session` |
| E03-REQ-14 | Reply in flight | Session ends while a reply is written | Nothing committed, turn released | — |
| E03-REQ-32 | Spend | A turn and a judgment with known tokens | Spend equals both costs at the configured prices | — |
| E03-REQ-33 | Ceiling, turn | Spend at or above the ceiling; turn pressed | No model call; notice naming the ceiling; turn ended | — |
| E03-REQ-33 | Ceiling, judge | Spend at the ceiling; shared message | No model call; message becomes a side-chat question | — |
| E03-REQ-35 | Call cap | Cap 1; scripted reply needs a retry | One call, then a notice naming the cap; nothing else committed | — |
| E03-REQ-13, E03-REQ-34 | Display | Creator and a member view the table | End control for the creator only; the notice is visible to all | — |

</frozen-after-approval>

## Code Map

- `supabase/migrations/` (latest `20261220000000_dm_reply.sql`) -- `game_session` has `ended_at`, the one-open unique index, `reply_claim`, `reply_claimed_at`, `reply_message_ids`; `finish_reply(..., p_answered)` and `release_reply` exist; `commit_scene` and `finish_reply` already raise `DM409` for a closed session. Open session SQL: `20261219000000_characters_sessions_scene.sql`.
- `services/dm/src/dm/config.py` -- `Settings`; optional variables follow `NARRATOR_MODEL`.
- `services/dm/src/dm/llm.py` -- `LlmReply.usage` (input and output tokens), `FakeLlm` (fixed usage 10 and 5).
- `services/dm/src/dm/scene.py` -- `SceneNarrator._run` (retry loop `range(2)`, pause notice via `commit(..., False)`, token sums), `open_scene`, `reply`, `PAUSE_NOTICE`.
- `services/dm/src/dm/relevance.py` -- `RelevanceJudge.judge` returns usage; `main.py` `_judge_message` (l.~405) commits the verdict; `post_side_chat_question`.
- `services/dm/src/dm/main.py` -- `start_session`, `dm-turn`, `_creator_action`; `tables.py` Protocol and `SupabaseTableStore`; `FakeStore` in `tests/test_tables_unit.py`.
- `apps/web/src/App.tsx` -- `sessionOpen` and the creator-only start control from 3.1; message list shows DM notices as messages.

## Tasks & Acceptance

**Execution:**
- [ ] `supabase/migrations/<next>_session_end_and_spend.sql` -- `game_session.spend_micros bigint not null default 0`; `end_session(table, user)` (creator only, closes, clears claim and flag); `add_spend(session, micros)` atomic increment; `open_session_spend(table)` returning session id and spend, or nothing -- INV-4, E03-REQ-11, 12, 32
- [ ] `services/dm/src/dm/config.py` -- optional `SESSION_SPEND_CEILING` (default 5.00 dollars), `TURN_CALL_CAP` (default 3), and per-million-token prices `NARRATOR_INPUT_PRICE`, `NARRATOR_OUTPUT_PRICE`, `EXTRACTOR_INPUT_PRICE`, `EXTRACTOR_OUTPUT_PRICE`; log a startup warning when the prices are unset (cost then counts as zero)
- [ ] `services/dm/src/dm/tables.py`, `tests/test_tables_unit.py` -- Protocol, store methods, `FakeStore` twins
- [ ] `services/dm/src/dm/scene.py` -- before each narrator call check the ceiling and the turn's call count; add each call's cost to the session; on the ceiling or the cap post the matching notice and stop
- [ ] `services/dm/src/dm/main.py` -- `POST /tables/{id}/session/end`; the judge checks the open session's ceiling before its call and records its cost; at the ceiling it skips the call and asks the side-chat question
- [ ] `services/dm/tests/` -- matrix rows with scripted models and known token counts; integration tests on local Supabase including a session ended mid-reply
- [ ] `apps/web/src/` -- end-session control for the creator while a session is open, deps and tests
- [ ] `services/dm/.env.example`, `deploy/.env.example`, `deploy/deploy.sh`, `deploy/README.md`, `HOWTO.md`, `AGENTS.md` -- document the new optional variables and the manual Verify

**Acceptance Criteria:**
- E03-REQ-32: The DM service shall compute a call's cost as tokens times the configured per-million-token price, rounded up to a whole micro-dollar.
- E03-REQ-33: WHILE a session's spend is at or above the ceiling, the DM service shall make no narrator call and no relevance call for that session.

## Implementation Notes

## Plan Change Log

## Review Triage Log

Thorough review (general and adversarial). No requirement unmet; no frozen-world breach found.

| Verdict | Route | Finding and evidence |
|---|---|---|
| medium | patch | A worker still running after its session ended and a new one opened checked the new session's ceiling and charged the old one. Fixed: a different open session counts as ended. |
| medium | patch | `end_session` locked table then session while `finish_reply` locks session then table: deadlock risk. Fixed: it locks the session row only. |
| low | patch | An expected session end logged at error level. Now info (`scene_session_ended`, `reply_session_ended`). |
| high | defer | Prices unset is the default, so cost counts zero and only the per-press call cap limits spend; nothing limits repeated presses. Decision for the owner: set prices on Cloud Run before public release. |
| medium | defer | Judge calls with no open session are unmetered; ending and reopening a session gives a fresh spend count and ceiling. Per the plan's assumptions. |
| low | defer | Cost of billed calls that raised (timeout, empty reply) is not counted, so spend is a lower bound. |
| low | defer | Ceiling and cap notices repeat on every press; concurrent workers can overshoot the ceiling by several calls; a spend-lookup failure in the judge leaves the message pending; `spend_micros` is member-readable; a zero ceiling or cap blocks everything including the opening scene; no confirmation before End session. |

## Design Notes

Spend is stored as whole micro-dollars so the increment is exact in SQL. The ceiling check happens before a call and the cost is added after it, so one call can overshoot the ceiling by its own cost; that is accepted. The call cap counts calls made for one press, retries included: with cap 3 the existing retry-once flow stays within it, and cap 1 turns a needed retry into the cap notice. Ending a session releases any in-flight claim and clears the turn flag, so a reply that finishes later raises `DM409` and commits nothing. The cap and ceiling notices are stored through the existing `finish_reply` with `p_answered = false`, so the talk stays unanswered. Setting both a ceiling of zero and unset prices is allowed; the startup warning says cost counts as zero when prices are unset, so the call cap is then the only active limit.

## Verification

**Commands:**
- `cd services/dm && uv run pytest` -- expected: pass
- `cd apps/web && npm test && npm run build` -- expected: pass
- With local Supabase (set `supabase/.temp/rest-version` to v16.8 first if the image will not pull, and restore it after): `cd services/dm && uv run pytest` and `cd apps/web && npm test` -- expected: pass

**Manual checks (if no CLI):**
- A person sets the prices and a ceiling of a few cents, then runs the story's Verify with the real models.
