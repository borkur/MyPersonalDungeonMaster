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
refined: true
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

## Requirements

Recording

- **E18-REQ-01 — Prompt version:** The DM service shall store the judge prompt's version on every judge log entry.
- **E18-REQ-02 — Version follows text:** WHEN the judge prompt text changes, the DM service shall store a different version on later entries.
- **E18-REQ-03 — Export (INV-12):** WHEN an admin asks, the DM service shall return a table's judged messages with each message's text, verdict, model and prompt version, and refuse everyone else.

The offline harness

- **E18-REQ-04 — Labelled file:** The harness shall read a file of messages, each with a human label of game, off-topic or unsure.
- **E18-REQ-05 — Measures:** The harness shall report, per label, precision and recall with a 95 percent interval, and the share of messages the judge asks the speaker about.
- **E18-REQ-06 — Cost and latency:** The harness shall report total cost at the configured prices and the median and 95th percentile latency.
- **E18-REQ-07 — Failures:** IF a judge call fails, THEN the harness shall count the message as unsure and report the failures separately.
- **E18-REQ-08 — Starter set:** The repository shall hold a starter labelled set of hand-written messages that includes messages arguing for their own label.
- **E18-REQ-09 — Self-arguing (INV-1):** The harness shall report how many self-arguing messages received the label they argued for.
- **E18-REQ-10 — Real talk stays out:** The repository shall ignore a folder for labelled files of real table talk.

Comparing judges

- **E18-REQ-11 — Candidates:** The harness shall run the current judge, a judge given the last three messages, a three-sample judge that counts disagreement as unsure, and a larger tier on the same labelled file.
- **E18-REQ-12 — Jev:** WHERE a Jev key is set, the harness shall also run Jev, and otherwise shall skip it and say so.
- **E18-REQ-13 — Side by side:** The harness shall print every candidate's measures in one table with an error-cost column that weighs a wrong "dropped" above a wrong "kept" and a wrong "unsure".
- **E18-REQ-14 — Scores:** The harness shall record any per-label scores a provider returns and state whether the Haiku response carries log probabilities.
- **E18-REQ-15 — Decision:** The repository shall hold a decision record naming the judge the owner chose and the numbers behind it.
- **E18-REQ-16 — Live judge unchanged:** The harness shall not change which judge the DM service runs.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| 1 | The owner measures the current relevance judge against a labelled set | E18-REQ-01 to E18-REQ-10 | INV-1, INV-6, INV-10 | OKR-1 |
| 2 | The owner tries candidate judges on the same set and records a decision | E18-REQ-11 to E18-REQ-16 | INV-1, INV-6, INV-10 | OKR-1 |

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
- Decision: 2026-12-29 — do not sign up for Jev yet: build the harness and measure the Haiku baseline first; the harness takes any judge, so Jev slots in later. Reading its retention terms and signing up is the owner's step and comes before any real talk is sent to it. Owner's decision.
- Decision: 2026-12-29 — do not depend on logprobs from Haiku; the harness records any scores a provider returns and story 2 states whether Haiku's response carries them. Owner's decision.
- Decision: 2026-12-29 — real player talk may be copied into a labelled set and sent to outside providers for the comparison at the owner's own table with the players' agreement; the set stays outside the repository; no real talk goes to Jev until its retention terms are read. Owner's decision.
- Decision: 2026-12-29 — build the tooling now with a starter set and run it on real talk after the first sessions; the epic finishes after play. Owner's decision.
- Decision: 2026-12-29 — two stories in one lane (measure the current judge, then compare candidates and decide); a third story to switch the judge is cut only if the numbers justify it. PO's cut.
- Note: story 17.2 already stores each judge call's model, input, output and verdict in the admin decision log, which covers most of the first "Done when" line; the prompt version, the export, the labelled set and the harness are what this epic adds.
- Note: the research found no independent accuracy test of Jev and warns that text arguing for a label can move its answer; treat its claims as unverified until measured here.
