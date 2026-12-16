---
id: 2
type: story
title: "A player joins a table by link and only members can read it"
parent: epic-table-app
covers: [E01-REQ-03, E01-REQ-04, E01-REQ-05, E01-REQ-08]
okrs: [OKR-1]
invariants: []
context: [_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md]
after: [1]
refined: true
hitl: false
risk: medium
---

# A player joins a table by link and only members can read it

## Description

The DM service adds a player who has the join link as a member of the table, with a display name, and the database returns a table only to its members. It is checked with API calls; the web screens come in story 4.

## Requirements

- **E01-REQ-03 — Join:** WHEN a player with an anonymous-sign-in token joins a stored table, the DM service shall add the player as a member of that table.
- **E01-REQ-03 — No account:** The DM service shall accept the anonymous-sign-in token as proof of identity and require no account.
- **E01-REQ-03 — Join again:** WHEN a member joins their own table again, the DM service shall keep one member row for that player.
- **E01-REQ-03 — Unsigned join:** IF a join request has no valid token, THEN the DM service shall return an error and add no member.
- **E01-REQ-04 — Display name:** WHEN a player joins a table, the DM service shall store the display name sent with the request.
- **E01-REQ-04 — Rename on join:** WHEN a member joins again with a display name, the DM service shall replace their stored display name.
- **E01-REQ-04 — Name required:** IF the display name is empty or longer than 50 characters, THEN the DM service shall return an error and add no member.
- **E01-REQ-05 — Invalid link:** IF the table identifier in the link matches no stored table, THEN the DM service shall return an error and add no member.
- **E01-REQ-05 — Malformed link:** IF the table identifier is not a valid identifier, THEN the DM service shall return the same error as for an unknown table.
- **E01-REQ-05 — Storage failure:** IF the DM service cannot store the member, THEN the DM service shall return an error and add no member.
- **E01-REQ-08 — Members read the table:** WHEN a member queries tables, the database shall return only the tables that player belongs to.
- **E01-REQ-08 — Members read members:** WHEN a member queries members, the database shall return only the members of tables that player belongs to.
- **E01-REQ-08 — Non-member:** WHEN a signed-in player who is not a member queries a table, the database shall return no rows.
- **E01-REQ-08 — Membership is the key:** The database shall grant read access by membership and not by whether the user is anonymous.

## Invariants & Boundaries

- Binding invariants: none from the initiative.
- Must not change: the web app's credentials still write no game table (E01-REQ-06, story 1), and the create-table call keeps its behavior.
- Out of scope: any web screen (story 4), installing the app (story 3), and revoking a link or closing a table.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-03 Join | A second anonymous user joins a stored table with a name | A member row for that user and table | Automated test against local Supabase |
| E01-REQ-03 Join again | The same user joins twice | One member row | Automated test |
| E01-REQ-03 Unsigned join | No token, or a bad token | Error, no member row | Negative test |
| E01-REQ-04 Display name | A join with the name "Ayla" | The member's stored name is "Ayla" | Read the member row |
| E01-REQ-04 Rename on join | A member joins again with a new name | The stored name is the new one | Read the member row |
| E01-REQ-04 Name required | An empty name, and a 51-character name | Error, no member row | Negative test |
| E01-REQ-05 Invalid link | A valid identifier that names no table | Error, no member row | Negative test |
| E01-REQ-05 Malformed link | `not-an-id` | The same error as the unknown table | Negative test |
| E01-REQ-05 Storage failure | Storage is unreachable | Error, no member row | Stop the database and retry |
| E01-REQ-08 Members read | A member queries tables and members with their own token | Only their own tables and those tables' members | Automated test |
| E01-REQ-08 Non-member | A signed-in non-member queries both | No rows | Automated test |
| E01-REQ-08 Membership is the key | An anonymous member queries with their token | Their rows are returned | Automated test |

Verify: Run the DM container against local Supabase and create a table as user A. Join it as user B with a name, then read as B (the table and both members), as a third user C (no rows) and with the anon key alone (no rows). Join with a made-up table id and see an error.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-app/epic-table-app.md`, section Requirements
- architecture — `_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md`, AD-1, AD-2, AD-8
- built before — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-app/tickets/story-a-player-creates-a-table-and-gets-a-join-link.md`, sections Requirements and Notes

## Notes

- Decision: 2026-12-16 — this story is the service and database half of joining; the web screens move to story 4, because story 1 built no web app.
- Decision: 2026-12-16 — joining again by a member keeps one member row and sets the display name they send. This also lets the creator, stored with an empty name by story 1, set one.
- Decision: 2026-12-16 — a link is valid when its table identifier names a stored table. The identifier is not guessable, so holding the link is the right to join. The link has no expiry.
- Decision: 2026-12-16 — a display name is 1 to 50 characters after trimming whitespace.
- Decision: 2026-12-16 — an unknown and a malformed table identifier return the same error, so a caller cannot probe which tables exist.
- Open question: Can a table link be revoked or a table closed? Owner: Borkur. Inherited from the epic; not in this story.
