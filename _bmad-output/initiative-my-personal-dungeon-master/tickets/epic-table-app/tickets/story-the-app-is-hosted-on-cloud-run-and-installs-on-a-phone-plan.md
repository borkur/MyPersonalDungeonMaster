---
title: 'The app is hosted on Cloud Run and installs on a phone'
type: feature
ticket: '5'
created: '2026-12-16'
status: built
baseline_revision: '3981ad337d8419483e2c860e626cbcc66230c0f8'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E01-REQ-01, E01-REQ-03, E01-REQ-07, OKR-1

**Problem:** The web app and DM service run only on a developer's machine. Nothing in the repository tells a person how to host them, so a phone cannot install the app.

**Approach:** Write a runbook and a deploy script. The script builds and deploys the DM service and the web image to Cloud Run, then points each at the other's URL. A person creates the accounts and the hosted Supabase project and runs the script. The build never touches any account.

## Boundaries & Constraints

**Always:** AD-1 and AD-12 (the DM image is configured only by environment variables; the web build gets only the anon key). The script holds no secret and no project id; every value comes from variables, and it stops and names any that are missing. The DM service takes its Supabase keys as plain Cloud Run environment variables (owner's decision, 2026-12-16). Region defaults to `us-central1`. `PUBLIC_BASE_URL` on the DM service ends as the web service's origin.

**Never:** Secret Manager. A custom domain. CI/CD or automated deploys. Several environments. A paid Supabase plan. Any change to app behavior, the DM service code or the migrations. Running the script, or any `gcloud` or `supabase` command against an account, during the build.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E01-REQ-01 | Runbook | Read `deploy/README.md` | Every hosting step in order with commands, split into "you do" and "the script does" | Inspection |
| E01-REQ-01 | Deploy script | Variables set, dry run | Prints the build and deploy commands in order and runs none | No error expected |
| E01-REQ-01 | Script inputs | A required variable unset | Stops before any command and names every missing variable | Non-zero exit |
| E01-REQ-01 | No secrets | Search the repository's new files | No key, project id or URL with credentials | Search |
| E01-REQ-03 | Hosted access, join links | After the second deploy | DM `PUBLIC_BASE_URL` equals the web origin | Script prints both URLs |
| E01-REQ-01 | No secrets shipped | Web build step | Only `VITE_SUPABASE_ANON_KEY` is passed; the service-role key never reaches the web build | Script refuses an unset anon key |
| E01-REQ-01 | HTTPS, install, restore, no new member | Deployed site on a phone | See Verify in the story | Manual, by the person |

</frozen-after-approval>

## Code Map

- `services/dm/Dockerfile` -- single image, uvicorn on 8080; `gcloud run deploy --source` builds it. Env names in `services/dm/.env.example`: `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_ANON_KEY`, `PUBLIC_BASE_URL`.
- `apps/web/Dockerfile` -- takes `VITE_DM_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` as build args, nginx on `$PORT`. It builds with empty args without complaint, so the script must check all three first.
- `supabase/config.toml` -- anonymous sign-ins already enabled locally; the hosted project needs the same setting, which goes in the runbook. Migrations apply with `supabase link` and `supabase db push`.
- `deploy/deploy.sh` -- new. Bash, `set -euo pipefail`. Inputs: `GCP_PROJECT`, `GCP_REGION` (default `us-central1`), `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`; optional `DRY_RUN=1`.
- `deploy/cloudbuild-web.yaml` -- new. Builds the web image with the three build args as substitutions.
- `deploy/README.md` -- new. The runbook.
- `deploy/.env.example` -- new. Variable names only, no values. Add `deploy/.env` to `.gitignore`.
- `AGENTS.md` -- one line pointing to `deploy/README.md`.

## Tasks & Acceptance

**Execution:**
- [x] `deploy/deploy.sh` -- check inputs, deploy the DM service, read its URL, build and deploy the web image with that URL, read the web URL, update the DM `PUBLIC_BASE_URL`, print both URLs; `DRY_RUN=1` prints commands only -- E01-REQ-01, E01-REQ-03
- [x] `deploy/cloudbuild-web.yaml` -- Cloud Build step that builds and pushes the web image with the three build args -- E01-REQ-01
- [x] `deploy/README.md` -- runbook: prerequisites, hosted Supabase project (region, anonymous sign-ins on, `db push`), Google Cloud APIs and billing, variables, run the script, the phone check, how to update -- E01-REQ-01
- [x] `deploy/.env.example`, `.gitignore`, `AGENTS.md` -- variable names, ignore `deploy/.env`, point to the runbook -- housekeeping

**Acceptance Criteria:**
- E01-REQ-01: WHEN a required variable is unset, the deploy script shall exit non-zero before running any command.
- E01-REQ-01: The deploy script shall pass the web build the anon key and no service-role key.
- E01-REQ-03: WHEN the script finishes, the DM service `PUBLIC_BASE_URL` shall equal the web service origin.

## Implementation Notes

- 2026-12-16: `deploy/deploy.sh`, `deploy/cloudbuild-web.yaml`, `deploy/README.md`, `deploy/.env.example`, `.gitignore` and `AGENTS.md` added. Checked with `bash -n`, an empty-environment run (exit 1, names all four variables) and `DRY_RUN=1` with dummy values (five commands in order, none run). `shellcheck` is not installed. No `gcloud` or `supabase` command was run against any account.
- Review patches added `.gcloudignore` files in `apps/web` and `services/dm` (gcloud ignores `.dockerignore`), so local `.env` files stay out of the upload.

## Plan Change Log

## Review Triage Log

Quick review, one pass. 6 patched, 2 rejected, 1 deferred.

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| `run` printed the service-role key on every run | medium | patch | Command echo included `SUPABASE_SERVICE_ROLE_KEY=...`. The echo now masks it; a dry run with a test key prints `***`. |
| An empty DM or web URL read is not rejected | medium | patch | An empty value would be baked into the web build or set as `PUBLIC_BASE_URL`. Added `need_url` after both reads. |
| A re-run resets `PUBLIC_BASE_URL` to the placeholder, breaking CORS until step 4 | medium | patch | Step 1 used `--set-env-vars` with the placeholder. A re-run now reuses the existing web origin; first runs still use the placeholder. |
| The Artifact Registry repo exists only after the first source deploy | low | patch | The order already works; the README now says step 1 creates the repo. |
| `gcloud builds submit` and `--source` upload local files (gcloud ignores `.dockerignore`) | low | patch | Added `.gcloudignore` in `apps/web` and `services/dm`. A local `.env` is kept out of the upload. |
| `deploy/.env` sourced as shell and overrides the environment | low | patch | Wording and `.env.example` now say the file wins and values with spaces need quotes. |
| No `gcloud` or URL-format check | low | rejected | The shell's "command not found" is clear, and a bad URL fails at the first deploy. |
| Phone check lacks detail for restore and no new member | low | patch | README phone check expanded: manifest URL, each member listed once, join link from the create screen, fresh profile. |
| `AGENTS.md` hosting line sits outside the managed block | low | deferred | The fix edits an agent-context file. Recorded in `deferred-work.md`. |

## Design Notes

The URLs depend on each other: the web build bakes in the DM URL, and the DM service needs the web origin. Order: deploy the DM service with a placeholder `PUBLIC_BASE_URL`, read its URL, build and deploy the web image with it, read the web URL, then update the DM service's `PUBLIC_BASE_URL`. Read URLs with `gcloud run services describe NAME --format='value(status.url)'`. Deploy both services with `--allow-unauthenticated`, since players have no Google accounts. A re-run is safe: it redeploys both and resets `PUBLIC_BASE_URL`.

## Verification

**Commands:**
- `bash -n deploy/deploy.sh` -- expected: no output
- `shellcheck deploy/deploy.sh` -- expected: no findings (skip if not installed)
- `env -i bash deploy/deploy.sh` -- expected: non-zero exit, names every missing variable, runs no `gcloud`
- `DRY_RUN=1` with dummy variables, `bash deploy/deploy.sh` -- expected: prints the commands in order, runs none
- `grep -rniE 'eyJ|sb_secret|service_role.?key *=' deploy/` -- expected: no real key (names only)

**Manual checks (if no CLI):**
- The person follows the runbook, runs the script and does the phone check in the story's Verify. The build cannot do this.
