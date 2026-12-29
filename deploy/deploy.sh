#!/usr/bin/env bash
# Deploys the DM service and the web app to Cloud Run and points each at the other.
# Reads every value from the environment or deploy/.env (the file wins). Holds no secret or project id.
# DRY_RUN=1 prints the commands and runs none.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(dirname "$here")"

if [[ -f "$here/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  . "$here/.env"
  set +a
fi

GCP_REGION="${GCP_REGION:-us-central1}"
DRY_RUN="${DRY_RUN:-}"
DM_SERVICE="${DM_SERVICE:-dm}"
WEB_SERVICE="${WEB_SERVICE:-web}"

missing=()
for v in GCP_PROJECT SUPABASE_URL SUPABASE_ANON_KEY SUPABASE_SERVICE_ROLE_KEY ANTHROPIC_API_KEY EXTRACTOR_MODEL; do
  [[ -n "${!v:-}" ]] || missing+=("$v")
done
if ((${#missing[@]})); then
  echo "Missing required variables: ${missing[*]}" >&2
  echo "Set them in the environment or in deploy/.env (see deploy/.env.example)." >&2
  exit 1
fi

# Optional. Only these emails can create a table; with none, no one can. Comma-separated.
CREATOR_ALLOWLIST="${CREATOR_ALLOWLIST:-}"
if [[ -z "${CREATOR_ALLOWLIST//[[:space:],]/}" ]]; then
  echo "WARNING: CREATOR_ALLOWLIST is empty, so no one can create a table on the deployed service." >&2
fi

# Optional. Emails that may open the read-only admin view; with none, nobody can. Comma-separated.
ADMIN_EMAILS="${ADMIN_EMAILS:-}"

# Optional. The narrator-tier model id; with none, the service starts but no session can start.
NARRATOR_MODEL="${NARRATOR_MODEL:-}"
if [[ -z "${NARRATOR_MODEL// /}" ]]; then
  echo "WARNING: NARRATOR_MODEL is empty, so no session can start on the deployed service." >&2
fi

# Optional. Spend limits and per-million-token prices; empty values use the service defaults
# (ceiling $5.00, 3 calls per turn, prices unset so cost counts as zero).
SESSION_SPEND_CEILING="${SESSION_SPEND_CEILING:-}"
TURN_CALL_CAP="${TURN_CALL_CAP:-}"
NARRATOR_INPUT_PRICE="${NARRATOR_INPUT_PRICE:-}"
NARRATOR_OUTPUT_PRICE="${NARRATOR_OUTPUT_PRICE:-}"
EXTRACTOR_INPUT_PRICE="${EXTRACTOR_INPUT_PRICE:-}"
EXTRACTOR_OUTPUT_PRICE="${EXTRACTOR_OUTPUT_PRICE:-}"
if [[ -z "${NARRATOR_INPUT_PRICE// /}" || -z "${NARRATOR_OUTPUT_PRICE// /}" || -z "${EXTRACTOR_INPUT_PRICE// /}" || -z "${EXTRACTOR_OUTPUT_PRICE// /}" ]]; then
  echo "WARNING: a model price is empty, so its calls cost zero and only TURN_CALL_CAP limits spend." >&2
fi

# Print every command; run it unless this is a dry run.
run() {
  local line
  line="$(printf ' %q' "$@")"
  # Never print the service-role key or the model API key.
  line="${line//"$SUPABASE_SERVICE_ROLE_KEY"/***}"
  echo "+${line//"$ANTHROPIC_API_KEY"/***}"
  if [[ -z "$DRY_RUN" ]]; then
    "$@"
  fi
}

# Print a service URL, or a placeholder on a dry run.
service_url() {
  if [[ -n "$DRY_RUN" ]]; then
    echo "https://$1-PLACEHOLDER.run.app"
  else
    gcloud run services describe "$1" --project "$GCP_PROJECT" --region "$GCP_REGION" \
      --format='value(status.url)'
  fi
}

# Fail on an empty URL: it would be baked into the web build or the DM service.
need_url() {
  [[ -n "$2" ]] || { echo "Could not read the $1 service URL; stopping." >&2; exit 1; }
}

common=(--project "$GCP_PROJECT" --region "$GCP_REGION")
image="${GCP_REGION}-docker.pkg.dev/${GCP_PROJECT}/cloud-run-source-deploy/${WEB_SERVICE}"

# Cloud Run serves each service at two addresses. The web app can be opened at either, so the
# DM service must allow both origins: PUBLIC_BASE_URL (as gcloud reports it) and the
# project-number form, https://<service>-<project number>.<region>.run.app.
if [[ -n "$DRY_RUN" ]]; then
  project_number="PROJECTNUMBER"
else
  project_number="$(gcloud projects describe "$GCP_PROJECT" --format='value(projectNumber)')"
fi
[[ -n "$project_number" ]] || { echo "Could not read the project number; stopping." >&2; exit 1; }
cors_origins="https://${WEB_SERVICE}-${project_number}.${GCP_REGION}.run.app"

# On a re-run the web service already exists: keep its origin so CORS and join links stay valid.
existing_web_url=""
if [[ -z "$DRY_RUN" ]]; then
  existing_web_url="$(gcloud run services describe "$WEB_SERVICE" "${common[@]}" \
    --format='value(status.url)' 2>/dev/null || true)"
fi
initial_base_url="${existing_web_url:-https://placeholder.invalid}"

echo "== 1. Deploy the DM service (PUBLIC_BASE_URL: $initial_base_url)"
# CPU stays allocated after the response: the relevance judge runs in the background after the 201.
run gcloud run deploy "$DM_SERVICE" "${common[@]}" --source "$root/services/dm" \
  --allow-unauthenticated --no-cpu-throttling \
  --set-env-vars "^|^SUPABASE_URL=${SUPABASE_URL}|SUPABASE_ANON_KEY=${SUPABASE_ANON_KEY}|SUPABASE_SERVICE_ROLE_KEY=${SUPABASE_SERVICE_ROLE_KEY}|ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}|EXTRACTOR_MODEL=${EXTRACTOR_MODEL}|NARRATOR_MODEL=${NARRATOR_MODEL}|PUBLIC_BASE_URL=${initial_base_url}|CORS_ORIGINS=${cors_origins}|CREATOR_ALLOWLIST=${CREATOR_ALLOWLIST:-}|ADMIN_EMAILS=${ADMIN_EMAILS}|SESSION_SPEND_CEILING=${SESSION_SPEND_CEILING}|TURN_CALL_CAP=${TURN_CALL_CAP}|NARRATOR_INPUT_PRICE=${NARRATOR_INPUT_PRICE}|NARRATOR_OUTPUT_PRICE=${NARRATOR_OUTPUT_PRICE}|EXTRACTOR_INPUT_PRICE=${EXTRACTOR_INPUT_PRICE}|EXTRACTOR_OUTPUT_PRICE=${EXTRACTOR_OUTPUT_PRICE}"
dm_url="$(service_url "$DM_SERVICE")"
need_url DM "$dm_url"
echo "DM URL: $dm_url"

echo "== 2. Build the web image (anon key only)"
run gcloud builds submit "$root/apps/web" "${common[@]}" \
  --config "$here/cloudbuild-web.yaml" \
  --substitutions "_IMAGE=${image},_VITE_DM_URL=${dm_url},_VITE_SUPABASE_URL=${SUPABASE_URL},_VITE_SUPABASE_ANON_KEY=${SUPABASE_ANON_KEY}"

echo "== 3. Deploy the web service"
run gcloud run deploy "$WEB_SERVICE" "${common[@]}" --image "$image" --allow-unauthenticated
web_url="$(service_url "$WEB_SERVICE")"
need_url web "$web_url"
echo "Web URL: $web_url"

echo "== 4. Point the DM service at the web origin"
run gcloud run services update "$DM_SERVICE" "${common[@]}" \
  --update-env-vars "PUBLIC_BASE_URL=${web_url},CORS_ORIGINS=${cors_origins}"

echo
echo "DM service:  $dm_url"
echo "Web app:     $web_url"
echo "DM PUBLIC_BASE_URL is set to $web_url"
