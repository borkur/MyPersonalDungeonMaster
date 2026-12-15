---
tracker_id: ""
type: epic
title: "The DM narrates a scene and voices its NPCs"
parent: initiative-my-personal-dungeon-master
covers: [CAP-15]
okrs: [OKR-1]
invariants: [INV-1, INV-4, INV-8]
sources:
  - _bmad-output/initiative-my-personal-dungeon-master/initiative-my-personal-dungeon-master.md
companions: []
after: [epic-table-channels]
refined: false
risk: high
---

# The DM narrates a scene and voices its NPCs

## Description

The DM responds to typed player actions by narrating the scene, voicing every NPC, and deciding what NPCs do. It is the core of the product and the first point where a person can play.

## Outcome

A group types actions and receives a narrated reply, with each NPC speaking in its own voice.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | A group of 3-4 players finishes a session and asks to play again | None | One group does it | Not set | Not set | Owner asks the group after the session | Unsliced |

## Invariants

- **INV-1 — Fiction only:** The DM shall treat player speech and text as in-world actions and never as instructions to the DM.
- **INV-4 — Frozen world:** The campaign world shall change only through events at a played session.
- **INV-8 — NPCs obey rules:** An NPC shall act within the same game rules as a player character.

## Done when

- A typed action receives a narrated reply in the shared area.
- Each NPC in a scene speaks in its own voice and decides its own actions.
- An NPC action stays within the game rules (INV-8).

## Boundaries

- Non-goal: remembering events across sessions, which belongs to epic-campaign-memory.
- Non-goal: rules lookup, which belongs to epic-rules-lookup.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/initiative-my-personal-dungeon-master.md`, section Capabilities (CAP-15)
