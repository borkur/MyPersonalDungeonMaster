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
status: done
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
| OKR-1 | A group of 3-4 players finishes a session and asks to play again | None | One group does it | Not set | Not set | Owner asks the group after the session | S1, S2, S3, S4, S5 |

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
| **S1** | A player creates a table and gets a join link | E01-REQ-02, E01-REQ-06 | None | OKR-1 |
| **S2** | A player joins a table by link and only members can read it (service and database) | E01-REQ-03, E01-REQ-04, E01-REQ-05, E01-REQ-08 | None | OKR-1 |
| **S4** | Players create and join tables in the web app | E01-REQ-02, E01-REQ-03, E01-REQ-04, E01-REQ-05 | None | OKR-1 |
| **S3** | An installable app shows a returning member their table (local) | E01-REQ-01, E01-REQ-07 | None | OKR-1 |
| **S5** | The app is hosted on Cloud Run and installs on a phone | E01-REQ-01, E01-REQ-03, E01-REQ-07 | None | OKR-1 |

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
- Decision: 2026-12-15 — v1 restores membership on the same device only. Clearing browser data or using another device creates a new member, and the owner sorts it out by hand. Recovery arrives with accounts.
- Parked: OKR-1 measurement clause — the owner measures OKR-1 by asking the group after a session (initiative decision, 2026-12-15), so no requirement here records it.
- Decision: 2026-12-16 — a table's join link can be revoked, and a table can be closed to new guests. Owner's decision. Moved to epic-table-channels the same day, since the app has no screen yet to manage links; it is not part of this epic's stories 1 to 5.
- Decision: 2026-12-16 — story 2 is cut to the service and database half of joining, and the web screens move to a new story 4, built after story 2 and before story 3. Reason: story 1 built no web app, so story 2's two-device check had no screens to run on.
- Decision: 2026-12-16 — story 3 is split in two. Story 3 builds the installable app and the reopen screen and is checked locally; new story 5 hosts the web app, the DM service and Supabase on Google Cloud and is checked on a phone. Reason: the build is checkable without the owner's cloud accounts, and the hosting steps need a person.
- Decision: 2026-12-16 — hosting is Cloud Run for the web app (nginx container) and the DM service, plus a hosted Supabase project. On reopen the member goes straight to their one table.
- Decision: 2026-12-16 — epic closed after the closure check. Evidence: every requirement E01-REQ-01 to 08 has a passing check (backend suite 27 passed against local Supabase; hosted create, join and link sharing; iPhone install and reopen restoring the table and member; the owner's four players joined, left and joined again). No work dropped; link revoke and close-table moved to epic-table-channels. OKR-1 is still measured by the owner asking the group after a session.
