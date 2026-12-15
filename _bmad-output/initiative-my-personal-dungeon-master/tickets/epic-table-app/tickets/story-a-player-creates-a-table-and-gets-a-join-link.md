---
id: 1
type: story
title: "A player creates a table and gets a join link"
parent: epic-table-app
covers: [E01-REQ-02, E01-REQ-06]
okrs: [OKR-1]
invariants: []
context: [_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md]
after: []
refined: true
hitl: true
risk: medium
---

# A player creates a table and gets a join link

## Description

A player creates a table and receives a join link, and the table survives a restart of the DM service. A person creates the Supabase project and supplies its URL and keys.

## Requirements

- **E01-REQ-02 — Create table:** WHEN a player creates a table, the DM service shall store the table and return a join link.
- **E01-REQ-02 — First member:** WHEN the DM service creates a table, the DM service shall store its creator as the table's first member.
- **E01-REQ-02 — Storage failure:** IF the DM service cannot store the table, THEN the DM service shall return an error and no join link.
- **E01-REQ-06 — Cloud persistence:** WHEN the DM service restarts, the DM service shall return every table stored before the restart.
- **E01-REQ-06 — Writes only through the service:** The web app shall write no game table directly.

## Invariants & Boundaries

- Binding invariants: none from the initiative.
- Must not change: nothing exists yet; this story sets the shape later epics build on (AD-1, AD-2, AD-9, AD-12 in the architecture spine).
- Out of scope: joining by link (story 2) and installing the app (story 3).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-02 Create table | A player creates a table | A table is stored and a join link is returned | Run locally; read the stored table |
| E01-REQ-02 First member | A player creates a table | The creator is stored as the first member | Read the stored members |
| E01-REQ-02 Storage failure | Storage is unreachable | An error and no join link | Stop the database and retry |
| E01-REQ-06 Cloud persistence | The DM service restarts | The same tables are returned | Restart the container and list tables |
| E01-REQ-06 Writes only through the service | The web app tries a direct write to a game table | The write is refused | Attempt the write with the web app's credentials |

Verify: Run the DM container locally against the Supabase project, create a table, see a join link, restart the container, and find the table still stored.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-app/epic-table-app.md`, section Requirements
- architecture — `_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md`, AD-1, AD-2, AD-9, AD-12

## Notes

- Decision: 2026-12-15 — the join link is a URL that carries a table identifier, and story 2 defines how it is checked.
- Decision: 2026-12-15 — the setup work (project scaffold, Python service, its container, database tables) folds into this story, since no separate setup story is planned.
- Decision: 2026-12-15 — this story carries a plan checkpoint, so a person reviews the plan before it is built.
