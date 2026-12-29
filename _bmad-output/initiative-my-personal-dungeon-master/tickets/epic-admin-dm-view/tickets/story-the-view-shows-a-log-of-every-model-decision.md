---
tracker_id: ""
id: 2
type: story
title: "The view shows a log of every model decision"
parent: epic-admin-dm-view
covers: [E17-REQ-08, E17-REQ-09, E17-REQ-10, E17-REQ-11, E17-REQ-12, E17-REQ-13, E17-REQ-14, E17-REQ-15, E17-REQ-16]
okrs: [OKR-1]
invariants: [INV-5, INV-12]
context: ["_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md", "_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-admin-dm-view/epic-admin-dm-view.md", "_bmad-output/initiative-my-personal-dungeon-master/deferred-work.md"]
after: [1]
assignee: ""
refined: true
hitl: false
risk: medium
---

# The view shows a log of every model decision

## Description

The DM service stores one admin-only entry for every model call and every ceiling or cap stop, and the admin view shows them newest first, relevance verdicts included.

## Requirements

- **E17-REQ-08 — Record:** WHEN the DM service makes a model call, it shall store one entry holding the table, session, kind, model and tier, input text, output text, tokens, cost, outcome and time.
- **E17-REQ-09 — Failed call:** IF a model call fails or returns invalid output, THEN the DM service shall store an entry that names the error and holds no output.
- **E17-REQ-10 — Stops:** WHEN the spend ceiling or the call cap stops the DM without a call, the DM service shall store an entry naming the cause.
- **E17-REQ-11 — Bounds:** IF an input or an output is over 30,000 characters, THEN the DM service shall store the first 30,000 characters and mark the entry as cut.
- **E17-REQ-12 — Admin-only storage:** The DM service shall keep the log readable only through the DM view, never to table members by any request or live feed.
- **E17-REQ-13 — No whispers:** The DM service shall store as input only what the model received, which holds no whisper.
- **E17-REQ-14 — Retention:** WHEN a table is deleted, the DM service shall delete that table's log entries.
- **E17-REQ-15 — Log shown:** WHEN an admin opens a table, the DM service shall return its entries newest first, relevance verdicts included.
- **E17-REQ-16 — Storing fails:** IF storing an entry fails, THEN the DM service shall record an error label and leave the call's outcome unchanged.

## Invariants & Boundaries

- Binding invariants: `INV-5` (private whispers), `INV-12` (admin only).
- Must not change: replies, judge verdicts, spend and the notices from stories 3.1 to 3.3.
- Out of scope: replay, editing, search, export, an expiry job, a log for players.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E17-REQ-08 | Scripted opening scene, reply and judgment with known tokens | Three entries with kind, model, input, output, tokens, cost | Integration test |
| E17-REQ-09 | A call that raises, and one that returns invalid output | Entry names the error, no output | Unit test |
| E17-REQ-10 | Ceiling reached, then cap 1 | An entry naming each cause, no call made | Integration test |
| E17-REQ-11 | A 40,000-character output | 30,000 stored, entry marked cut | Unit test |
| E17-REQ-12 | A member reads the log by API and live feed | Nothing returned | Integration test |
| E17-REQ-13 | A whisper exists, a reply runs | No entry contains the whisper | Integration test |
| E17-REQ-14 | Delete a table | Its entries are gone | Integration test |
| E17-REQ-15 | Admin opens a table with mixed entries | Newest first, verdicts included | Integration test |
| E17-REQ-16 | Storing fails during a reply | Reply still posted, error label logged | Unit test |

Verify: Run an opening scene, a reply and a shared message, then open the table in the admin view and see three entries with input, output, model, tokens and cost. Hit the call cap and the ceiling and see entries naming each cause. As a member, read the log by API and see nothing.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-admin-dm-view/epic-admin-dm-view.md`, section Requirements
- decision record — `docs/decisions/adr-relevance-verdict-is-a-marker.md`
- architecture — `_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md`, AD-1, AD-5

## Notes

- Assumption: the judged message text is part of the stored judge input; it is table-scope talk the member shared, never a whisper.
- Assumption: a stored input may hold player text, so the log is treated as sensitive: admin endpoint only, no member policy, not on the live feed.
