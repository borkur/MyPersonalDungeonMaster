---
id: 5
type: story
title: "The app is hosted on Cloud Run and installs on a phone"
parent: epic-table-app
covers: [E01-REQ-01, E01-REQ-03, E01-REQ-07]
okrs: [OKR-1]
invariants: []
context: [_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md]
after: [3]
refined: true
hitl: true
risk: medium
---

# The app is hosted on Cloud Run and installs on a phone

## Description

The web app, the DM service and a hosted Supabase project run in the cloud, and the deployed app installs on a phone and restores a returning member's table. A person creates the accounts and projects and runs the first deploy.

## Requirements

- **E01-REQ-01 — Secure origin:** The hosted web app shall be served only over HTTPS.
- **E01-REQ-01 — Installable when hosted:** WHEN a player opens the hosted web app on a phone, the browser shall offer to add it to the home screen.
- **E01-REQ-03 — Hosted browser access:** The hosted DM service shall accept browser requests only from the hosted web app origin.
- **E01-REQ-03 — Join links:** WHEN the hosted DM service creates a table, it shall return a join link on the hosted web app origin.
- **E01-REQ-07 — Restore when hosted:** WHEN a member reopens the installed app on the same phone, the hosted web app shall show their table and members.
- **E01-REQ-07 — No new member:** WHEN a member reopens the installed app, the hosted system shall add no new member.
- **E01-REQ-01 — No secrets shipped:** The hosted web build shall contain the anon key and no service-role key.
- **E01-REQ-01 — Runbook:** The repository shall hold a runbook listing, in order, every step a person runs to host the app.
- **E01-REQ-01 — Deploy script:** The repository shall hold a script that builds both images and deploys them to Cloud Run.
- **E01-REQ-01 — Script inputs:** The deploy script shall read the project id, region and Supabase values from variables and hold no secret.

## Invariants & Boundaries

- Binding invariants: none from the initiative.
- Must not change: the app's behavior from stories 3 and 4; the DM service image stays environment-configured only (AD-12).
- Out of scope: a custom domain, a paid Supabase plan, automated deploys (CI/CD), several environments, any in-session play.
- Person's steps (hitl): create the hosted Supabase project in the chosen region and apply the migrations; enable billing and the Cloud Run, Cloud Build and Artifact Registry APIs in the chosen project; set the script's variables; run the script. The build writes the runbook and script and never touches the accounts.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-01 Secure origin | Request the hosted web app over plain HTTP | Refused or redirected to HTTPS | `curl` against the hosted URL |
| E01-REQ-01 Installable | Open the hosted site on a phone | Browser offers to add to the home screen | Manual check on a phone |
| E01-REQ-03 Hosted access | Preflight from the hosted web origin, then another | First allowed, second refused | `curl` against the hosted service |
| E01-REQ-03 Join links | Create a table on the hosted site | Link starts with the hosted web origin | Manual check |
| E01-REQ-07 Restore | Install, close, reopen from the icon | Same table and members | Manual check on a phone |
| E01-REQ-07 No new member | Reopen as above | Member count unchanged | Manual check |
| E01-REQ-01 No secrets | Search the built web files and image for the service-role key | No match | Search of the build output |
| E01-REQ-01 Runbook | Read the runbook | Every hosting step is listed in order, with commands | Inspection |
| E01-REQ-01 Deploy script | Run the script with its variables unset | It stops and names the missing variables; it holds no key or project id | Run the script, then search it |

Verify: Follow the runbook and run the deploy script. On the hosted site, open it on a phone, create a table, install the app to the home screen, close it fully and reopen it from the icon. The same table and members appear and no new member was added. Open the join link on a second phone and see both members.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-app/epic-table-app.md`, section Requirements
- architecture — `_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md`, AD-8, AD-9, AD-12
- built before — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-app/tickets/story-an-installable-app-shows-a-returning-member-their-table.md`, section Requirements

## Notes

- Decision: 2026-12-16 — hosting is Cloud Run for the web app (an nginx container) and for the DM service, plus a hosted Supabase project. Owner's choice.
- Assumption: `PUBLIC_BASE_URL` on the hosted DM service is the hosted web app's origin, so join links and the CORS origin match.
- Assumption: the free Supabase tier pauses idle projects (architecture spine); the owner accepts that for a first hosted check.
- Risk: medium — the first hosted deploy touches billing, secrets and public URLs. Check beyond the criteria: the repository holds no service-role key and the hosted web build holds only the anon key.
- Decision: 2026-12-16 — the services go in an existing Google Cloud project of the owner's, which the owner names when running the script; the repository holds no project id. Region is us-central1 for Cloud Run and the nearest hosted Supabase region (us-east). Owner's choice; players are further away but cost is lowest.
- Decision: 2026-12-16 — the DM service takes its Supabase keys as plain Cloud Run environment variables, not Secret Manager. Owner's choice for a hobby first deploy; anyone who can view the service config can read them.
- Decision: 2026-12-16 — the build delivers a runbook and a deploy script the owner runs. The script reads every value from variables.
- Deferred from story 4's review: a separate `CORS_ORIGINS` setting if the web app gets several origins, and a CORS test on 500 responses.
- Story 3's web image bakes VITE_* in as build args and builds with empty values without complaint; pass all three, or add a build-time check.
