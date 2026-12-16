
- source_plan: `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-app/tickets/story-the-app-is-hosted-on-cloud-run-and-installs-on-a-phone-plan.md`
  summary: The hosting pointer line in AGENTS.md sits below the managed `bmad:context` block, so a context refresh may drop it.
  evidence: AGENTS.md ends with the line after `<!-- /bmad:context -->`; move it inside the block or into a custom section when AGENTS.md is next regenerated.

- source_plan: `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-channels/tickets/story-members-type-to-the-table-and-hand-the-turn-to-the-dm-plan.md`
  summary: Realtime delivery of new messages and the DM's-turn flag to members under row-level security is not tested end to end.
  evidence: Component tests stub `subscribeTable`, and integration tests read over REST only. Unverified, probably medium. The manual two-profile check in the plan's Verification settles it.

- source_plan: none
  summary: The join screen does not show the name of the table a player is joining.
  evidence: Found while driving story 2.1. The table name sits behind the member-only read policy, so the join screen needs a DM service lookup by link. Belongs with story 2.2 (join link changes) since the link becomes a revocable token there.

## Deferred from: code review of story-members-type-to-the-table-and-hand-the-turn-to-the-dm-plan (2026-12-16)

- Realtime publication membership (`message`, `game_table` in `supabase_realtime`) has no automated test [supabase/migrations/20261216200000_messages_and_dm_turn.sql:80]. Deferred by the user's choice: the manual two-profile drive showed live messages and the notice working, and an automated check needs a websocket client dependency or a direct database connection. If either line were dropped, live updates would stop silently while every test passes.
