---
id: 4
type: story
title: "The DM asks the table whether talk was game-related"
parent: epic-table-channels
covers: [E02-REQ-12, E02-REQ-13, E02-REQ-14, E02-REQ-15, E02-REQ-16, E02-REQ-17, E02-REQ-18, E02-REQ-19, E02-REQ-20]
okrs: [OKR-1]
invariants: [INV-6, INV-10]
context: [_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md]
after: [1, 3]
refined: false
hitl: true
risk: medium
---

# The DM asks the table whether talk was game-related

## Description

The DM judges each shared message from story 1 and keeps game-relevant talk; when unsure it asks in the side chat, where only the speaker's answer settles it. A person supplies the model provider key.

## Requirements

- **E02-REQ-12 — Judge:** WHEN a shared message is stored, the DM service shall judge whether it is game-relevant.
- **E02-REQ-12 — Through the port:** The DM service shall make the judgment through the LLM port's extractor tier, with the model id read from configuration.
- **E02-REQ-12 — One call:** The DM service shall make at most one model call per stored message.
- **E02-REQ-13 — Keep relevant (INV-6):** WHEN the DM judges a message game-relevant, the DM service shall keep it as table talk.
- **E02-REQ-14 — Drop irrelevant (INV-6):** WHEN the DM judges a message not game-relevant, the DM service shall keep nothing of it as table talk.
- **E02-REQ-15 — Ask when unsure (INV-10):** IF the DM is unsure whether a message is game-relevant, THEN the DM service shall post a question about it in the side chat.
- **E02-REQ-15 — Name the message:** WHEN the DM posts a side-chat question, it shall name the message and its speaker.
- **E02-REQ-16 — Side chat shown:** The web app shall show the side chat to every member of the table.
- **E02-REQ-16 — Live side chat:** WHEN the DM posts a side-chat question, the web app shall show it to every member without a reload.
- **E02-REQ-17 — Answer controls:** WHILE a question about a member's message is open, the web app shall give that member yes and no answer controls.
- **E02-REQ-17 — Speaker answers (INV-10):** WHEN the speaker answers a side-chat question, the DM service shall keep the message as table talk only if the answer says it is game-relevant.
- **E02-REQ-18 — Others cannot answer:** IF a member other than the speaker answers a side-chat question, THEN the DM service shall ignore the answer and return an error.
- **E02-REQ-19 — Judge failure:** IF the model call fails or returns an invalid result, THEN the DM service shall treat the message as unsure and ask in the side chat.
- **E02-REQ-20 — Unanswered keeps nothing (INV-10):** WHILE a side-chat question is unanswered, the DM service shall keep nothing of that message as table talk.

## Invariants & Boundaries

- Binding invariants: `INV-6` (relevance), `INV-10` (ask when unsure).
- Must not change: the shared area and DM's turn from story 1; whispers (story 3) are not judged; the model has no write tools and code commits the outcome (AD-5); no message content in logs.
- Out of scope: the Gemini adapter, the narrator tier, the spend ceiling and per-action call cap (arrive with epic-scene-play), the DM's replies, what the DM does with kept talk (epic-campaign-memory), changing an answer after it is given.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E02-REQ-12 Judge | A message is stored | One call through the extractor tier, the model id from configuration | Unit test with a fake LLM port |
| E02-REQ-13 Keep relevant | The fake judge says relevant | The message is kept as table talk | Unit and integration tests |
| E02-REQ-14 Drop irrelevant | The fake judge says not relevant | Nothing kept | Unit and integration tests |
| E02-REQ-15 Ask | The fake judge says unsure | A side-chat question naming the message and speaker; nothing kept | Unit and integration tests |
| E02-REQ-16 Side chat | A question is posted | Every member sees it live | Component test; the manual Verify |
| E02-REQ-17 Speaker answers | The speaker answers yes, then no on another message | Kept, then not kept | Integration test |
| E02-REQ-18 Others cannot answer | A member other than the speaker answers | Answer ignored, error returned | Integration test |
| E02-REQ-19 Judge failure | The fake port raises; returns an invalid result | Treated as unsure, question asked | Unit test |
| E02-REQ-20 Unanswered | A question stays open | Nothing kept for that message | Integration test |
| Relevance test | The owner's example messages, in-game, off-topic and ambiguous | Pass or fail against the real provider | Pass-or-fail test, run once the key is set |

Verify: Set the model provider key on the DM service, then run local Supabase, the DM service and the web app. Type a clearly in-game message, a clearly off-topic one and an ambiguous one. See the ambiguous one produce a side-chat question for the table, answer as another member and be ignored, then answer as the speaker and see the talk kept or dropped.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-channels/epic-table-channels.md`, section Requirements
- architecture — `_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md`, AD-4, AD-5, section AI and probabilistic boundaries (extractor tier, injection posture)
- built before — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-channels/tickets/story-members-type-to-the-table-and-hand-the-turn-to-the-dm.md`, section Requirements

## Notes

- Open question: What counts as game-relevant table talk, with a few example messages for each of in-game, off-topic and unsure, so the pass-or-fail relevance test has something to check against? Owner: Borkur.
- Assumption: "kept as table talk" is a marker on the message; what the DM does with kept talk belongs to epic-campaign-memory.
- Assumption: the LLM port is built here in its smallest form: one interface with the extractor tier, structured output and a token-count return; the Claude adapter first (AD-4).
- Assumption: the first story that needs the port builds it, as decided in the epic; narrator tier and the spend ceiling wait for epic-scene-play.
- Person's steps (hitl): create or supply a Claude API key and set it on the DM service locally, and on Cloud Run through the deploy script's variables.
- Risk: medium — model output decides what is kept. Check beyond the criteria: with the provider unreachable, every message becomes a side-chat question and none is kept.
