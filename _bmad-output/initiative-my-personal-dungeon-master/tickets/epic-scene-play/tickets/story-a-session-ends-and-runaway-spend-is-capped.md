---
id: 3
type: story
title: "A session ends and runaway spend is capped"
parent: epic-scene-play
covers: [E03-REQ-11, E03-REQ-12, E03-REQ-13, E03-REQ-14, E03-REQ-32, E03-REQ-33, E03-REQ-34, E03-REQ-35]
okrs: [OKR-1]
invariants: [INV-4]
context: [_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md, _bmad-output/initiative-my-personal-dungeon-master/tickets/epic-scene-play/epic-scene-play.md, _bmad-output/initiative-my-personal-dungeon-master/deferred-work.md]
after: [2]
refined: true
hitl: false
risk: medium
---

# A session ends and runaway spend is capped

## Description

The table's creator ends the session and the DM then stays silent. Each session's model spend is counted, judge calls included, and a session at its ceiling or a turn at its call cap stops with a notice.

## Requirements

- **E03-REQ-11 — End:** WHEN the table's creator ends the session, the DM service shall close it.
- **E03-REQ-12 — Creator ends:** IF a member other than the creator ends a session, THEN the DM service shall refuse and change nothing.
- **E03-REQ-13 — End control:** The web app shall show the end-session control to the table's creator only.
- **E03-REQ-14 — Frozen world (INV-4):** WHILE no session is open, the DM service shall create no reply, NPC or event.
- **E03-REQ-32 — Spend record:** WHEN the DM service makes a model call, it shall add that call's cost to the open session's spend, relevance judgments included.
- **E03-REQ-32 — Price:** The DM service shall compute a call's cost from the configured per-token prices and the call's reported tokens.
- **E03-REQ-33 — Ceiling:** WHILE a session's spend is at or above the configured ceiling, the DM service shall make no model call for that session.
- **E03-REQ-33 — Judge at the ceiling:** IF the ceiling blocks a relevance judgment, THEN the DM service shall treat the message as unsure and ask in the side chat.
- **E03-REQ-34 — Ceiling notice:** WHEN the ceiling stops the DM, the web app shall show the table a notice that names the cause.
- **E03-REQ-35 — Call cap:** The DM service shall make at most the configured number of model calls for one start of the DM's turn.
- **E03-REQ-35 — Cap notice:** WHEN the call cap stops a turn, the DM service shall post a notice that names the cause and commit nothing else.

## Invariants & Boundaries

- Binding invariants: `INV-4` (frozen world).
- Must not change: story 3.1 and 3.2 behavior while a session is open and under both limits.
- Out of scope: per-member or per-table request rate limiting, resumption after a ceiling, recap or cliffhanger at the end of a session, a refund or reset of spend.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E03-REQ-11 End | Creator ends an open session | Session closed | Integration test |
| E03-REQ-12 Creator ends | A non-creator ends | Refused, session still open | Integration test |
| E03-REQ-14 Frozen | Turn started after the session ended | Error, no reply, no model call | Integration test |
| E03-REQ-32 Spend | A scripted turn and a judgment with known token counts | Session spend equals both costs at the configured prices | Unit test |
| E03-REQ-33 Ceiling | Spend at the ceiling, then a turn and a shared message | No model call; the message becomes a side-chat question | Integration test |
| E03-REQ-34 Notice | The ceiling stops a turn | The table sees the notice naming the ceiling | Component test; the manual Verify |
| E03-REQ-35 Cap | Cap 1 and a scripted reply that needs a retry | One model call, then a notice naming the cap | Integration test |
| E03-REQ-13 End control | Creator and a member view the table | End control for the creator only | Component test |

Verify: With local Supabase, the DM service and the web app, set a ceiling of a few cents. Run a turn until the table sees the ceiling notice, then type a shared message and see a side-chat question with no relevance model call. As creator, end the session: the end control disappears for everyone and a DM's-turn press shows an error.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-scene-play/epic-scene-play.md`, section Requirements
- architecture — `_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md`, AD-10, AD-11
- deferred — `_bmad-output/initiative-my-personal-dungeon-master/deferred-work.md`, Deferred from: walkthrough of story 2.4 (no cap on model calls)

## Notes

- Assumption: the default ceiling is $5 and the default call cap is 3, both in configuration; the owner supplies per-token prices.
- Assumption: judge calls made with no open session are not counted and are not blocked.
- Assumption: a retry counts as a model call toward the cap.
- Assumption: the web app learns of the ceiling or cap through a stored notice message, the same way as "the DM pauses" in story 3.1.
