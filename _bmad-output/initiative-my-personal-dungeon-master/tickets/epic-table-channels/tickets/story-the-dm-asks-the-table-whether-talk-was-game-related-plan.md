---
title: 'The DM asks the table whether talk was game-related'
type: feature
ticket: '4'
created: '2026-12-17'
status: built
baseline_revision: '08bdb63f8558c7cf92021e0aca23c53c189d4d45'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: ['_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E02-REQ-12, E02-REQ-13, E02-REQ-14, E02-REQ-15, E02-REQ-16, E02-REQ-17, E02-REQ-18, E02-REQ-19, E02-REQ-20; INV-6, INV-10; OKR-1

**Problem:** Every shared message is stored the same way, so nothing separates game talk from chatter (INV-6), and the DM has no way to ask when it cannot tell (INV-10).

**Approach:** A provider-agnostic LLM port (extractor tier only, Claude adapter first, AD-4) judges each stored shared message once, in the background after the 201. Code, not the model, commits the outcome as a relevance marker on the message: kept, dropped, or asked. An unsure, failed or invalid judgment posts a question into a new side chat, and only the speaker's answer settles it. The web app shows the side chat live, with yes and no controls for the speaker.

## Boundaries & Constraints

**Always:** INV-6 and INV-10. The model proposes, code commits (AD-5): the model has no tools, its output is checked against a three-value schema (relevant, not relevant, unsure), and anything else counts as unsure. The model id and the provider key come from configuration, never hard-coded (AD-4). Only shared (`table` scope) messages are judged and the model sees only that message's text; whispers never reach it (AD-6). Only the DM service writes (AD-1); members read the side chat by membership under row-level security (AD-2, AD-8). No message text in logs; log token counts, latency and errors. A pending, asked or unanswered message keeps nothing as table talk.

**Never:** the Gemini adapter, the narrator tier, the spend ceiling and the per-action call cap (epic-scene-play); the DM's replies; what the DM does with kept talk (epic-campaign-memory); changing an answer once given; more than one model call per message, retries included; hiding or deleting a dropped message from the shared area; changing the shared area, the DM's turn, whispers or join behaviour (2.1, 2.2, 2.3, 2.5).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E02-REQ-12 | Judge | A shared message is stored | The 201 returns at once; afterwards one extractor-tier call with the configured model id, given the message text only | No error expected |
| E02-REQ-12 | Whisper | A whisper is stored | Never judged, no call | No error expected |
| E02-REQ-13 | Relevant | The judge says relevant | Message marked kept | No error expected |
| E02-REQ-14 | Irrelevant | The judge says not relevant | Message marked dropped; no question | No error expected |
| E02-REQ-15 | Unsure | The judge says unsure | A side-chat question naming the speaker and the message; message marked asked | No error expected |
| E02-REQ-19 | Judge failure | The call raises, or returns an invalid result | Treated as unsure: question posted | Log the error type only |
| E02-REQ-17 | Speaker answers | The speaker answers yes, or no | Question answered; message kept (yes) or dropped (no) | No error expected |
| E02-REQ-18 | Other answers | A member other than the speaker answers | Nothing changes | 403 `not_speaker` |
| E02-REQ-17 | Repeat answer | The question is already answered | Nothing changes | 409 `already_answered` |
| E02-REQ-20 | Unanswered | A question stays open | Message stays asked; nothing kept | No error expected |
| E02-REQ-16 | Side chat | A question is posted or answered | Every member sees it without a reload; only the speaker gets yes and no controls | No error expected |

**Decisions:** 2026-12-18 — relevance examples: the builder drafts a starter set of about 5 in-game, 5 off-topic and 3 ambiguous messages from the story, the relevance test ships with it, and the owner reviews the set when the key is set. Owner's answer to the plan's open question.

</frozen-after-approval>

## Code Map

- `services/dm/src/dm/main.py:143` -- `create_app(store, verifier, public_base_url, extra_origins)` builds endpoints; `post_message` at line 286 goes through `_table_action`. Add the judge as an injectable dependency, run it as a FastAPI background task after the 201, and add the answer endpoint beside it. `app_factory` wires real settings.
- `services/dm/src/dm/tables.py` -- `TableStore` protocol and `SupabaseTableStore` (rpc to service-role functions, `DM403` to `NotAMember`, else `StorageError`); add store methods for the marker, the question and the answer.
- `services/dm/src/dm/config.py` -- `Settings.from_env`, required variables raise `ConfigError`; add `ANTHROPIC_API_KEY` and `EXTRACTOR_MODEL` as required.
- New `services/dm/src/dm/llm.py` -- the port, the Claude adapter, a fake for tests. `services/dm/pyproject.toml` -- pin the Anthropic SDK.
- `supabase/migrations/20261216200000_messages_and_dm_turn.sql` -- `message` table, `post_message` function, realtime publication; do not edit, add a new migration. `20261217000000_whispers.sql` shows the read-policy and security-definer style.
- `apps/web/src/session.ts:167` -- `subscribeTable` listens to `message` inserts and `game_table` updates; add `side_chat_question`. `listMessages` and `listWhispers` show the read shape. `api.ts`, `deps.ts`, `App.tsx` (`TableView`) take the answer call and a Side chat section.
- Config and deploy: `services/dm/.env.example`, `deploy/.env.example`, `deploy/deploy.sh:83` (`--set-env-vars`), `deploy/README.md`, `AGENTS.md`.
- Tests: `services/dm/tests/test_tables_unit.py` (fake store and verifier), `test_integration.py`, `apps/web/src/App.test.tsx`, `session.test.ts`, `api.test.ts`, `deps.test.ts`, `apps/web/src/realtime.test.ts`.

## Tasks & Acceptance

**Execution:**
- [x] `supabase/migrations/<new>_side_chat.sql` -- `message.relevance` (null for whispers and old rows; `pending` on a new shared message, then kept, dropped or asked); `side_chat_question` (table, message, question text, answer, answered_at) with member read policy, in the Realtime publication; service-role functions to set the marker, post a question and answer it (speaker check and single answer inside one transaction) -- E02-REQ-13..20
- [x] `services/dm/src/dm/llm.py`, `pyproject.toml` -- port with the extractor tier, structured result and token usage; Claude adapter; fake -- AD-4
- [x] `services/dm/src/dm/config.py`, `.env.example` files, `deploy/deploy.sh`, `deploy/README.md`, `AGENTS.md` -- `ANTHROPIC_API_KEY`, `EXTRACTOR_MODEL` -- the person's steps
- [x] `services/dm/src/dm/tables.py`, `main.py` -- store methods; the background judge (validate, commit, ask on unsure or failure); `POST` answer endpoint with 403 `not_speaker` and 409 `already_answered` -- E02-REQ-12..15, 17..20
- [x] `apps/web/src/session.ts`, `api.ts`, `deps.ts`, `App.tsx` -- side chat list, live through the subscription, yes and no for the speaker -- E02-REQ-16, 17
- [x] Tests for every matrix row (unit with the fake port, integration, component), a Realtime test case for the side chat, and the pass-or-fail relevance test against the real provider, skipped without `ANTHROPIC_API_KEY`

**Acceptance Criteria:**
- E02-REQ-12: The DM service shall make at most one model call per stored shared message, through the extractor tier, with the model id from configuration.
- INV-10: WHILE a message is pending, asked or unanswered, the DM service shall keep nothing of it as table talk.
- AD-6: A whisper's text shall never appear in a model call.
- With the provider unreachable, every shared message shall become a side-chat question and none shall be kept.
- No log line shall carry message text; the AD-1 grep stays empty.

## Implementation Notes

## Plan Change Log

## Review Triage Log

### Pass 1 (quick): 0 high, 1 medium, 5 low, 0 false, 0 maybe-false. 1 patch, 0 defer, 5 rejected.

| # | Finding | Verdict | Route | Evidence |
|---|---------|---------|-------|----------|
| 1 | The background judge can stall on Cloud Run's request-based CPU, leaving messages pending with no question | medium | patch | `deploy.sh` set no CPU flag; Cloud Run throttles CPU once the response is sent. Added `--no-cpu-throttling` to the DM service deploy and noted the billing effect in the README. The frozen intent (judge after the 201) is unchanged. |
| 2 | A failed speaker-name lookup leaves the message pending with no question | low | rejected | Needs a database read to fail right after the judge call; the commit would fail too. Fixing adds a fallback branch. Safe for INV-10 (nothing kept). |
| 3 | The question text can carry an empty speaker name | low | rejected | `message.member_id` is a foreign key, so the row exists; not reachable. |
| 4 | `speaker_member_id` has no cascade handling | low | rejected | Removing members is a non-goal of the epic; same stance as the whispers review. |
| 5 | A side-chat read failure blocks the whole table view | low | rejected | Same `Promise.all` as the message and whisper reads; consistent with them. |
| 6 | The answer endpoint accepts lax booleans | low | rejected | Pydantic's default; no harm, and a strict type adds a validator. |

## Design Notes

"Kept as table talk" is a marker on the message (the story's assumption); what uses it comes later. The judge runs after the 201 so typing never waits on the model; a message whose judge never finishes stays pending and keeps nothing, which is safe, and a sweep for stuck messages is not part of this story. A missing key or model id is a startup `ConfigError`, as for the other required settings, so deploy fails early. The question text is built by code from the speaker's name and the message, never by the model. Player text goes to the model as quoted data in the user turn, the instructions stay in the system prompt, and the reply must parse as one of three values.

## Verification

**Commands:**
- Local Supabase: before `supabase start`, run `echo -n v16.8 > supabase/.temp/rest-version`; when finished run `supabase stop` and `echo -n v17.1 > supabase/.temp/rest-version`. Use inline env overrides; do not edit any `.env` file.
- `cd services/dm && uv run pytest` -- expected: all pass
- `supabase db reset`, export `supabase status -o env` values as `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, then `cd services/dm && uv run pytest tests/test_integration.py` -- expected: pass
- same environment, `cd apps/web && npm test && npm run build` -- expected: pass, including `realtime.test.ts`
- With `ANTHROPIC_API_KEY` and `EXTRACTOR_MODEL` set: the relevance test -- expected: pass against the examples
- `grep -rnE "\.(insert|update|upsert|delete|rpc)\(" apps/web/src --include='*.ts' --include='*.tsx' --exclude='*.test.*'` -- expected: no output

**Manual checks (if no CLI):**
- Set the key on the DM service, run Supabase, the DM service and the web app. Type a clearly in-game message, a clearly off-topic one and an ambiguous one. The ambiguous one produces a side-chat question for the table; answering as another member is refused; answering as the speaker settles it.

## Code Review

### 2026-12-19 (walkthrough, thorough review of the judge: llm.py, relevance.py and their tests)

4 lenses; 1 high, 1 medium, 4 low, all patched; 0 decision-needed; 0 new defers; 14 rejected.

- [x] [Review][Patch] (high) The adapter sent `thinking: disabled`; Sonnet 5.5, Opus 5.5 and Fable 5.2 reject it with a 400, so on any of those models every call failed and every message became a side-chat question — and the `.env.example` comments listed those ids. Fixed: no `thinking` setting is sent and `max_tokens` is 512; checked live on all four ids [services/dm/src/dm/llm.py]
- [x] [Review][Patch] (medium) Nothing tested that the running service builds its judge from `ANTHROPIC_API_KEY` and `EXTRACTOR_MODEL`; a swapped key or wrong tier name would pass every test. Added a test through `app_factory` [services/dm/tests/test_tables_unit.py]
- [x] [Review][Patch] (low) An empty or cut-off reply (max_tokens, refusal, no text block) was labelled only `invalid_reply`. It now raises `empty_reply:<stop_reason>` [services/dm/src/dm/llm.py]
- [x] [Review][Patch] (low) The live injection test passed when the provider failed. It now fails on a provider error [services/dm/tests/test_relevance_live.py]
- [x] [Review][Patch] (low) The pool test waited a fixed 0.3 s and did not check that queued messages ran. It polls with a timeout and asserts all 8 were judged [services/dm/tests/test_tables_unit.py]
- [x] [Review][Patch] (low) The `invalid_reply` label had no test. Added one, with a genuine "unsure" as the contrast [services/dm/tests/test_tables_unit.py]

Rejected: deeply nested reply raising RecursionError (false: Python 3.14's json returns JSONDecodeError even at 5000 levels, and a reply is capped by max_tokens); question text unescaped and uncapped (already deferred from the 2026-12-18 walkthrough); a provider outage turning every message into a question (the story's REQ-19 and its risk note); the strict "unsure" for ambiguous live examples (stable over repeated runs, on-demand test); log test spacing and logger level (passes, low); `FakeLlm` empty-script `IndexError` (test helper); `FakeStore` not checking `asked` (the real SQL guards it); a malformed question id giving 422 (false: the route maps it to 403 and the test passes); an untested `member_display_name` failure, a stale judgment and a closed table (all end in the same catch-all in `_judge_message`, which is tested); the judge parsing twice (design nit); a blank `EXTRACTOR_MODEL` (false: values are stripped and required); and the intent-alignment lens's web and integration gap (the diff given to it held only the judge files).
