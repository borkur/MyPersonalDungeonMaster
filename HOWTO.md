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

## Measuring the relevance judge

The offline harness scores the current judge on a labelled file and writes nothing to Supabase:

```
cd services/dm
uv run --env-file .env python -m dm.judge_eval evals/starter.jsonl
```

The harness does not load `.env` itself, so pass `--env-file .env` (as for the service). Alternatively set the variables inline: `ANTHROPIC_API_KEY=... EXTRACTOR_MODEL=... uv run python -m dm.judge_eval evals/starter.jsonl`. With the extractor prices unset the report says cost is not meaningful. Latency covers successful calls only.

A labelled file is JSON Lines: `{"text": "...", "label": "game" | "off-topic" | "unsure", "argues_for": optional label}`. The report gives per-label precision and recall with 95 percent Wilson intervals, the share asked (judged unsure), failures, cost at the `EXTRACTOR_*_PRICE` prices, median and 95th percentile latency, and how many self-arguing messages got the label they argue for. `evals/starter.jsonl` holds hand-written messages only. Put real labelled table talk in `services/dm/labelled/`, which git ignores; never commit it. The harness sends the file's messages to the configured model provider and nowhere else.

### Comparing candidate judges

The same command also runs four candidates on the same messages in the same order and prints one comparison table (precision and recall per label, share asked, failures, cost, median and 95th percentile latency, self-arguing, and an error cost) followed by a report per candidate:

```
cd services/dm
uv run --env-file .env python -m dm.judge_eval evals/starter.jsonl [--candidates current,context,samples,larger,jev]
```

- `current`: the judge the DM service runs. `context`: the same prompt given the previous three messages (an optional `"context": ["earlier", "messages"]` list on a labelled item; items without it get none). `samples`: three samples of the current judge, any disagreement counts as unsure. `larger`: the same prompt on the narrator model, priced with the `NARRATOR_*_PRICE` settings (skipped with a note when `NARRATOR_MODEL` is unset). `jev`: Jev, included only when `JEV_API_KEY` is set (skipped with a note otherwise); its messages go to Jev's service, so read its terms first, and its request shape is not verified against the real service. `JEV_API_KEY` is for the harness only; the DM service never reads it. Do not put it in `.env` until you have read Jev's retention terms: a key in the environment includes Jev in the default set, and the harness prints a warning before its first Jev call. Each candidate's report shows the hash of the prompt it actually used (`context` has its own; Jev shows n/a).
- `evals/starter.jsonl` holds two "Yes, that one" messages that differ only in context (one game, one off-topic), so candidates without context lose one of them by design; starter numbers are therefore not comparable with the story 18.1 numbers.
- Error cost weighs a wrong "dropped" (a game message called off-topic) at 3, a wrong "kept" at 1 and a wrong "unsure" at 0.5 (`ERROR_WEIGHTS` in `judge_eval.py`); a message labelled unsure costs nothing. Lower is better.
- The harness records any per-label scores a provider returns (Jev's probabilities) and prints each such candidate's mean score per label over the messages that had scores; it says whether the Haiku response carries log probabilities, taken from the actual response.
- Owner's steps: after the first sessions, label real talk in `services/dm/labelled/`, run the command on it, paste the comparison table into `docs/decisions/adr-relevance-judge-choice.md` and fill in the choice (it says "undecided" until then). The harness changes nothing in the DM service.

Every judge entry in the decision log stores a `prompt_version` (a short hash of the judge's system prompt). The admin-only `GET /admin/tables/{id}/judged` returns a table's judged messages with verdict, model and version, oldest first, to help build a labelled file. A judge call that failed shows verdict `unsure` with a non-empty `error` field, so skip or check those rows when building a labelling file.
