
- source_plan: `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-app/tickets/story-the-app-is-hosted-on-cloud-run-and-installs-on-a-phone-plan.md`
  summary: The hosting pointer line in AGENTS.md sits below the managed `bmad:context` block, so a context refresh may drop it.
  evidence: AGENTS.md ends with the line after `<!-- /bmad:context -->`; move it inside the block or into a custom section when AGENTS.md is next regenerated.

## Deferred from: walkthrough of story 2.1 (2026-12-16)

- The DM service has no rate limiting. Any junk bearer token costs one blocking Supabase Auth call per request, and any member can post or press the DM's turn without limit [services/dm/src/dm/main.py]. Pre-existing pattern on every endpoint; tolerable for a hobby app, revisit before the app is public.

## Deferred from: walkthrough of story 2.4 (2026-12-18)

- No cap on model calls per member or table: every shared message of up to 2000 characters costs one paid judge call, so one member looping the endpoint spends without limit [services/dm/src/dm/main.py `_judge_message`]. The spend and loop breakers (AD-10) belong to epic-scene-play; revisit with the rate limiting above.
- A message stays `pending` forever if the service restarts or the commit fails after the 201, so the speaker is never asked [services/dm/src/dm/main.py `_judge_message`]. It fails safe (nothing is kept). Fix with a sweep that re-judges old `pending` rows when the DM starts using kept talk.
- The side-chat question embeds the raw message in quotes and is not length-capped, so a crafted message can read like a line from the DM [services/dm/src/dm/relevance.py `question_text`]. It renders as plain text, so no HTML injection. Cap the quoted length and mark the quote clearly.
- Message text can steer its own verdict (it can only choose kept, dropped or asked). If kept talk later feeds the DM's context it becomes a prompt-injection path; treat kept talk as untrusted input in the story that uses it [services/dm/src/dm/relevance.py].
- Rows stored before story 2.4's migration have a null `message.relevance`, and whispers keep null by design [supabase/migrations/20261218000000_side_chat.sql]. The first story that reads the marker (what the DM does with kept talk, hiding dropped talk) must treat null as "old row or whisper", not as kept or dropped. Also unguarded there: a null `p_relevant` reaches the table's check constraint as a raw error, and the question body has no length cap in the database; neither is reachable today, and fixing them needs a new migration.
