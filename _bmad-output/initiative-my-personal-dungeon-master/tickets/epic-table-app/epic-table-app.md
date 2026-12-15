---
tracker_id: ""
type: epic
title: "A group installs the app, joins one table and finds it saved"
parent: initiative-my-personal-dungeon-master
covers: [CAP-6]
okrs: [OKR-1]
invariants: []
sources:
  - _bmad-output/initiative-my-personal-dungeon-master/initiative-my-personal-dungeon-master.md
companions:
  - _bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md
after: []
refined: true
risk: low
---

# A group installs the app, joins one table and finds it saved

## Description

The installable web app and its cloud storage, enough for a group to share one table that persists between visits. It is the walking skeleton every later epic stands on. Players join by link, with no account, as set by AD-8 in the architecture spine.

## Outcome

A group of 3-4 players installs the web app, joins the same table by link, and finds it unchanged after closing and reopening.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | A group of 3-4 players finishes a session and asks to play again | None | One group does it | Not set | Not set | Owner asks the group after the session | Unsliced |

## Requirements

- **E01-REQ-01 — Installable:** The app shall meet browser installability criteria so a player can add it to a device's home screen.
- **E01-REQ-02 — Create table:** WHEN a player creates a table, the app shall create the table and a join link.
- **E01-REQ-03 — Join by link:** WHEN a player opens a valid table link, the app shall sign the player in without an account and add them as a member.
- **E01-REQ-04 — Display name:** WHEN a player joins a table, the app shall ask the player for a display name.
- **E01-REQ-05 — Invalid link:** IF a table link is invalid, THEN the app shall show an error and add no member.
- **E01-REQ-06 — Cloud persistence:** The app shall store each table and its members in cloud storage.
- **E01-REQ-07 — Restore on reopen:** WHEN a member reopens the app on the same device, the app shall restore their table and membership.
- **E01-REQ-08 — Members only:** The database shall return a table's data only to members of that table.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| Unsliced | Stories are planned after this refinement is approved | E01-REQ-01 to E01-REQ-08 | None | OKR-1 |

## Done when

- Three or four players install the app on their devices and join one table by link (E01-REQ-01, E01-REQ-03).
- Closing and reopening the app restores the table and each member's place in it (E01-REQ-07).
- A person without the link cannot read the table's data (E01-REQ-08).
- A bad link shows an error and adds nobody (E01-REQ-05).

## Boundaries

- Non-goal: any in-session play, which starts in epic-table-channels and epic-scene-play.
- Non-goal: user accounts, which are in the backlog.
- Touch point: row-level access rules — membership-based reads; owner: epic-table-channels extends them for whispers.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/initiative-my-personal-dungeon-master.md`, section Capabilities (CAP-6)
- architecture — `_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md`, AD-2, AD-8, AD-9, AD-12

## Notes

- Decision: 2026-12-15 — hobby stakes, so no epic PRD. Derived from the initiative, the architecture spine, and the owner's confirmations: players join by link, accounts are backlog.
- Assumption: Any player can create a table and becomes its first member.
- Assumption: A member enters a display name when joining.
- Assumption: v1 has no hard member cap; 3-4 players is the target.
- Open question: Can a player rejoin as the same member after clearing browser data or on another device? Owner: Borkur.
- Open question: Can a table link be revoked or a table closed? Owner: Borkur.
