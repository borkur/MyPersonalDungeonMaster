---
tracker_id: ""
type: epic
title: "The relevance judge is faster and cheaper, and asks only when it is truly unsure"
parent: initiative-my-personal-dungeon-master
covers: [CAP-18]
okrs: [OKR-1]
invariants: [INV-1, INV-6, INV-10]
sources:
  - _bmad-output/initiative-my-personal-dungeon-master/research-relevance-classification-with-a-cheap-mo/research-relevance-classification-with-a-cheap-mo.md
companions:
  - _bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md
after: [epic-table-channels]
refined: false
risk: medium
---

# The relevance judge is faster and cheaper, and asks only when it is truly unsure

## Description

The relevance judge sorts each shared message as game talk, off-topic talk or unsure, and asks the speaker when unsure. It runs on a general language model today. This epic measures that judge on real table talk and tries a faster, cheaper decision model with calibrated probabilities (Jev, from TypeSafe AI, is the candidate), keeping whichever does the job better. It is a later improvement, not on the path to a first session.

## Outcome

The owner knows how well the judge sorts real table talk, and the judge is faster, cheaper or asks the table fewer needless questions without sorting worse.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | A group of 3-4 players finishes a session and asks to play again | None | One group does it | Not set | Not set | Owner asks the group after the session | Unsliced |

## Invariants

- **INV-1 — Fiction only:** The DM shall treat player speech and text as in-world actions and never as instructions to the DM.
- **INV-6 — Relevance:** The DM shall keep only game-relevant table talk.
- **INV-10 — Ask when unsure:** IF the DM is unsure whether talk is game-relevant, THEN the DM shall ask in the side chat before storing it.

## Done when

- The judge's verdict, model and prompt version are stored with each message, so judge and human can be compared.
- A labelled set of real table messages exists, and the current judge and each candidate are measured on it: per-class precision and recall, and how often each asks the speaker.
- The owner decides, from those numbers, whether to switch and records the decision.
- A message that argues for its own label does not change the verdict (INV-1).

## Boundaries

- Non-goal: changing what happens to kept, dropped or asked messages; epic-campaign-memory owns what the DM does with kept talk.
- Non-goal: training or fine-tuning a model of our own, unless the measurements show it is worth a separate epic.
- Non-goal: spend caps and per-table limits, which belong to epic-scene-play.
- Touch point: the judge, its side-chat question and the message marker — epic-table-channels built them; this epic changes how the verdict is produced and recorded. Owner: this epic.
- Touch point: any outside provider account, data agreement and key — a person sets them up.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/initiative-my-personal-dungeon-master.md`, section Capabilities (CAP-18)
- research — `_bmad-output/initiative-my-personal-dungeon-master/research-relevance-classification-with-a-cheap-mo/research-relevance-classification-with-a-cheap-mo.md`, sections F and Open questions
- decision record — `docs/decisions/adr-relevance-verdict-is-a-marker.md`

## Notes

- Decision: 2026-12-22 — stored as its own epic and visited later as a possible speed and cost improvement. Owner's decision.
- Decision: 2026-12-22 — hobby stakes: no epic PRD, no UX design, no Winston document. Refine when picked up.
- Assumption: the research's proposed test is the starting point for the first story: store the verdict, label about 150 real messages per class, compare options.
- Open question: Is Jev's access open to a new account, and what is its default data retention? Owner: Borkur.
- Open question: Does Anthropic's response carry logprobs for Haiku 5.5? Owner: Borkur.
- Note: the research found no independent accuracy test of Jev and warns that text arguing for a label can move its answer; treat its claims as unverified until measured here.
