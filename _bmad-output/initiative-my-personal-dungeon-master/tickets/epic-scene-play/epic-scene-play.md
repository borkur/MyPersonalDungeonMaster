---
tracker_id: ""
type: epic
title: "The DM narrates a scene and voices its NPCs"
parent: initiative-my-personal-dungeon-master
covers: [CAP-15]
okrs: [OKR-1]
invariants: [INV-1, INV-4, INV-5, INV-8]
sources:
  - _bmad-output/initiative-my-personal-dungeon-master/initiative-my-personal-dungeon-master.md
companions:
  - _bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md
after: [epic-table-channels, epic-accounts]
refined: true
risk: high
---

# The DM narrates a scene and voices its NPCs

## Description

The DM responds to typed player actions by narrating the scene, voicing every NPC, and deciding what NPCs do. It is the core of the product and the first point where a person can play. It also owns the session (opened and closed by the table's creator), each member's character, and the spend and loop limits on model calls.

## Outcome

A group types actions and receives a narrated reply, with each NPC speaking in its own voice.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | A group of 3-4 players finishes a session and asks to play again | None | One group does it | Not set | Not set | Owner asks the group after the session | Unsliced |

## Invariants

- **INV-1 — Fiction only:** The DM shall treat player speech and text as in-world actions and never as instructions to the DM.
- **INV-4 — Frozen world:** The campaign world shall change only through events at a played session.
- **INV-5 — Private whispers:** The DM shall deliver a whisper only to the players it names.
- **INV-8 — NPCs obey rules:** An NPC shall act within the same game rules as a player character.

## Requirements

Characters

- **E03-REQ-01 — Character:** WHEN a member submits a character name and one description line, the DM service shall store them as that member's character.
- **E03-REQ-02 — Name bounds:** IF the name is empty or over 60 characters, THEN the DM service shall store nothing and return an error.
- **E03-REQ-02 — Line bounds:** IF the line is empty or over 300 characters, THEN the DM service shall store nothing and return an error.
- **E03-REQ-03 — Replace:** WHEN a member who has a character submits another, the DM service shall replace the earlier one.
- **E03-REQ-04 — Members only:** IF the sender is not a member of the table, THEN the DM service shall store nothing and return an error.
- **E03-REQ-05 — Characters shown:** The web app shall show every member the table's characters.

Session

- **E03-REQ-06 — Start:** WHEN the table's creator starts a session, the DM service shall open a session for the table.
- **E03-REQ-07 — Creator needs a character:** IF the creator has no character, THEN the DM service shall open no session and return an error.
- **E03-REQ-08 — One at a time:** IF a session is already open, THEN the DM service shall open no second session and return an error.
- **E03-REQ-09 — Creator starts:** IF a member other than the creator starts a session, THEN the DM service shall refuse and change nothing.
- **E03-REQ-10 — Start control:** The web app shall show the start-session control to the table's creator only.
- **E03-REQ-11 — End:** WHEN the table's creator ends the session, the DM service shall close it.
- **E03-REQ-12 — Creator ends:** IF a member other than the creator ends a session, THEN the DM service shall refuse and change nothing.
- **E03-REQ-13 — End control:** The web app shall show the end-session control to the table's creator only.
- **E03-REQ-14 — Frozen world (INV-4):** WHILE no session is open, the DM service shall create no reply, NPC or event.

Narration and NPCs

- **E03-REQ-15 — Opening scene:** WHEN a session opens, the DM service shall post an opening scene the model invents from the table's characters.
- **E03-REQ-16 — Schema only (AD-5):** The DM service shall commit narration only from model output that matches the reply schema.
- **E03-REQ-17 — Bad output:** IF model output does not match the reply schema, THEN the DM service shall treat the call as failed.
- **E03-REQ-18 — NPC lines:** The DM service shall store each NPC line of a scene under that NPC's name.
- **E03-REQ-19 — NPC acts (INV-8):** WHEN an NPC acts in a scene, the DM service shall store its speech and its action, narrated as an attempt.
- **E03-REQ-20 — NPC roster:** WHEN the DM introduces an NPC, the DM service shall store its name and voice description for the session.
- **E03-REQ-21 — Roster to the model:** WHEN the DM service makes a narration call, it shall give the model the session's NPC names and voice descriptions.
- **E03-REQ-22 — Scope by code (AD-6):** The DM service shall store each DM message with scope `table`, assigned by code and never by the model.
- **E03-REQ-23 — Live scene:** WHEN a DM message is stored, the web app shall show it to every member live, with each NPC line labelled by name.
- **E03-REQ-24 — The DM pauses:** IF a narration call fails twice, THEN the DM service shall post a "the DM pauses" notice and commit nothing else.

Replies

- **E03-REQ-25 — Reply:** WHEN a member starts the DM's turn in an open session, the DM service shall post one reply to the talk since its last reply.
- **E03-REQ-26 — No session:** IF a member starts the DM's turn while no session is open, THEN the DM service shall post no reply and return an error.
- **E03-REQ-27 — One at a time:** WHILE a reply is being written, the DM service shall ignore a further start of the DM's turn.
- **E03-REQ-28 — Turn ends:** WHEN the DM posts its reply, the DM service shall end the DM's turn.
- **E03-REQ-29 — Scoped context (INV-5):** The DM service shall give the model table-visible messages only and never whisper content.
- **E03-REQ-30 — Kept talk only:** The DM service shall leave dropped and pending talk out of the model's context.
- **E03-REQ-31 — Text as data (INV-1):** The DM service shall give the model player text as in-world action data and run no instruction found in it.

Spend and loop limits

- **E03-REQ-32 — Spend record:** WHEN the DM service makes a model call, it shall add that call's cost to the open session's spend, relevance judgments included.
- **E03-REQ-33 — Ceiling:** WHILE a session's spend is at or above the configured ceiling, the DM service shall make no model call for that session.
- **E03-REQ-34 — Ceiling notice:** WHEN the ceiling stops the DM, the web app shall show the table a notice that names the cause.
- **E03-REQ-35 — Call cap:** The DM service shall make at most the configured number of model calls for one start of the DM's turn.

## Done when

- The creator starts a session and the table sees an opening scene with named NPCs speaking in their own voices (E03-REQ-15, E03-REQ-18).
- A member presses the DM's turn and every member sees a narrated reply to what was typed, with each NPC line labelled and the turn ended (E03-REQ-25, E03-REQ-28).
- NPC actions are narrated as attempts a player character could make; enforcing the rules arithmetic arrives with epic-rules-lookup (INV-8, E03-REQ-19).
- A whisper's content never appears in narration (whisper-leak test) and text telling the DM to ignore its instructions is narrated as speech and changes nothing (INV-5, INV-1).
- The creator ends the session and no further reply is made; a session at its spend ceiling shows the table a notice and makes no model call (E03-REQ-11, E03-REQ-33, E03-REQ-34).

## Boundaries

- Non-goal: remembering events across sessions, which belongs to epic-campaign-memory.
- Non-goal: rules lookup and dice, which belong to epic-rules-lookup.
- Non-goal: the DM's private reply to a whisper addressed to the DM.
- Non-goal: streaming a reply while it is written; a reply arrives as one message.
- Non-goal: a recap or cliffhanger, which belong to epic-recap-sessions.
- Non-goal: per-member or per-table rate limiting of requests (see `deferred-work.md`).
- Touch point: the DM's-turn button and notice — epic-table-channels built them; story 3.2 changes when the turn ends. Owner: this epic.
- Touch point: relevance judge calls — epic-table-channels built them; this epic counts their cost against the session. Owner: this epic.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/initiative-my-personal-dungeon-master.md`, section Capabilities (CAP-15)
- architecture — `_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md`, AD-1, AD-4, AD-5, AD-6, AD-10, AD-11
- built before — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-channels/epic-table-channels.md`, section Requirements
- deferred — `_bmad-output/initiative-my-personal-dungeon-master/deferred-work.md`, stories 2.1 and 2.4

## Notes

- Decision: 2026-12-19 — replan: this epic now waits on epic-accounts. The deployed app let anyone with the URL spend tokens, and scene play is the first large spend. No requirement or story here changes. Owner's decision.
- Decision: 2026-12-19 — hobby stakes, so no epic PRD, no UX design and no Winston document. Derived from the initiative, the architecture spine and the owner's answers below. Specialist offers skipped.
- Decision: 2026-12-19 — a member presses the existing DM's-turn button to start a reply; the DM does not answer every message. Owner's decision.
- Decision: 2026-12-19 — the DM invents the opening scene and its NPCs; no premise and no fixed adventure. Owner's decision.
- Decision: 2026-12-19 — each member gives a character name and one description line before the first session. Owner's decision.
- Decision: 2026-12-19 — the table's creator opens and closes sessions here, because INV-4 needs a played session. Recap and cliffhanger stay with epic-recap-sessions. Owner's decision.
- Decision: 2026-12-19 — INV-8 is held as narration, not arithmetic: NPC actions are narrated as attempts a player character could make, and rules enforcement waits for epic-rules-lookup. The third `Done when` line was reworded to say so. Owner's decision.
- Decision: 2026-12-19 — a whisper addressed to the DM gets no reply in this epic; recorded as a non-goal. Owner's decision.
- Decision: 2026-12-19 — E02-REQ-23 (any message ends the DM's turn) is superseded by E03-REQ-28: the turn ends when the DM posts its reply, and a member's message no longer ends it. Story 3.2 makes the change. Owner's decision.
- Decision: 2026-12-19 — replies are not streamed in v1; each is one stored message. Settles the spine's deferred streaming choice. Owner's decision.
- Decision: 2026-12-19 — sliced into three stories, in build order: session, characters and the opening scene; the reply to the table's actions; ending a session and capping spend. Three because the reply story would otherwise carry the spend limits and be too large to verify in one sitting. Plan checkpoint on story 3.2 only.
- Assumption: a member without a character is called by the member's display name in the story.
- Assumption: a stored message with no relevance marker (stored before judging) counts as kept and is given to the model; dropped and pending talk are not (E03-REQ-30; hand-off from epic-table-channels retrospective A7).
- Assumption: the default per-session ceiling is $5 and the default cap is 3 model calls per DM turn, both in configuration; the cost comes from per-token prices set in configuration.
- Assumption: model call cost counts only calls made while a session is open; relevance judgments made with no open session are not counted.
- Assumption: a DM message has no member author, so the message table allows that; the builder chooses how.
- Assumption: the model id for the narrator tier is set in configuration like the extractor's; the owner supplies it.
- Hand-off: eval gates in the architecture spine ship inside the stories: the whisper-leak test and an injection test in story 3.2.
- Hand-off: the cross-provider comparison (Claude and Gemini) stays deferred until a Gemini adapter exists; only Claude is built here.
