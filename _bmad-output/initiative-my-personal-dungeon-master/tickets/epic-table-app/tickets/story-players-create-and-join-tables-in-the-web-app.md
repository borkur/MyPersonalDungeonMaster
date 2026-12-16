---
id: 4
type: story
title: "Players create and join tables in the web app"
parent: epic-table-app
covers: [E01-REQ-02, E01-REQ-03, E01-REQ-04, E01-REQ-05]
okrs: [OKR-1]
invariants: []
context: [_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md]
after: [2]
refined: true
hitl: false
risk: medium
---

# Players create and join tables in the web app

## Description

A player creates a table in the web app and shares the join link. Others open the link, enter a display name and see who is at the table. This is the first web screen; it runs locally against the DM service and local Supabase.

## Requirements

- **E01-REQ-02 — Create table:** WHEN a player submits a table name, the web app shall send a create-table request to the DM service.
- **E01-REQ-02 — Show link:** WHEN the DM service creates the table, the web app shall show the join link.
- **E01-REQ-02 — Create failure:** IF the create-table request fails, THEN the web app shall show an error and no link.
- **E01-REQ-03 — Open link:** WHEN a player opens a join link, the web app shall sign the player in anonymously.
- **E01-REQ-03 — Join:** WHEN a player submits a display name on a join link, the web app shall send a join request to the DM service.
- **E01-REQ-03 — Members list:** WHEN a join succeeds, the web app shall show the display name of every member of the table.
- **E01-REQ-04 — Name prompt:** WHEN a player opens a valid join link, the web app shall ask for a display name before joining.
- **E01-REQ-04 — Name bounds:** IF the display name is empty or longer than 50 characters, THEN the web app shall show an error and send no join request.
- **E01-REQ-05 — Invalid link:** IF the DM service reports no table for the link, THEN the web app shall show an invalid-link error.
- **E01-REQ-05 — No member added:** IF a join fails, THEN the web app shall show the members list unchanged and add no member.
- **E01-REQ-05 — Service down:** IF the DM service is unreachable, THEN the web app shall show an error and keep the entered name.
- **E01-REQ-03 — Browser access:** The DM service shall accept browser requests from the configured web app origin.

## Invariants & Boundaries

- Binding invariants: none from the initiative.
- Must not change: the web app holds only the anon key and writes no game table (AD-1); the DM service's create and join behavior.
- Out of scope: installing the app and restoring membership on reopen (story 3), hosting, any in-session play, revoking a link.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-02 Create | Submit the name "Dragon's Rest" | Join link shown | Component test with a stubbed service |
| E01-REQ-02 Create failure | Service returns an error | Error shown, no link | Component test |
| E01-REQ-03 Join | Open a link, enter "Ayla" | Ayla appears in the members list | Component test, then the manual Verify below |
| E01-REQ-04 Name bounds | Empty name, then 51 characters | Error, no join request sent | Component test |
| E01-REQ-05 Invalid link | A link to no table | Invalid-link error | Component test |
| E01-REQ-05 Service down | Service unreachable | Error, name kept | Component test |
| E01-REQ-03 Browser access | Browser preflight from the web origin | Request allowed | Service test; other origins refused |

Verify: Start local Supabase, the DM service and the web app. In one browser profile create a table and copy the link. In a second profile open the link, enter a name and see both members. Open a link with a made-up table id and see an error.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-app/epic-table-app.md`, section Requirements
- architecture — `_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md`, AD-1, AD-8, AD-9
- built before — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-app/tickets/story-a-player-joins-a-table-by-link-and-only-members-can-read-it.md`, section Requirements

## Notes

- Assumption: React, TypeScript and Vite per the architecture spine; no UX design exists, so the builder keeps screens minimal: one create form, one join form, one members list.
- Assumption: the members list is read through the anon-key client under the member's own token (row-level security), not through the DM service.
- Assumption: the join link path is `/join/<table id>`, as the DM service already builds it.
