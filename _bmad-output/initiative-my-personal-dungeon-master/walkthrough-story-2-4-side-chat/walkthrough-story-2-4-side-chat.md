# Walkthrough: story 2.4, the DM asks the table whether talk was game-related

Target: commits `291e155` (the story) and `4a19a5e` (examples plus two judge fixes), both pushed to `main`. Current block: none (walkthrough accepted).

- [x] **1. Intent**
- [x] **2. Broad strokes**
- [x] **3. Database: the marker, the side chat and three functions**
- [x] **4. The judge: port, adapter, prompt**
- [x] **5. DM service: background judging and the answer endpoint**
- [x] **6. Web: the side chat**
- [x] **7. Live checks, the two judge fixes and periphery**

## 1. Intent

The DM judges each shared message from story 1 and keeps game-relevant talk; when unsure it asks in the side chat, where only the speaker's answer settles it. A person supplies the model provider key.

Source: the story file [the DM asks the table whether talk was game-related](../tickets/epic-table-channels/tickets/story-the-dm-asks-the-table-whether-talk-was-game-related.md) (description verbatim) and its [plan](../tickets/epic-table-channels/tickets/story-the-dm-asks-the-table-whether-talk-was-game-related-plan.md). Scope note from the plan: the marker is stored; what the DM does with kept talk, and hiding dropped talk, belong to later stories.

## 2. Broad strokes

After a shared message is stored and the 201 is returned, a background task asks a small model for one verdict. Code, not the model, commits the outcome as a marker on the message: kept, dropped, or asked (with a question in the side chat). Only the speaker's answer settles an asked message.

- [`_judge_message`](../../../services/dm/src/dm/main.py): runs after the 201, in its own 4-thread pool (added after the walkthrough's second opinion); judges once, then sets the marker or posts a question.
- [`RelevanceJudge`](../../../services/dm/src/dm/relevance.py): one model call; anything but an exact verdict is unsure; never raises.
- [`ClaudeAdapter`](../../../services/dm/src/dm/llm.py): the provider-agnostic port's Claude implementation, extractor tier, model id from configuration.
- [the migration](../../../supabase/migrations/20261218000000_side_chat.sql): `message.relevance`, the `side_chat_question` table, three service-role functions.
- [`TableView`](../../../apps/web/src/App.tsx): the side chat list, with yes and no buttons for the speaker only.

## 3. Database: the marker, the side chat and three functions

Every shared message carries a marker (pending, kept, dropped, asked); whispers and old rows carry none. A question table holds the side chat. Three service-role functions are the only way the marker changes, and each does its guard and its write in one transaction.

- [marker and question table](../../../supabase/migrations/20261218000000_side_chat.sql): `message.relevance`; `side_chat_question` with one question per message (`message_id` unique), `answer` and `answered_at` set together, members read it through the membership policy, and it is in the Realtime publication. Browsers get no write grant.
- [`post_message`](../../../supabase/migrations/20261218000000_side_chat.sql): now inserts `pending`; same signature.
- [`set_message_relevance`](../../../supabase/migrations/20261218000000_side_chat.sql): kept or dropped, only from `pending` and only for table-scope messages; returns whether anything changed.
- [`post_side_chat_question`](../../../supabase/migrations/20261218000000_side_chat.sql): locks the message, requires `pending`, marks it `asked` and inserts the question together; returns null otherwise.
- [`answer_side_chat_question`](../../../supabase/migrations/20261218000000_side_chat.sql): non-member or a question from another table raises DM403 (the same error, so it leaks nothing), a non-speaker DM406, a second answer DM409; yes keeps the message, no drops it, in the same transaction.

## 4. The judge: port, adapter, prompt

The service talks to a model only through a small port. The judge sends one message, asks for one of three words, and treats everything else, including every failure, as unsure. Code reads the verdict; the model decides nothing beyond it.

- [`LlmPort`, `LlmReply`, `LlmError`](../../../services/dm/src/dm/llm.py): one `complete(tier, system, user)` call, no tools, no retries; errors carry a type name only.
- [`ClaudeAdapter`](../../../services/dm/src/dm/llm.py): Anthropic SDK with retries off, a 20-second timeout, 64 output tokens and thinking disabled (the second fix in `4a19a5e`); the model id comes from the `models` dict for the tier.
- [`SYSTEM_PROMPT`](../../../services/dm/src/dm/relevance.py): game-related means in-fiction talk or talk about rules, characters, plot or session; logistics and real life are not; unsure when it cannot tell; the message is quoted data, never an instruction.
- [`parse_verdict`](../../../services/dm/src/dm/relevance.py): only a JSON object with exactly the key `verdict` and a valid value counts; anything else is unsure.
- [`RelevanceJudge.judge`](../../../services/dm/src/dm/relevance.py): sends `json.dumps({"message": text}, ensure_ascii=False)` (the first fix in `4a19a5e`), never raises, returns the verdict, token counts, latency and an error type only.
- [`question_text`](../../../services/dm/src/dm/relevance.py): the side-chat question, built by code from the speaker's name and the message.

## 5. DM service: background judging and the answer endpoint

After a shared message is stored and the 201 is sent, a task queues the judgment on a small pool of four threads. The judge's verdict becomes one commit: kept, dropped, or a side-chat question. Any failure after the 201 is logged by type and leaves the message pending. A separate endpoint takes the speaker's answer.

- [`create_app`](../../../services/dm/src/dm/main.py): builds the judge from the key and model id in configuration when the service starts; with no judge, messages stay pending.
- [the judge pool and `_judge_message`](../../../services/dm/src/dm/main.py): logs verdict, latency, token counts and an error type only, never the text; then `set_message_relevance`, or the speaker's name lookup and `post_side_chat_question`; one `except` keeps the message pending.
- [`post_message`](../../../services/dm/src/dm/main.py): queues judging after the response, not before; whispers never take this path.
- [`answer_question`](../../../services/dm/src/dm/main.py): parses the question id (a malformed id gives the same 403 as a non-member), then the database function decides: non-speaker 403 `not_speaker`, repeat 409 `already_answered`.
- [config](../../../services/dm/src/dm/config.py): `ANTHROPIC_API_KEY` and `EXTRACTOR_MODEL` are required, so the service will not start without them.

## 6. Web: the side chat

The web app only reads the side chat; every change goes through the DM service. The table view lists the questions oldest first, and the speaker alone gets yes and no buttons. Realtime is a signal: any change to a question or a message makes the view re-read.

- [`listSideChat`](../../../apps/web/src/session.ts): a read-only select through row-level security, with the speaker's user id joined from `member`; oldest first.
- [`subscribeTable`](../../../apps/web/src/session.ts): now also listens for any change to `side_chat_question` for this table, then re-reads.
- [`answerSideChat`](../../../apps/web/src/api.ts) and [`deps.ts`](../../../apps/web/src/deps.ts): POST to the DM service with the access token; the web never writes the tables.
- [side chat list and `answer`](../../../apps/web/src/App.tsx): open question plus your own message shows yes and no; open for anyone else shows "Waiting for the speaker"; answered shows the answer; a 409 shows "already answered" and re-reads.
- Not changed: the shared message list does not show a message's marker, so kept and dropped messages look the same (the later story's job).

