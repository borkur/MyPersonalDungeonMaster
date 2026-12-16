---
id: 2
type: story
title: "The creator manages the table's join link"
parent: epic-table-channels
covers: [E02-REQ-24, E02-REQ-25, E02-REQ-26, E02-REQ-27, E02-REQ-28, E02-REQ-29, E02-REQ-30, E02-REQ-31]
okrs: [OKR-1]
context: [_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md]
after: [1]
refined: false
hitl: false
risk: medium
---

# The creator manages the table's join link

## Description

The table's creator revokes the join link, gets a new one, and closes or opens the table to new guests. Existing members keep their access.

## Requirements

- **E02-REQ-24 — Link token:** WHEN the DM service creates a table, it shall return a join link that carries a revocable token.
- **E02-REQ-24 — Revoke the link:** WHEN the table's creator revokes the join link, the DM service shall invalidate it and issue a new one.
- **E02-REQ-24 — Show the new link:** WHEN the creator revokes the link, the web app shall show the creator the new link.
- **E02-REQ-25 — Revoked link:** IF a join request uses a revoked link, THEN the DM service shall add no member and return an invalid-link error.
- **E02-REQ-25 — Invalid-link error:** IF the DM service reports an invalid link, THEN the web app shall show an invalid-link error.
- **E02-REQ-26 — Close the table:** WHEN the table's creator closes the table to new guests, the DM service shall refuse join requests from people who are not members.
- **E02-REQ-27 — Closed table:** IF a player opens the link of a closed table, THEN the web app shall show a closed-table error and add no member.
- **E02-REQ-28 — Open again:** WHEN the table's creator opens a closed table, the DM service shall accept join requests again.
- **E02-REQ-29 — Creator only:** IF a member other than the creator revokes the link, closes the table or opens it, THEN the DM service shall refuse and change nothing.
- **E02-REQ-30 — Link controls:** The web app shall show the link controls to the table's creator only.
- **E02-REQ-31 — Members keep access:** WHEN the creator revokes the link or closes the table, the DM service shall keep every existing member's access.
- **E02-REQ-31 — Rename still works:** WHEN a member of a closed table submits a new display name, the DM service shall accept it.

## Invariants & Boundaries

- Binding invariants: none from the initiative.
- Must not change: the web app writes no game table (AD-1); reads stay keyed on membership (AD-2, AD-8), so existing members still read the table after a revoke or close; the display-name bounds and the error shape from stories 1.2 and 1.4.
- Out of scope: removing a member, deleting a table, link expiry, several links per table, accounts, telling members the link changed.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E02-REQ-24 Link token | Create a table | The join link carries a token, not the table id | Unit and integration tests |
| E02-REQ-24 Revoke | The creator revokes | A new link is returned and shown; the old token is invalid | Integration and component tests |
| E02-REQ-25 Revoked link | Join with the old token | Invalid-link error, no member added | Integration and component tests |
| E02-REQ-26 Close | The creator closes; a new guest joins with the current link | Refused, no member added | Integration test |
| E02-REQ-27 Closed table | A player opens the closed table's link | Closed-table error shown, no member added | Component test |
| E02-REQ-28 Open again | The creator opens the table; the guest joins | Joined | Integration test |
| E02-REQ-29 Creator only | Another member revokes, closes or opens | Refused, nothing changed | Integration test |
| E02-REQ-30 Link controls | The creator and another member view the table | Controls shown to the creator only | Component test |
| E02-REQ-31 Members keep access | Revoke, then close | Existing members still read the table; a member renames on the closed table | Integration test |

Verify: Run local Supabase, the DM service and the web app. As the creator, copy the link and revoke it, then open the old link in a second profile and see the invalid-link error. Open the new link and join. Close the table and see a third profile refused with the closed-table message, then open it again and join. Check the second profile still sees the table throughout, and shows no link controls.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-channels/epic-table-channels.md`, section Requirements
- architecture — `_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md`, AD-1, AD-2, AD-8
- built before — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-app/tickets/story-a-player-joins-a-table-by-link-and-only-members-can-read-it.md`, section Requirements

## Notes

- Assumption: join links that carry the bare table id stop working when this story lands (epic decision, 2026-12-16). This supersedes the table-id link in E01-REQ-03 and E01-REQ-05.
- Assumption: the creator is the member recorded as the table's creator (`created_by`).
- Assumption: revoking always issues a new link; the old one cannot be restored. Closing and opening leave the link unchanged.
- Assumption: a closed table returns a closed-table error to a non-member holding the current link, and an invalid-link error for a revoked link.
- Assumption: the CORS settings may need methods beyond POST and GET; the builder decides.
- Risk: medium — this changes the join contract that stories 1.2 and 1.4 built. Check beyond the criteria: a member who joined before the change still reopens at the root and sees the table.
