# Run your own copy

This gets the app running on your machine, then points you to hosting. For hosting see [`deploy/README.md`](deploy/README.md).

## What you need

- [Docker](https://docs.docker.com/get-docker/), running
- [Supabase CLI](https://supabase.com/docs/guides/local-development/cli/getting-started)
- [`uv`](https://docs.astral.sh/uv/) (it installs Python 3.14 for you)
- Node.js and npm
- An [Anthropic API key](https://console.anthropic.com/). The DM service judges every shared message with a model and will not start without one.

## 1. Start the local database and auth

```bash
supabase start
supabase db reset
supabase status -o env
```

`db reset` applies the migrations in `supabase/migrations/`. Keep the output of `status`: you need `API_URL`, `ANON_KEY` and `SERVICE_ROLE_KEY` below.

If `supabase start` fails pulling a `postgrest:v17.1` image, write `v16.8` to `supabase/.temp/rest-version` and start again. That file only exists once the CLI has been linked to a project, and it is git-ignored.

## 2. Run the DM service

```bash
cd services/dm
cp .env.example .env
```

Fill in `.env`:

| Variable | Value |
|---|---|
| `SUPABASE_URL` | `API_URL` (default `http://127.0.0.1:54321`) |
| `SUPABASE_ANON_KEY` | `ANON_KEY` |
| `SUPABASE_SERVICE_ROLE_KEY` | `SERVICE_ROLE_KEY` (server only; never put it in the web app) |
| `PUBLIC_BASE_URL` | `http://localhost:5173`, the web app's address; it must match for CORS and join links |
| `ANTHROPIC_API_KEY` | your key |
| `EXTRACTOR_MODEL` | a model id, for example `claude-haiku-5-5` |
| `NARRATOR_MODEL` | optional: a model id for the DM's narration, for example `claude-sonnet-5-5`. Unset: the service starts, but starting a session returns a 503 error |
| `ADMIN_EMAILS` | optional: comma-separated emails (ignoring case) of the site owner. Those accounts get an Admin link in the web app: a read-only view of every table and what the DM sees (characters, NPCs, unanswered talk, session and spend; never whispers or side chat), and a log of every model call and ceiling or cap stop (input, output, tokens, cost). The log holds the model's inputs and outputs, including every judged table message whatever the verdict (those were posted to the whole table), and never a whisper or a private side-chat question; admin only, in `dm_decision`, readable only by the service role. Unset: nobody |
| `SESSION_SPEND_CEILING`, `TURN_CALL_CAP` | optional: dollars per session (default `5.00`) and model calls per press of the DM's turn, retries included (default `3`) |
| `NARRATOR_INPUT_PRICE`, `NARRATOR_OUTPUT_PRICE`, `EXTRACTOR_INPUT_PRICE`, `EXTRACTOR_OUTPUT_PRICE` | optional: dollars per million tokens for each tier. Unset: cost counts as zero, so only the call cap limits spend. To check the limits by hand, set the prices and a ceiling of a few cents, play until the DM says the session reached its spending limit, then end the session as the creator |

Then:

```bash
uv run --env-file .env uvicorn dm.main:app_factory --factory --app-dir src
```

It listens on http://localhost:8000. `GET /health` answers without signing in.

## 3. Run the web app

In another terminal:

```bash
cd apps/web
npm install
cp .env.example .env
```

Set `VITE_SUPABASE_ANON_KEY` to `ANON_KEY`. The other two values already match a local stack. Never use the service-role key here. Then:

```bash
npm run dev
```

Open http://localhost:5173.

## 4. Sign in

The app is closed to anyone who is not signed in, and sign-in is an emailed link.

1. Enter any email address on the sign-in screen.
2. Open the local mail catcher at http://127.0.0.1:54324 and click the link in the message. Nothing is really sent.
3. You land back in the app, signed in. Create a table, copy its join link, and open it in a second browser profile (signing in there with another address) to play as a second member.

## Tests

```bash
cd services/dm && uv run pytest
cd apps/web && npm test
```

The integration tests and `apps/web/src/realtime.test.ts` skip unless `SUPABASE_URL`, `SUPABASE_ANON_KEY` and `SUPABASE_SERVICE_ROLE_KEY` are set; take them from `supabase status -o env` (`API_URL`, `ANON_KEY`, `SERVICE_ROLE_KEY`). `services/dm/tests/test_relevance_live.py` also needs `ANTHROPIC_API_KEY` and `EXTRACTOR_MODEL`, and it calls the real API.

## Containers

```bash
docker build -t dm services/dm
docker build -t web \
  --build-arg VITE_DM_URL=... --build-arg VITE_SUPABASE_URL=... --build-arg VITE_SUPABASE_ANON_KEY=... apps/web
docker run -p 8080:8080 web
```

The DM image is configured only by the variables in `services/dm/.env.example`.

## Host it

Follow [`deploy/README.md`](deploy/README.md) to run both services on Google Cloud Run with a hosted Supabase project. That guide includes the one-time hosted sign-in settings.
