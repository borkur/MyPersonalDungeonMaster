# Hosting on Cloud Run

Hosts the DM service and the web app on Google Cloud Run, with a hosted Supabase project. Players open the web URL on a phone and install it.

## You do (once)

1. **Hosted Supabase project.** Create a free project at supabase.com. Pick a region near `us-central1`.
2. **Anonymous sign-ins.** Dashboard, Authentication, Sign In / Providers, turn on "Allow anonymous sign-ins". Local `supabase/config.toml` already has this; the hosted project does not until you set it.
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
6. **Variables.** `cp deploy/.env.example deploy/.env` and fill in `GCP_PROJECT`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `ANTHROPIC_API_KEY` and `EXTRACTOR_MODEL` (the DM service needs a key and a model id for the extractor tier; it refuses to start without them). `GCP_REGION` defaults to `us-central1`. `deploy/.env` is git-ignored.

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
