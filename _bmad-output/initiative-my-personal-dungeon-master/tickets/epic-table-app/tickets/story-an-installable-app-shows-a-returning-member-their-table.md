---
id: 3
type: story
title: "An installable app shows a returning member their table"
parent: epic-table-app
covers: [E01-REQ-01, E01-REQ-07]
okrs: [OKR-1]
invariants: []
context: [_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md]
after: [4]
refined: true
hitl: false
risk: low
---

# An installable app shows a returning member their table

## Description

The web app meets browser installability criteria, and a member who reopens it on the same device lands straight in their table. Built and checked locally against local Supabase; hosting is story 5.

## Requirements

- **E01-REQ-01 — Manifest:** The web app shall serve a web app manifest with a name, icons and a standalone display mode.
- **E01-REQ-01 — Service worker:** The web app shall register a service worker so the browser offers installation.
- **E01-REQ-01 — Web image:** The web app shall build as one container image that serves the built site over HTTP.
- **E01-REQ-07 — Find the table:** WHEN a member opens the app at its root, the web app shall look up the tables that member belongs to.
- **E01-REQ-07 — Restore:** WHEN the lookup finds the member's table, the web app shall show that table's name and every member's display name.
- **E01-REQ-07 — No table:** IF the lookup finds no table, THEN the web app shall show the create-table screen.
- **E01-REQ-07 — Lookup failure:** IF the lookup fails, THEN the web app shall show an error and offer to try again.
- **E01-REQ-07 — Same session:** The web app shall reuse the stored anonymous session on reopen and create no new user.

## Invariants & Boundaries

- Binding invariants: none from the initiative.
- Must not change: the web app holds only the anon key and writes no game table (AD-1); the create and join screens from story 4; the DM service's create and join behavior.
- Out of scope: hosting and HTTPS (story 5), restoring on a new device or after clearing browser data (epic decision, 2026-12-15), offline play, several tables per member, any in-session play.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-01 Manifest | Build the web app | Manifest with name, icons and standalone display is in the output | Build output check |
| E01-REQ-01 Service worker | Serve the built app on localhost | A service worker registers and the browser reports the app installable | Browser check |
| E01-REQ-01 Web image | Build and run the image | Built site served on the configured port | `docker build` and a local request |
| E01-REQ-07 Restore | Session is a member of "Dragon's Rest" | Table name and member names shown | Component test with a stubbed lookup |
| E01-REQ-07 No table | Session belongs to no table | Create-table screen shown | Component test |
| E01-REQ-07 Lookup failure | The lookup fails | Error with a retry control | Component test |
| E01-REQ-07 Same session | A stored session exists | No new anonymous sign-in | Unit test |

Verify: Run local Supabase, the DM service and the built web app. Create a table in one browser profile and join it from a second. Close and reopen the first profile's tab at the root and see the same table and members, with no new member. In a fresh profile, see the create screen. In Chrome, see the install option.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-app/epic-table-app.md`, section Requirements
- architecture — `_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md`, AD-8, AD-9, AD-12
- built before — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-app/tickets/story-players-create-and-join-tables-in-the-web-app.md`, section Requirements

## Notes

- Decision: 2026-12-16 — on reopen the member goes straight to their one table, as the epic assumes one table per member in v1. Owner's choice.
- Assumption: the lookup reads the member's own rows through the anon-key client under their session (row-level security), filtering on their user id. Story 2 already lets members read their tables and members.
- Assumption: a Vite PWA plugin supplies the manifest and service worker (architecture spine); icons are simple placeholders until a design exists. No UX design exists, so the builder keeps the restored table screen to a name and a members list.
- Assumption: the web image takes its `VITE_*` values at build time and holds only the anon key.
