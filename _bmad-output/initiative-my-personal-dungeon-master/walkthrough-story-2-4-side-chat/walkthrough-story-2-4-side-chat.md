# Walkthrough: story 2.4, the DM asks the table whether talk was game-related

Target: commits `291e155` (the story) and `4a19a5e` (examples plus two judge fixes), both pushed to `main`. Current block: 3 (Database).

- [x] **1. Intent**
- [x] **2. Broad strokes**
- [ ] **3. Database: the marker, the side chat and three functions** (current)
- [ ] **4. The judge: port, adapter, prompt**
- [ ] **5. DM service: background judging and the answer endpoint**
- [ ] **6. Web: the side chat**
- [ ] **7. Live checks, the two judge fixes and periphery**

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
