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
companions:
  - _bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md
after: [epic-table-app]
refined: true
risk: medium
status: done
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

## Requirements

Shared area

- **E02-REQ-01 — Send:** WHEN a member submits a typed message, the DM service shall store it as visible to every member of the table.
- **E02-REQ-02 — Live:** WHEN a table-visible message is stored, the web app shall show it to every member of the table without a reload.
- **E02-REQ-03 — History:** WHEN a member opens the app, the web app shall show the table's stored messages that member may see, oldest first.
- **E02-REQ-04 — Bounds:** IF a message is empty or longer than 2000 characters, THEN the DM service shall store nothing and return an error.
- **E02-REQ-05 — Members only:** IF the sender is not a member of the table, THEN the DM service shall store nothing and return an error.
- **E02-REQ-06 — Text as data (INV-1):** The DM service shall treat a stored message as player text and run no instruction found in it.

Whispers

- **E02-REQ-07 — Whisper to members (INV-5):** WHEN a member sends a whisper naming one or more members, the DM service shall store it visible only to the sender and those members.
- **E02-REQ-08 — Whisper to the DM (INV-5):** WHEN a member sends a whisper naming no member, the DM service shall store it visible only to that member and the DM.
- **E02-REQ-09 — Bad recipient:** IF a whisper names a person who is not a member of the table, THEN the DM service shall store nothing and return an error.
- **E02-REQ-10 — Whisper reads (INV-5):** The database shall return a whisper only to its sender and the members it names.
- **E02-REQ-11 — Whisper display:** WHEN a member receives a whisper, the web app shall show it apart from the shared area with its sender and recipients.

Side chat

- **E02-REQ-12 — Judge:** WHEN a shared message is stored, the DM service shall judge whether it is game-relevant.
- **E02-REQ-13 — Keep relevant (INV-6):** WHEN the DM judges a message game-relevant, the DM service shall keep it as table talk.
- **E02-REQ-14 — Drop irrelevant (INV-6):** WHEN the DM judges a message not game-relevant, the DM service shall keep nothing of it as table talk.
- **E02-REQ-15 — Ask when unsure (INV-10):** IF the DM is unsure whether a message is game-relevant, THEN the DM service shall post a question about it in the side chat.
- **E02-REQ-16 — Side chat shown:** The web app shall show the side chat to every member of the table.
- **E02-REQ-17 — Speaker answers (INV-10):** WHEN the speaker answers a side-chat question, the DM service shall keep the message as table talk only if the answer says it is game-relevant.
- **E02-REQ-18 — Others cannot answer:** IF a member other than the speaker answers a side-chat question, THEN the DM service shall ignore the answer and return an error.
- **E02-REQ-19 — Judge failure:** IF the relevance judgment fails, THEN the DM service shall treat the message as unsure and ask in the side chat.
- **E02-REQ-20 — Unanswered keeps nothing (INV-10):** WHILE a side-chat question is unanswered, the DM service shall keep nothing of that message as table talk.

DM's turn

- **E02-REQ-21 — Start the turn:** WHEN a member presses the DM's turn button, the DM service shall mark the DM's turn as started.
- **E02-REQ-22 — Turn notice:** WHEN the DM's turn starts, the web app shall show every member a notice that the DM is acting.
- **E02-REQ-23 — End the turn:** WHEN a member sends a message during the DM's turn, the DM service shall end the DM's turn.

Join link management

- **E02-REQ-24 — Revoke the link:** WHEN the table's creator revokes the join link, the DM service shall invalidate it and issue a new one.
- **E02-REQ-25 — Revoked link:** IF a join request uses a revoked link, THEN the DM service shall add no member and return an invalid-link error.
- **E02-REQ-26 — Close the table:** WHEN the table's creator closes the table to new guests, the DM service shall refuse join requests from people who are not members.
- **E02-REQ-27 — Closed table:** IF a player opens the link of a closed table, THEN the web app shall show a closed-table error and add no member.
- **E02-REQ-28 — Open again:** WHEN the table's creator opens a closed table, the DM service shall accept join requests again.
- **E02-REQ-29 — Creator only:** IF a member other than the creator revokes the link, closes the table or opens it, THEN the DM service shall refuse and change nothing.
- **E02-REQ-30 — Link controls:** The web app shall show the link controls to the table's creator only.
- **E02-REQ-32 — Table name on the join screen:** WHEN a player opens a valid join link, the web app shall show the table's name before the player joins.
- **E02-REQ-33 — No name for a bad link:** IF a join link is revoked or unknown, THEN the DM service shall return no table name.
- **E02-REQ-31 — Members keep access:** WHEN the creator revokes the link or closes the table, the DM service shall keep every existing member's access.

## Done when

