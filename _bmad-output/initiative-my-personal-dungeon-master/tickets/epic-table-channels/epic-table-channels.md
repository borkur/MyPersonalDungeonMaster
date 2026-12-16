---
tracker_id: ""
type: epic
title: "Players act by typing, share a table, whisper and use the side chat"
parent: initiative-my-personal-dungeon-master
covers: [CAP-2]
okrs: [OKR-1]
invariants: [INV-1, INV-5, INV-6, INV-10]
sources:
  - _bmad-output/initiative-my-personal-dungeon-master/initiative-my-personal-dungeon-master.md
companions: []
after: [epic-table-app]
refined: false
risk: medium
---

# Players act by typing, share a table, whisper and use the side chat

## Description

Typed input, a shared area everyone sees, private whispers to a subset of players, and a side chat where the DM asks whether talk was game-related. It also carries the DM's-turn notification that text v1 uses in place of the voice attention phrase.

## Outcome

Players type actions into a shared area, whisper privately, and answer the DM's game-relevance questions in a side chat.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | A group of 3-4 players finishes a session and asks to play again | None | One group does it | Not set | Not set | Owner asks the group after the session | Unsliced |

## Invariants

- **INV-1 — Fiction only:** The DM shall treat player speech and text as in-world actions and never as instructions to the DM.
- **INV-5 — Private whispers:** The DM shall deliver a whisper only to the players it names.
- **INV-6 — Relevance:** The DM shall keep only game-relevant table talk.
- **INV-10 — Ask when unsure:** IF the DM is unsure whether talk is game-relevant, THEN the DM shall ask in the side chat before storing it.

## Done when

- A typed action from one player appears in the shared area for all players.
- A whisper reaches only its named recipients (INV-5).
- The DM asks an unsure game-relevance question in the side chat and stores the talk only after the answer (INV-10).

## Boundaries

- Non-goal: the DM's replies and narration, which belong to epic-scene-play.
- Non-goal: room microphone, speaker identification, and call-platform integrations.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/initiative-my-personal-dungeon-master.md`, section Capabilities (CAP-2)

## Notes

- Decision: 2026-12-16 — this epic takes on managing a table's join link: a member can revoke the link, and a table can be closed to new guests. Owner's decision, moved here from epic-table-app because the app has no screen yet to manage links and this epic adds the shared table screen. Slice it as a story when this epic is refined; epic-table-app has no requirement for it.

