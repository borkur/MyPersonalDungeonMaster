
- source_plan: `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-app/tickets/story-the-app-is-hosted-on-cloud-run-and-installs-on-a-phone-plan.md`
  summary: The hosting pointer line in AGENTS.md sits below the managed `bmad:context` block, so a context refresh may drop it.
  evidence: AGENTS.md ends with the line after `<!-- /bmad:context -->`; move it inside the block or into a custom section when AGENTS.md is next regenerated.

## Deferred from: walkthrough of story 2.1 (2026-12-16)

- The DM service has no rate limiting. Any junk bearer token costs one blocking Supabase Auth call per request, and any member can post or press the DM's turn without limit [services/dm/src/dm/main.py]. Pre-existing pattern on every endpoint; tolerable for a hobby app, revisit before the app is public.
