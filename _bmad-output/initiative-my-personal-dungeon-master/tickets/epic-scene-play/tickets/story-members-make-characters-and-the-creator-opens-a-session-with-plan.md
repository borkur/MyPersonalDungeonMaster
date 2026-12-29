---
title: 'Members make characters and the creator opens a session with a narrated opening scene'
type: feature
ticket: 'story-members-make-characters-and-the-creator-opens-a-session-with'
created: '2026-12-29'
status: built
baseline_revision: '953b68428adc0935366e6c9c0e92177e98119a3b'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: [_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md, _bmad-output/initiative-my-personal-dungeon-master/tickets/epic-scene-play/epic-scene-play.md]
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E03-REQ-01, E03-REQ-02, E03-REQ-03, E03-REQ-04, E03-REQ-05, E03-REQ-06, E03-REQ-07, E03-REQ-08, E03-REQ-09, E03-REQ-10, E03-REQ-15, E03-REQ-16, E03-REQ-17, E03-REQ-18, E03-REQ-19, E03-REQ-20, E03-REQ-22, E03-REQ-23, E03-REQ-24, INV-4, INV-8, OKR-1

**Problem:** The DM never speaks: there are no characters, no sessions, and no model call that narrates.

**Approach:** Members store a character; the table's creator opens one session; the DM service asks a new narrator model tier for a schema-checked opening scene with named NPCs and posts it as table-scope DM messages every member sees live.

## Boundaries & Constraints

**Always:** INV-4 — a scene is posted only for an open session. INV-8 — an NPC's action is stored and shown as an attempt. Code assigns scope `table` to every DM message and never the model (AD-6). Only the DM service writes game tables (AD-1); members read through row-level policies keyed on membership (AD-2). Narration is committed only from output matching the reply schema (AD-5). Whisper and side-chat rows never reach the model. Logs hold counts, latency and error labels, never message text. With no narrator model id set the service starts, and starting a session returns a clear error.

**Never:** The reply to the table's actions or any change to the DM's-turn button (story 3.2); ending a session, the frozen-world check on later calls, and spend limits (story 3.3); whisper replies; streaming; judging DM messages for relevance; hard-coding a model id.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E03-REQ-01, E03-REQ-03 | Character, then another | Member submits name and line, then new ones | One character, the later one | — |
| E03-REQ-02 | Bounds | Empty or 61-character name; empty or 301-character line | Nothing stored | 422 `invalid_request` |
| E03-REQ-04 | Non-member | Not a member submits | Nothing stored | 403 `not_a_member` |
| E03-REQ-06, E03-REQ-15 | Start | Creator with a character starts | One open session; opening scene stored for every member | — |
| E03-REQ-07 | No character | Creator without one starts | No session | 422 `no_character` |
| E03-REQ-08 | Second start | A session is open | No second session | 409 `session_open` |
| E03-REQ-09 | Non-creator | Another member starts | Nothing changed | 403 `not_creator` |
| E03-REQ-16, E03-REQ-17 | Bad output | Reply breaks the schema | Counted as a failed call, nothing committed | — |
| E03-REQ-18, E03-REQ-19, E03-REQ-20 | NPCs | Scene with two NPCs | Each NPC line stored under its name; actions stored; roster holds name and voice | — |
| E03-REQ-22 | Scope | Reply names scope `dm_only` | Stored as `table` | — |
| E03-REQ-24 | Pause | Model fails twice | One retry, a "The DM pauses." notice, no scene, session still open | — |
| E03-REQ-05, E03-REQ-10, E03-REQ-23 | Display | Three profiles | Characters listed for all; start control for the creator only; scene appears live, NPC lines labelled | — |

</frozen-after-approval>

## Code Map

- `supabase/migrations/` (latest `20261218000000_side_chat.sql`) -- add the next migration. RLS template: `20261216100000_join_and_member_reads.sql` (`is_table_member`), `side_chat.sql`. `message.member_id` is `not null` (messages migration l.5-12); `post_message` sets relevance `pending`.
- `services/dm/src/dm/llm.py` -- `Tier = Literal["extractor"]`; `ClaudeAdapter` max_tokens 512, one attempt; `FakeLlm` scripts replies and errors. No structured-output mode: validate text yourself as `relevance.py` does.
- `services/dm/src/dm/config.py` -- `Settings`; optional vars follow `CREATOR_ALLOWLIST`.
- `services/dm/src/dm/tables.py` -- `TableStore` Protocol, `SupabaseTableStore` (one RPC per method, SQLSTATE `DM403/DM409/DM422` mapped to exceptions), `StoredMessage.member_id` required; `FakeStore` twin in `tests/test_tables_unit.py`.
- `services/dm/src/dm/main.py` -- `_table_action` and `_creator_action` helpers; background tasks and `drain_judging` with `tests/judging.py` (`JudgedClient`); `create_app` takes injected store, verifier, judge.
- `apps/web/src/App.tsx` (`TableView`, message list), `session.ts` (`listMessages`, `subscribeTable`), `api.ts`, `deps.ts`, `App.test.tsx` (`makeDeps`), `realtime.test.ts`.
- Do not change: the DM's-turn endpoint and its tests (`test_integration.py:351`, `test_tables_unit.py:597`).

