---
id: 3
type: story
title: "Members whisper privately to chosen players or the DM"
parent: epic-table-channels
covers: [E02-REQ-07, E02-REQ-08, E02-REQ-09, E02-REQ-10, E02-REQ-11]
okrs: [OKR-1]
invariants: [INV-5]
context: [_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md]
after: [1, 2]
refined: false
hitl: false
risk: high
---

# Members whisper privately to chosen players or the DM

## Description

On story 1's messages, a member sends a whisper to chosen members or to the DM alone, and only those people ever see it.

## Requirements

- **E02-REQ-07 — Whisper to members (INV-5):** WHEN a member sends a whisper naming one or more members, the DM service shall store it visible only to the sender and those members.
- **E02-REQ-07 — Whisper form:** WHEN a member chooses recipients and submits a whisper, the web app shall send it to the DM service with the member's token.
- **E02-REQ-07 — Whisper bounds:** IF a whisper is empty or longer than 2000 characters, THEN the DM service shall store nothing and return an error.
- **E02-REQ-07 — Whisper sender:** IF the sender is not a member of the table, THEN the DM service shall store nothing and return an error.
- **E02-REQ-08 — Whisper to the DM (INV-5):** WHEN a member sends a whisper naming no member, the DM service shall store it visible only to that member and the DM.
- **E02-REQ-09 — Bad recipient:** IF a whisper names a person who is not a member of the table, THEN the DM service shall store nothing and return an error.
- **E02-REQ-10 — Whisper reads (INV-5):** The database shall return a whisper only to its sender and the members it names.
- **E02-REQ-10 — DM-only reads (INV-5):** The database shall return a whisper to the DM alone to its sender and to no other member.
- **E02-REQ-10 — Outsiders (INV-5):** The database shall return no whisper to a caller who is not a member of the table.
- **E02-REQ-11 — Whisper display:** WHEN a member receives a whisper, the web app shall show it apart from the shared area with its sender and recipients.
- **E02-REQ-11 — Live whisper:** WHEN a whisper is stored, the web app shall show it to its recipients without a reload.
- **E02-REQ-11 — Realtime under row-level security (test):** An automated test shall subscribe as two members and an outsider and show that a table message and the DM's-turn flag reach every member, a whisper reaches only its recipients, and nothing reaches the outsider. This also covers the `message` and `game_table` Realtime publication from story 1.
- **E02-REQ-11 — Auth reply guard:** IF Supabase Auth answers a token check with a non-JSON body, THEN the DM service shall return the storage-unavailable error and not an unhandled 500 (`SupabaseTokenVerifier.verify`, `tables.py`).

## Invariants & Boundaries

- Binding invariants: `INV-5` (private whispers).
- Must not change: the shared area, the DM's turn and the join behavior from stories 1 and 2; the web app writes no game table (AD-1); visibility is a scope on each row enforced by the database (AD-2); no model call reads a whisper (AD-6).
- Out of scope: the DM replying to a whisper or reading a DM-only whisper (epic-scene-play), relevance judgment of whispers, editing or recalling a whisper, naming groups of recipients, searching whispers.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E02-REQ-07 Whisper to members | A whispers to B at a three-member table | Stored; visible to A and B only | Integration test |
| E02-REQ-07 Bounds and sender | Empty, 2001 characters, a non-member sender | Error, nothing stored | Unit and integration tests |
| E02-REQ-08 Whisper to the DM | A whispers with no recipient | Stored; visible to A only among members | Integration test |
| E02-REQ-09 Bad recipient | A names a user who is not a member | Error, nothing stored | Integration test |
| E02-REQ-10 Whisper reads | C reads all messages; the anon key alone reads | No whisper content for C or the anon key | Whisper-leak test |
| E02-REQ-10 Live feed | C subscribes to the live feed during A's whisper to B | C receives no whisper payload | Whisper-leak test |
| E02-REQ-11 Display | B receives A's whisper | Shown apart from the shared area with sender and recipients | Component test; the manual Verify |

Verify: Run local Supabase, the DM service and the web app with three profiles at one table (A, B, C). A whispers to B and only A and B see it. A whispers to the DM alone and only A sees it. C's shared area and history show neither.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-channels/epic-table-channels.md`, section Requirements
- architecture — `_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md`, AD-1, AD-2, AD-6, section AI and probabilistic boundaries (whisper-leak test)
- built before — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-channels/tickets/story-members-type-to-the-table-and-hand-the-turn-to-the-dm.md`, section Requirements

## Notes

- Assumption: whispers use the `members` scope value from story 1's enum, with the sender included in the recipients; a whisper to the DM alone uses `dm_only` plus the sender.
- Assumption: the DM service, using the service role, is the only reader of `dm_only` rows; epic-scene-play adds the DM reading them.
- Assumption: the recipient picker lists the table's other members by display name.
- Risk: high — a leak breaks INV-5. Check beyond the criteria: a non-recipient's live subscription and history read are both tested for a whisper payload.