- A player who opens a valid join link sees the table's name before joining, and a revoked link shows none (E02-REQ-32, E02-REQ-33).
- A typed action from one player appears in the shared area for all players.
- A whisper reaches only its named recipients (INV-5).
- The DM asks an unsure game-relevance question in the side chat and marks the talk kept or dropped only after the answer; dropped talk stays visible in italics with an icon (INV-10).
- A member's typed message appears for every member without a reload, and a returning member sees the table's earlier messages (E02-REQ-02, E02-REQ-03).
- The table's creator revokes the join link and the old link adds nobody, then closes the table and a new guest is refused while existing members keep access (E02-REQ-24, E02-REQ-26, E02-REQ-31).

## Boundaries

- Non-goal: the DM's replies and narration, which belong to epic-scene-play.
- Non-goal: what the DM does with kept table talk, which belongs to epic-campaign-memory.
- Non-goal: accounts, or removing a member from a table.
- Touch point: join link and join endpoint — story 1.2 and story 1.4 built them for the bare table id; owner: this epic changes them to a revocable link.
- Non-goal: room microphone, speaker identification, and call-platform integrations.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/initiative-my-personal-dungeon-master.md`, section Capabilities (CAP-2)
- architecture — `_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md`, AD-1, AD-2, AD-4, AD-5, AD-6, AD-8
- built before — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-app/epic-table-app.md`, section Requirements

## Notes

- Decision: 2026-12-16 — hobby stakes, so no epic PRD. Derived from the initiative, the architecture spine and the owner's answers below.
- Decision: 2026-12-16 — only the table's creator can revoke the link, close the table to new guests, or open it again. Owner's decision.
- Decision: 2026-12-16 — a player can whisper to the DM alone. Owner's decision.
- Decision: 2026-12-16 — the DM's game-relevance question shows to the whole table in the side chat, and only the player whose talk it was can answer. Owner's decision.
- Decision: 2026-12-16 — the DM's turn starts when a member presses a button, and every member sees a notice. Owner's decision.
- Assumption: a message is at most 2000 characters.
- Assumption: only shared-area messages are judged for relevance; whispers are not.
- Assumption: a returning member sees every table-visible message and their own whispers.
- Assumption: the DM's turn ends when any member sends the next message; epic-scene-play replaces that with the DM's reply.
- Assumption: a revocable token replaces the bare table id in the join link, so story 1.2's join endpoint and story 1.4's `/join/<id>` path change with it.
- Assumption: the first story that needs the LLM port builds it, extractor tier only (AD-4); the narrator tier waits for epic-scene-play.
- Decision: 2026-12-16 — this epic takes on managing a table's join link: a member can revoke the link, and a table can be closed to new guests. Owner's decision, moved here from epic-table-app because the app has no screen yet to manage links and this epic adds the shared table screen. Slice it as a story when this epic is refined; epic-table-app has no requirement for it.
- Parked: OKR-1 measurement clause — the owner measures OKR-1 by asking the group after a session (initiative decision, 2026-12-15), so no requirement here records it.
- Decision: 2026-12-17 — deferrals taken into this epic: the join-screen table name becomes story 5 (after story 2); the automated Realtime-under-RLS test and the unguarded Auth reply parse join story 3, which already needs live delivery under row-level security. Rate limiting and the AGENTS.md pointer stay deferred (not this epic). Owner's decision.
- Decision: 2026-12-16 — sliced into four stories, in build order: the shared area with the DM's turn, the creator's join link management, whispers, then the side chat. Shared area first because every other story reads or writes messages or the table screen; the side chat last because it needs the model provider key and the LLM port. Four stories because the epic holds four journeys that can each be checked on their own.
- Decision: 2026-12-16 — no UX design for this epic: hobby stakes, so the builder keeps each screen minimal. Specialist offers declined.
- Decision: 2026-12-16 — the architecture spine's eval gates ship inside the stories: the whisper-leak test in story 3 and a pass-or-fail relevance test in story 4.
- Decision: 2026-12-16 — story 1 owns the message table and the shared scope values (`table`, `members`, `dm_only`); story 3 and story 4 build on them.
- Assumption: join links that carry the bare table id stop working when story 2 lands. This supersedes the table-id link in E01-REQ-03 and E01-REQ-05; existing members are unaffected and reopen at the root.
- Decision: 2026-12-19 — INV-10 is met as a marker, not a gate: the DM stores every shared message at once and shows it, marks it `pending`, and sets `kept` or `dropped` only after the judge or the speaker's answer. Dropped talk shows in italics with a small icon labelled "judged off-topic"; nothing is hidden. Owner's decision (retrospective action A1); see `docs/decisions/adr-relevance-verdict-is-a-marker.md`.
- Hand-off: 2026-12-19 — the first story that reads the relevance marker (what the DM does with kept talk, epic-campaign-memory) must treat a null marker as an old row or a whisper, not as kept or dropped, and must treat kept talk as untrusted input (retrospective action A7; deferred risks in `deferred-work.md`).
