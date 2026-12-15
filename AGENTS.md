<!-- bmad:context -->
<!-- Verified 2026-12-15 against 2eb77bd. Managed by bmad-project-context; edits inside this block are replaced on refresh. Keep anything you want preserved outside the markers. -->

## MyPersonalDungeonMaster

A Dungeon Master for the rest of us. Stack: a Python DM service (`services/dm/`) on Supabase; the web app comes later. Planning output goes in `_bmad-output/`.

## Where things are

- BMad settings: `_bmad/config.toml`. Put overrides in `_bmad/custom/` (use `bmad-customize`), not in installed skill files.

## Running and verifying

- DM service: Python 3.14, FastAPI, managed with `uv`, in `services/dm/`. Database: Supabase migrations in `supabase/`.
- Start local Supabase: `supabase start && supabase db reset` (needs Docker running).
- Test: `cd services/dm && uv run pytest`. Integration tests skip unless `SUPABASE_URL`, `SUPABASE_ANON_KEY` and `SUPABASE_SERVICE_ROLE_KEY` are set; take them from `supabase status -o env` (`API_URL`, `ANON_KEY`, `SERVICE_ROLE_KEY`).
- Run locally: copy `services/dm/.env.example` to `.env`, fill it in, then `cd services/dm && uv run --env-file .env uvicorn dm.main:app_factory --factory --app-dir src`.
- Image: `docker build -t dm services/dm`, configured only by the environment variables in `.env.example`.
- The web app (`apps/web/`) does not exist yet.

<!-- /bmad:context -->
