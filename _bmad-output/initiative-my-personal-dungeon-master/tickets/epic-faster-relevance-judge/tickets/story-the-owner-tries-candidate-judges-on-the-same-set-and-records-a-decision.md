---
tracker_id: ""
id: 2
type: story
title: "The owner tries candidate judges on the same set and records a decision"
parent: epic-faster-relevance-judge
covers: [E18-REQ-11, E18-REQ-12, E18-REQ-13, E18-REQ-14, E18-REQ-15, E18-REQ-16]
okrs: [OKR-1]
invariants: [INV-1, INV-6, INV-10]
context: ["_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md", "_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-faster-relevance-judge/epic-faster-relevance-judge.md", "_bmad-output/initiative-my-personal-dungeon-master/research-relevance-classification-with-a-cheap-mo/research-relevance-classification-with-a-cheap-mo.md", "_bmad-output/initiative-my-personal-dungeon-master/deferred-work.md"]
after: [1]
assignee: ""
refined: true
hitl: true
risk: low
---

# The owner tries candidate judges on the same set and records a decision

## Description

The harness runs the current judge and four candidates on the same labelled set and prints one comparison. The owner records which judge to use, with the numbers.

## Requirements

- **E18-REQ-11 — Candidates:** The harness shall run the current judge, a judge given the last three messages, a three-sample judge that counts disagreement as unsure, and a larger tier on the same labelled file.
- **E18-REQ-12 — Jev:** WHERE a Jev key is set, the harness shall also run Jev, and otherwise shall skip it and say so.
- **E18-REQ-13 — Side by side:** The harness shall print every candidate's measures in one table with an error-cost column that weighs a wrong "dropped" above a wrong "kept" and a wrong "unsure".
- **E18-REQ-14 — Scores:** The harness shall record any per-label scores a provider returns and state whether the Haiku response carries log probabilities.
- **E18-REQ-15 — Decision:** The repository shall hold a decision record naming the judge the owner chose and the numbers behind it.
- **E18-REQ-16 — Live judge unchanged:** The harness shall not change which judge the DM service runs.

## Invariants & Boundaries

- Binding invariants: `INV-1` (fiction only), `INV-6` (relevance), `INV-10` (ask when unsure).
- Must not change: the live judge and everything story 1 built.
- Out of scope: switching the live judge (a third story, cut only if the numbers justify it), training or fine-tuning.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E18-REQ-11 | Scripted models for each candidate and a small labelled file | Each candidate's measures appear, computed on the same messages | Unit test |
| E18-REQ-12 | Jev key unset, then set with a scripted Jev | Skipped with a note; then included | Unit test |
| E18-REQ-13 | Candidates with known errors | One table; the error-cost column weighs wrong "dropped" highest | Unit test |
| E18-REQ-14 | A response with and without scores | Scores recorded; the logprobs statement is correct | Unit test |
| E18-REQ-15 | After the run | A decision record exists with the chosen judge and numbers | Check |
| E18-REQ-16 | The harness runs | The DM service configuration and live judge are unchanged | Test |

Verify: Run the harness with all candidates on the starter set, read the side-by-side table, and see the Jev column skipped with a note when no key is set. Write the decision record from the numbers.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-faster-relevance-judge/epic-faster-relevance-judge.md`, section Requirements
- research — `_bmad-output/initiative-my-personal-dungeon-master/research-relevance-classification-with-a-cheap-mo/research-relevance-classification-with-a-cheap-mo.md`, sections D and F

## Notes

- Assumption: the larger tier is the narrator model, since both tiers are already configured.
- Assumption: the error-cost weights are set in the harness's configuration; the defaults are 3 for a wrong "dropped", 1 for a wrong "kept" and 0.5 for a wrong "unsure".
- The owner's steps: read Jev's retention terms and sign up before setting its key; send no real talk to Jev until then; write the decision record.
