---
tracker_id: ""
id: 1
type: story
title: "The site owner opens any table and sees what the DM sees"
parent: epic-admin-dm-view
covers: [E17-REQ-01, E17-REQ-02, E17-REQ-03, E17-REQ-04, E17-REQ-05, E17-REQ-06, E17-REQ-07]
okrs: [OKR-1]
invariants: [INV-5, INV-11, INV-12]
context: ["_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md", "_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-admin-dm-view/epic-admin-dm-view.md", "_bmad-output/initiative-my-personal-dungeon-master/deferred-work.md"]
after: []
assignee: ""
refined: true
hitl: true
risk: medium
---

# The site owner opens any table and sees what the DM sees

## Description

A signed-in account on the admin list opens a read-only screen that lists every table and shows, for one table, the context the DM works from. The site owner sets the admin list; every other account is refused.

## Requirements

- **E17-REQ-01 — Admin list:** The DM service shall read the admin emails from the `ADMIN_EMAILS` setting, compared case-insensitively, and treat an unset setting as no admin.
- **E17-REQ-02 — Admin only:** IF the caller has no signed-in non-anonymous account with a confirmed email on the admin list, THEN the DM service shall refuse every DM view request and return nothing.
- **E17-REQ-03 — Table list:** WHEN an admin asks, the DM service shall return every table with its name, creator, member count and whether a session is open.
- **E17-REQ-04 — DM context:** WHEN an admin opens a table, the DM service shall return the characters, the NPC roster, the unanswered kept table talk, the session state and the session's spend and ceiling.
- **E17-REQ-05 — No whispers:** The DM service shall leave every whisper and side-chat message out of the DM view.
- **E17-REQ-06 — Read only:** The DM service shall offer no request that changes anything through the DM view.
- **E17-REQ-07 — Admin screen:** WHEN the signed-in account is on the admin list, the web app shall show a link to the admin screen, and the screen shall list the tables and show the chosen table's view.

## Invariants & Boundaries

- Binding invariants: `INV-5` (private whispers), `INV-11` (accounts only), `INV-12` (admin only).
- Must not change: sign-in, the creator allowlist, and what the DM reads when it replies.
- Out of scope: the decision log (story 2), editing or steering the DM, admin roles per table.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E17-REQ-01 | `ADMIN_EMAILS` unset, then "A@x.com" and caller "a@X.com" | Nobody admin; then admin | Unit test |
| E17-REQ-02 | Member not on the list; anonymous token; unconfirmed email | Refused, no body | Integration test |
| E17-REQ-03 | Admin asks with two tables, one with an open session | Both listed with the right fields | Integration test |
| E17-REQ-04 | Admin opens a table with characters, NPCs and unanswered talk | All returned, matching the DM's own reply input | Integration test |
| E17-REQ-05 | A whisper and a side-chat question exist | Neither appears | Integration test |
| E17-REQ-06 | Any write method on the view paths | Not found or not allowed | Test |
| E17-REQ-07 | Admin and member sign in | Link and screen for the admin only | Component test |

Verify: Set `ADMIN_EMAILS` to your address, sign in and open the admin screen to see all tables; open one and see its characters, NPCs, unanswered talk, session state and spend. Sign in as a non-admin member: no link, and the admin address returns an error. Whisper a secret and see it nowhere.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-admin-dm-view/epic-admin-dm-view.md`, section Requirements
- architecture — `_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md`, AD-1, AD-2

## Notes

- Assumption: the web app learns it is on the admin list from the admin table-list request succeeding; no separate "am I admin" endpoint.
- Assumption: the unanswered talk shown is what the DM's next reply would read, without marking anything answered.
- The site owner's step: set `ADMIN_EMAILS` on the DM service (and in `deploy/.env`).
