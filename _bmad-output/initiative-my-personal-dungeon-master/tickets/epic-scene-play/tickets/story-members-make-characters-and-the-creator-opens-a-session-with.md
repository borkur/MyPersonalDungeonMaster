---
id: 1
type: story
title: "Members make characters and the creator opens a session with a narrated opening scene"
parent: epic-scene-play
covers: [E03-REQ-01, E03-REQ-02, E03-REQ-03, E03-REQ-04, E03-REQ-05, E03-REQ-06, E03-REQ-07, E03-REQ-08, E03-REQ-09, E03-REQ-10, E03-REQ-15, E03-REQ-16, E03-REQ-17, E03-REQ-18, E03-REQ-19, E03-REQ-20, E03-REQ-22, E03-REQ-23, E03-REQ-24]
okrs: [OKR-1]
invariants: [INV-4, INV-8]
context: [_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md, _bmad-output/initiative-my-personal-dungeon-master/tickets/epic-scene-play/epic-scene-play.md]
after: []
refined: true
hitl: true
risk: medium
---

# Members make characters and the creator opens a session with a narrated opening scene

## Description

Each member gives a character name and one line, and the table's creator opens a session. The DM invents an opening scene with named NPCs in their own voices and posts it live to every member. A person sets the narrator model id.

## Requirements

- **E03-REQ-01 — Character:** WHEN a member submits a character name and one description line, the DM service shall store them as that member's character.
- **E03-REQ-02 — Name bounds:** IF the name is empty or over 60 characters, THEN the DM service shall store nothing and return an error.
- **E03-REQ-02 — Line bounds:** IF the line is empty or over 300 characters, THEN the DM service shall store nothing and return an error.
- **E03-REQ-03 — Replace:** WHEN a member who has a character submits another, the DM service shall replace the earlier one.
- **E03-REQ-04 — Members only:** IF the sender is not a member of the table, THEN the DM service shall store nothing and return an error.
- **E03-REQ-05 — Characters shown:** The web app shall show every member the table's characters.
- **E03-REQ-05 — Character form:** WHEN a member submits the character form, the web app shall send it to the DM service with the member's token.
- **E03-REQ-06 — Start:** WHEN the table's creator starts a session, the DM service shall open a session for the table.
- **E03-REQ-07 — Creator needs a character:** IF the creator has no character, THEN the DM service shall open no session and return an error.
- **E03-REQ-08 — One at a time:** IF a session is already open, THEN the DM service shall open no second session and return an error.
- **E03-REQ-09 — Creator starts:** IF a member other than the creator starts a session, THEN the DM service shall refuse and change nothing.
- **E03-REQ-10 — Start control:** The web app shall show the start-session control to the table's creator only.
- **E03-REQ-15 — Opening scene:** WHEN a session opens, the DM service shall post an opening scene the model invents from the table's characters.
- **E03-REQ-16 — Schema only (AD-5):** The DM service shall commit narration only from model output that matches the reply schema.
- **E03-REQ-17 — Bad output:** IF model output does not match the reply schema, THEN the DM service shall treat the call as failed.
- **E03-REQ-18 — NPC lines:** The DM service shall store each NPC line of a scene under that NPC's name.
- **E03-REQ-19 — NPC acts (INV-8):** WHEN an NPC acts in a scene, the DM service shall store its speech and its action, narrated as an attempt.
- **E03-REQ-20 — NPC roster:** WHEN the DM introduces an NPC, the DM service shall store its name and voice description for the session.
- **E03-REQ-22 — Scope by code (AD-6):** The DM service shall store each DM message with scope `table`, assigned by code and never by the model.
- **E03-REQ-23 — Live scene:** WHEN a DM message is stored, the web app shall show it to every member live, with each NPC line labelled by name.
- **E03-REQ-24 — The DM pauses:** IF a narration call fails twice, THEN the DM service shall post a "the DM pauses" notice and commit nothing else.
- **E03-REQ-24 — Failed open:** IF the opening scene fails after the retry, THEN the DM service shall leave the session open so the creator can end it.

## Invariants & Boundaries

- Binding invariants: `INV-4` (frozen world: no scene outside an open session), `INV-8` (NPC actions are narrated as attempts).
- Must not change: the shared area, whispers, the side chat, join links and the DM's-turn button from epic-table-channels. Whispers and side-chat rows never reach the model (AD-6).
- Out of scope: the reply to the table's actions (story 3.2), ending a session and spend limits (story 3.3), whisper replies, streaming.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E03-REQ-01, 03 Character | A submits a name and a line, then another | One character for A, the later one | Integration test |
| E03-REQ-02 Bounds | Empty name, 61-character name, empty line, 301-character line | Error, nothing stored | Unit and integration tests |
| E03-REQ-04 Members only | A non-member submits | Error, nothing stored | Integration test |
| E03-REQ-06, 15 Start | Creator with a character starts | One open session; opening scene stored for every member | Integration test with a scripted model |
| E03-REQ-07, 08, 09 Refusals | Creator with no character; a second start; a non-creator start | Error each time, nothing changed | Integration tests |
| E03-REQ-16, 17 Schema | A scripted reply that breaks the schema | Treated as a failed call, nothing committed | Unit test |
| E03-REQ-18, 19, 20 NPCs | A scripted scene with two NPCs | Lines stored under each name, actions stored, roster holds name and voice | Integration test |
| E03-REQ-22 Scope | A scripted reply that names scope `dm_only` | Stored with scope `table` | Unit test |
| E03-REQ-24 Pause | The scripted model fails twice | One retry, a "the DM pauses" notice, no scene, session still open | Integration test |
| E03-REQ-05, 10, 23 Display | Three profiles | Characters listed for all; start control for the creator only; scene appears live with labelled NPC lines | Component test; the manual Verify |

Verify: With local Supabase, the DM service (a narrator model id set) and the web app, open three profiles at one table. Each makes a character. The creator starts a session and all three see an opening scene with labelled NPC lines, without a reload. A non-creator sees no start control. Stop the model (bad key) and start again: the table sees "the DM pauses".

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-scene-play/epic-scene-play.md`, section Requirements
- architecture — `_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md`, AD-1, AD-4, AD-5, AD-6, AD-11, section AI and probabilistic boundaries
- built before — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-channels/tickets/story-the-dm-asks-the-table-whether-talk-was-game-related.md`, section Requirements (the LLM port's extractor tier)

## Notes

- hitl: the owner sets the narrator model id (and per-token prices for story 3.3) in the DM service's environment.
- Assumption: the model reply schema holds narration text plus a list of NPC entries (name, voice, speech, action); the builder fixes the fields. The model never sets scope or ids.
- Assumption: the DM's message has no member author, so `message.member_id` must allow that (today it is `not null`); the builder chooses how.
- Assumption: the LLM port gains a `narrator` tier beside `extractor`, with the model id from configuration (AD-4).
- Assumption: a member without a character is called by the member's display name; only the creator must have one.
- Assumption: sessions and characters are visible to table members through the existing row-level pattern (AD-2); the DM service writes them (AD-1).
- Risk: medium — the first paid narrator call. Check beyond the criteria: with the narrator model id unset, the service refuses to start a session with a clear error instead of failing mid-scene.
