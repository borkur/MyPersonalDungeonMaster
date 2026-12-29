<!-- bmad:context -->
<!-- Verified 2026-12-15 against 2eb77bd. Managed by bmad-project-context; edits inside this block are replaced on refresh. Keep anything you want preserved outside the markers. -->

## MyPersonalDungeonMaster

A Dungeon Master for the rest of us. Stack: a Python DM service (`services/dm/`) on Supabase; the web app comes later. Planning output goes in `_bmad-output/`.

## Where things are

- BMad settings: `_bmad/config.toml`. Put overrides in `_bmad/custom/` (use `bmad-customize`), not in installed skill files.

## Running and verifying

- DM service: Python 3.14, FastAPI, managed with `uv`, in `services/dm/`. Database: Supabase migrations in `supabase/`.
- Start local Supabase: `supabase start && supabase db reset` (needs Docker running).
- Test: `cd services/dm && uv run pytest`. Integration tests skip unless `SUPABASE_URL`, `SUPABASE_ANON_KEY` and `SUPABASE_SERVICE_ROLE_KEY` are set; take them from `supabase status -o env` (`API_URL`, `ANON_KEY`, `SERVICE_ROLE_KEY`). The live relevance test (`tests/test_relevance_live.py`) skips unless `ANTHROPIC_API_KEY` and `EXTRACTOR_MODEL` are set.
- Run locally: copy `services/dm/.env.example` to `.env`, fill it in (`ANTHROPIC_API_KEY` and `EXTRACTOR_MODEL` are required; the DM service judges shared messages with them; `NARRATOR_MODEL` is optional, and without it the service starts but starting a session returns 503; `ADMIN_EMAILS` (comma-separated emails that may open the read-only admin view of every table, including the `dm_decision` log of model calls (inputs and outputs, including every judged table message whatever the verdict, never a whisper or a private side-chat question), which only the service role can read; unset means nobody), `SESSION_SPEND_CEILING`, `TURN_CALL_CAP` and the four `*_INPUT_PRICE`/`*_OUTPUT_PRICE` per-million-token prices are optional, and unset prices count cost as zero), then `cd services/dm && uv run --env-file .env uvicorn dm.main:app_factory --factory --app-dir src`.
- Image: `docker build -t dm services/dm`, configured only by the environment variables in `.env.example`.
- Web app: React, TypeScript, Vite in `apps/web/`. Install `cd apps/web && npm install`; test `npm test`; build `npm run build`; run `cp .env.example .env` (fill in `VITE_SUPABASE_ANON_KEY` from `supabase status -o env`) then `npm run dev` (http://localhost:5173, which must equal the DM service `PUBLIC_BASE_URL` for CORS). Installable PWA: `npm run build && npm run preview`. Image: `docker build -t web --build-arg VITE_DM_URL=... --build-arg VITE_SUPABASE_URL=... --build-arg VITE_SUPABASE_ANON_KEY=... apps/web`, then `docker run -p 8080:8080 web` (nginx, SPA fallback, `PORT` env).

- Measure the relevance judge offline: `cd services/dm && uv run --env-file .env python -m dm.judge_eval evals/starter.jsonl` (the harness does not load `.env` itself; inline `ANTHROPIC_API_KEY=... EXTRACTOR_MODEL=...` also works; needs `ANTHROPIC_API_KEY` and `EXTRACTOR_MODEL`; writes nothing to Supabase). Real labelled talk goes in `services/dm/labelled/`, which git ignores; never commit it. The same command compares candidate judges (`--candidates current,context,samples,larger,jev`; `larger` needs `NARRATOR_MODEL`; `jev` needs the optional, harness-only `JEV_API_KEY`, which stays out of `.env` until Jev's terms are read; it prints the mean provider score per label) and prints an error-cost table; the owner records the choice in `docs/decisions/adr-relevance-judge-choice.md`. See `HOWTO.md`.
- Hosting: Cloud Run runbook and deploy script in `deploy/README.md`.
<!-- /bmad:context -->