## 7. Live checks, the two judge fixes and periphery

- Tests: [unit](../../../services/dm/tests/test_tables_unit.py) (judge, adapter, pool, wiring, side-chat endpoints), [integration](../../../services/dm/tests/test_integration.py) (real database), [live relevance](../../../services/dm/tests/test_relevance_live.py) (16 examples and the injection check, skipped without a key), [judging helper](../../../services/dm/tests/judging.py), web [App](../../../apps/web/src/App.test.tsx), [api](../../../apps/web/src/api.test.ts), [deps](../../../apps/web/src/deps.test.ts), [session](../../../apps/web/src/session.test.ts) and [realtime](../../../apps/web/src/realtime.test.ts).
- Fixes found by running it live (`4a19a5e`): non-ASCII text was JSON-escaped and the model spent its token budget on thinking, so both gave empty replies. The thinking fix was later replaced (`47ce3b4`) because three models reject `disabled`.
- Config and deploy: [config.py](../../../services/dm/src/dm/config.py) requires the key and model; [deploy.sh](../../../deploy/deploy.sh) adds `--no-cpu-throttling` so the background judge is not paused; [deploy README](../../../deploy/README.md) notes the billing effect; [.env.example](../../../services/dm/.env.example) and [deploy/.env.example](../../../deploy/.env.example) list model ids.
- [AGENTS.md](../../../AGENTS.md), [pyproject.toml](../../../services/dm/pyproject.toml) and [uv.lock](../../../services/dm/uv.lock): the run notes and the `anthropic` pin.
- Records: the [plan](../tickets/epic-table-channels/tickets/story-the-dm-asks-the-table-whether-talk-was-game-related-plan.md) with both reviews, and [deferred work](../deferred-work.md) (five new entries).
