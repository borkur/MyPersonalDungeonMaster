# Hosting on Cloud Run

Hosts the DM service and the web app on Google Cloud Run, with a hosted Supabase project. Players open the web URL on a phone and install it.

## You do (once)

1. **Hosted Supabase project.** Create a free project at supabase.com. Pick a region near `us-central1`.
2. **Sign-in by email link.** Dashboard, Authentication, Sign In / Providers: keep "Email" on and turn "Allow anonymous sign-ins" **off**. The app signs in only by email link, and the DM service refuses any anonymous user's token. Local `supabase/config.toml` already has anonymous sign-ins off.
   - The Supabase built-in mail sender is heavily rate limited (a few emails an hour) and meant for trying things out. For real players, set a custom SMTP sender under Authentication, Emails, SMTP Settings (check the current Supabase docs for the limits and the steps).
   - After the deploy script prints the web address, set Authentication, URL Configuration: **Site URL** = the web address (for example `https://web-xxxx-uc.a.run.app`), and under **Redirect URLs** add the web address and `<web address>/join/*`. Without these the email link lands on the wrong page or is refused.
3. **Apply migrations.** From the repository root:
   ```
   supabase login
   supabase link --project-ref <your-project-ref>
   supabase db push --remote
   supabase migration list --remote
   ```
   Without `--remote`, recent Supabase CLI versions target the local stack, not your project. Check the "Target:" line names your hosted project. After the push, every local migration must show a matching remote entry; a missing one means joining fails with "Storage is unavailable".
4. **Keys.** Dashboard, Project Settings, API: copy the project URL, the anon key and the service-role key.
5. **Google Cloud.** Use your existing project with billing enabled. Install and sign in to `gcloud`, then:
   ```
   gcloud auth login
   gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com --project <your-project-id>
   ```
6. **Variables.** `cp deploy/.env.example deploy/.env` and fill in `GCP_PROJECT`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `ANTHROPIC_API_KEY` and `EXTRACTOR_MODEL` (the DM service needs a key and a model id for the extractor tier; it refuses to start without them). Also set `NARRATOR_MODEL`, the model id for the narrator tier that writes the DM's opening scene. It is optional: the script only warns when it is empty, and then the service starts but starting a session returns a 503 error. Also set `CREATOR_ALLOWLIST`, a comma-separated list of the emails allowed to create a table (compared ignoring case). It is optional for the script, which only warns when it is empty, but then no one can create a table on the deployed service. People not on the list can still join a table by its link. Also optionally set `ADMIN_EMAILS`, a comma-separated list of the site owner's emails (ignoring case, confirmed email required); those accounts see an Admin link in the web app with a read-only view of every table and what the DM sees and a log of every model decision (stored in `dm_decision`, readable only by the service role and so only through that view). The log holds the model's inputs and outputs, including every judged table message whatever the verdict (those were posted to the whole table), and never a whisper or a private side-chat question. Unset means nobody. Optionally set `SESSION_SPEND_CEILING` (dollars per session, default 5.00), `TURN_CALL_CAP` (model calls per press of the DM's turn, default 3) and the per-million-token prices `NARRATOR_INPUT_PRICE`, `NARRATOR_OUTPUT_PRICE`, `EXTRACTOR_INPUT_PRICE`, `EXTRACTOR_OUTPUT_PRICE`. With the prices unset cost counts as zero, so only the call cap limits spend; the script and the service warn. **Verify:** set the prices and a ceiling of a few cents, start a session, press the DM's turn until the DM posts that the session reached its spending limit, then end the session as the creator and confirm the DM's turn returns an error. `GCP_REGION` defaults to `us-central1`. `deploy/.env` is git-ignored.

The DM service takes its Supabase keys as plain Cloud Run environment variables (no Secret Manager).

## Run the script

Preview first; this prints every command and runs none:

```
DRY_RUN=1 bash deploy/deploy.sh
```

Then deploy:

```
bash deploy/deploy.sh
```

If a variable is missing the script stops before any command and names each one.

## The script does

1. Deploys the DM service (`gcloud run deploy --source services/dm`, unauthenticated) with the Supabase and model variables and a placeholder `PUBLIC_BASE_URL` (the existing web origin on a re-run) and `CORS_ORIGINS` set to the web service's other Cloud Run address. It passes `--no-cpu-throttling`, so CPU stays allocated after the response while the relevance judge runs in the background (this bills the instance for its whole lifetime, not only request time). This first source deploy also creates the `cloud-run-source-deploy` Artifact Registry repository that step 3 pushes the web image to.
2. Reads the DM service URL.
3. Builds the web image with Cloud Build (`deploy/cloudbuild-web.yaml`), passing `VITE_DM_URL`, `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY`. The service-role key is never passed to the web build.
4. Deploys the web service from that image (unauthenticated, since players have no Google accounts).
5. Reads the web URL.
6. Updates the DM service so `PUBLIC_BASE_URL` equals the web origin (needed for CORS and join links).
7. Prints both URLs.

Cloud Run gives each service two addresses, for example `web-<hash>-uc.a.run.app` and `web-<project number>.us-central1.run.app`. The DM service allows both for the web app, so either works.

## Phone check (you do)

1. Open the printed web URL on a phone. It loads over HTTPS, and `<web URL>/manifest.webmanifest` returns the manifest.
2. Create a table and name yourself. Install the app: Share, Add to Home Screen (iOS), or the install prompt or menu (Android).
3. Close the app fully and reopen it from the home screen icon. The same table appears with each member listed once, so no new member was added.
4. Copy the join link from the create screen, open it on a second device, join with another name, and confirm both members show with no browser errors. Then reopen the first phone and see both names.
5. Open the web URL in a browser profile that never joined and see the create screen.

## Update

Re-run `bash deploy/deploy.sh`. It redeploys both services and keeps `PUBLIC_BASE_URL` on the existing web origin. Run `supabase db push --remote` first when migrations changed, and check `supabase migration list --remote`.

## Verify the creator allowlist (manual, once after deploy)

1. Check the `dm` service has the variable: `gcloud run services describe dm --region <region> --format='value(spec.template.spec.containers[0].env)'` shows `CREATOR_ALLOWLIST`. To change it later, `gcloud run services update dm --region <region> --update-env-vars "^|^CREATOR_ALLOWLIST=a@x.com,b@y.org"` (the `^|^` makes `|` the separator so the commas stay in the value).
2. Sign in on the web URL with a listed email, create a table, and see the join link.
3. Sign in with an email that is not listed and create a table: the app says "Creating a table is by invitation." and shows no table.
4. With that unlisted account, open a valid join link: it joins as a member.

## Verify sign-in (manual, once after deploy)

1. Open the web address in a private window: the sign-in screen shows, with no table data.
2. Enter your email, open the emailed link: you land signed in and see the create-table screen. Reopen the app: still signed in.
3. Open a join link in a second profile signed out: it asks to sign in; after the emailed link you land on that join screen.
4. Reuse an old link: the sign-in screen shows an error with the form for a new link.
5. Anonymous refusal: `curl -s -X POST "$SUPABASE_URL/auth/v1/signup" -H "apikey: $SUPABASE_ANON_KEY" -H 'Content-Type: application/json' -d '{}'` returns an error, not a token. A browser profile that was signed in anonymously before this change is shown the sign-in screen, and the DM service answers 401 to its old token.
