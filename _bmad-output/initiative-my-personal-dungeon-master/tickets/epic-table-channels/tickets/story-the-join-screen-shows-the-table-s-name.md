---
id: 5
type: story
title: "The join screen shows the table's name"
parent: epic-table-channels
covers: [E02-REQ-32, E02-REQ-33]
okrs: [OKR-1]
invariants: []
context: [_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md]
after: [2]
refined: false
hitl: false
risk: low
---

# The join screen shows the table's name

## Description

A player who opens a valid join link sees the table's name before joining; a revoked or unknown link shows none. Closes the gap found while driving stories 1 and 2: the name sits behind the member-only read policy, so the join screen cannot read it.

## Requirements

- **E02-REQ-32 — Table name on the join screen:** WHEN a player opens a valid join link, the web app shall show the table's name before the player joins.
- **E02-REQ-33 — No name for a bad link:** IF a join link is revoked or unknown, THEN the DM service shall return no table name.

## Invariants & Boundaries

- Must not change: who can read `game_table` (AD-2, AD-8); the token stays out of the browser's database reads and out of service logs. The lookup goes through the DM service, which holds the service role (AD-1).
- Return the name only, never the token, member list or creator.
- Out of scope: showing the member list or any other table detail before joining, rate limiting the lookup (deferred).
- Note: a closed table's name is still shown on a valid link; the closed-table error appears on joining (E02-REQ-27).