## Tasks & Acceptance

**Execution:** Tracer bullet first (character through a stored scene), then widen.
- [ ] `supabase/migrations/<next>_characters_sessions_scene.sql` -- `character` (one per member), `game_session` (one open per table, unique partial index), `npc` (session, name, voice); `message.member_id` nullable and `npc_name` added; RLS read for members, Realtime on the new tables; RPCs for set-character, open-session (creator, character, one-open checks) and commit-scene (one transaction) -- AD-1, AD-2
- [ ] `services/dm/src/dm/tables.py`, `tests/test_tables_unit.py` -- Protocol, store methods and `FakeStore` twins; DM message type with no author
- [ ] `services/dm/src/dm/llm.py`, `config.py` -- `narrator` tier, optional `NARRATOR_MODEL`, a larger token ceiling for it
- [ ] `services/dm/src/dm/scene.py` -- prompt, reply schema (narration text plus NPCs of name, voice, speech, action), strict validation, one retry, pause notice; code sets scope; context is characters only
- [ ] `services/dm/src/dm/main.py` -- `PUT /tables/{id}/character`, `POST /tables/{id}/session`; start returns at once and the scene runs as a background task; clear 503 when no narrator model is set
- [ ] `services/dm/tests/` -- matrix rows with a scripted `FakeLlm`; integration tests on local Supabase
- [ ] `apps/web/src/` -- character form and list, creator-only start control, DM and NPC-labelled messages live, new Deps members and tests
- [ ] `services/dm/.env.example`, `deploy/.env.example`, `deploy/deploy.sh`, `deploy/README.md`, `HOWTO.md`, `AGENTS.md` -- document `NARRATOR_MODEL` (optional, warn when unset)

**Acceptance Criteria:**
- E03-REQ-14 (partial, INV-4): WHILE no session is open, the DM service shall post no scene.
- E03-REQ-22: The DM service shall store every DM message with scope `table` whatever the model returned.

## Implementation Notes

## Plan Change Log

## Review Triage Log

Quick review, one pass.

| Verdict | Route | Finding and evidence |
|---|---|---|
| medium | patch | A failure in `party()` or the scene commit posted no pause notice (E03-REQ-24). Fixed: any failure ends in the notice; tests added. |
| medium | patch | The scene ran on the shared request threadpool for up to about 180 s. Fixed: its own two-worker pool, drained in tests. |
| low | patch | Narrator token counts were discarded; story 3.3 needs them. Fixed: logged, summed over attempts. |
| medium | defer | `commit_scene` can be called twice for one session; story 3.2 may reuse it. Deferred. |
| medium | defer | A process death after the session opens leaves it open with no scene and nothing retries. Deferred; 3.3 adds ending a session. |
| low | defer | No "the DM is thinking" state while the opening scene is pending. Deferred. |
| low | rejected | An NPC may be named "DM" or after a member: unlikely, and the fix adds branches. |
| low | rejected | A non-creator gets 503 before 403 when no narrator is configured: leaks nothing. |
| false | rejected | INV-8 held only by the prompt: the epic records that INV-8 is held as narration, not arithmetic, until epic-rules-lookup. |
| false | rejected | The one-open invariant race: the table row lock and the partial unique index both hold. RLS and grants on the new tables are correct. |

## Design Notes

A scene is one transaction: a narration message, then per NPC a speech message and, when it acts, an action message, each with `npc_name` and no author. Stored actions are phrased as attempts by the prompt, and the web shows them with the NPC's name. A member with no character is named by display name in the prompt. The retry is one extra call, not a loop. 3.3 adds the end control and spend counting on these tables.

## Verification

**Commands:**
- `cd services/dm && uv run pytest` -- expected: pass
- `cd apps/web && npm test && npm run build` -- expected: pass
- `supabase start && supabase db reset`, then `uv run pytest` and `npm test` with the env from `supabase status -o env` -- expected: integration and realtime tests pass (set `supabase/.temp/rest-version` to v16.8 first if the PostgREST image will not pull, and restore it after)

**Manual checks (if no CLI):**
- A person sets `NARRATOR_MODEL`, then runs the story's Verify: three profiles, characters, start, live scene; then a bad key shows "The DM pauses."
