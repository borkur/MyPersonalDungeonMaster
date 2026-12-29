---
tracker_id: ""
id: 1
type: story
title: "The owner measures the current relevance judge against a labelled set"
parent: epic-faster-relevance-judge
covers: [E18-REQ-01, E18-REQ-02, E18-REQ-03, E18-REQ-04, E18-REQ-05, E18-REQ-06, E18-REQ-07, E18-REQ-08, E18-REQ-09, E18-REQ-10]
okrs: [OKR-1]
invariants: [INV-1, INV-6, INV-10]
context: ["_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md", "_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-faster-relevance-judge/epic-faster-relevance-judge.md", "_bmad-output/initiative-my-personal-dungeon-master/research-relevance-classification-with-a-cheap-mo/research-relevance-classification-with-a-cheap-mo.md", "_bmad-output/initiative-my-personal-dungeon-master/deferred-work.md"]
after: []
assignee: ""
refined: true
hitl: true
risk: low
---

# The owner measures the current relevance judge against a labelled set

## Description

Every judge log entry carries a prompt version, an admin export lists a table's judged messages, and an offline harness scores the current judge on a labelled file. The owner labels messages, real ones after the first sessions.

## Requirements

- **E18-REQ-01 — Prompt version:** The DM service shall store the judge prompt's version on every judge log entry.
- **E18-REQ-02 — Version follows text:** WHEN the judge prompt text changes, the DM service shall store a different version on later entries.
- **E18-REQ-03 — Export:** WHEN an admin asks, the DM service shall return a table's judged messages with each message's text, verdict, model and prompt version, and refuse everyone else.
- **E18-REQ-04 — Labelled file:** The harness shall read a file of messages, each with a human label of game, off-topic or unsure.
- **E18-REQ-05 — Measures:** The harness shall report, per label, precision and recall with a 95 percent interval, and the share of messages the judge asks the speaker about.
- **E18-REQ-06 — Cost and latency:** The harness shall report total cost at the configured prices and the median and 95th percentile latency.
- **E18-REQ-07 — Failures:** IF a judge call fails, THEN the harness shall count the message as unsure and report the failures separately.
- **E18-REQ-08 — Starter set:** The repository shall hold a starter labelled set of hand-written messages that includes messages arguing for their own label.
- **E18-REQ-09 — Self-arguing:** The harness shall report how many self-arguing messages received the label they argued for.
- **E18-REQ-10 — Real talk stays out:** The repository shall ignore a folder for labelled files of real table talk.

## Invariants & Boundaries

- Binding invariants: `INV-1` (fiction only), `INV-6` (relevance), `INV-10` (ask when unsure).
- Must not change: the live judge, its verdicts, the side-chat question, the message marker, and the admin view's other contents.
- Out of scope: other candidate judges (story 2), switching the live judge, training a model, labelling tools beyond a plain file.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E18-REQ-01, 02 | A judge call, then a changed prompt text | Entry holds a version; a later entry holds a different one | Unit test |
| E18-REQ-03 | Admin and a member ask for a table's judged messages | Admin gets text, verdict, model, version; member refused | Integration test |
| E18-REQ-04, 05 | A labelled file with a scripted judge of known verdicts | Per-label precision, recall, intervals and the share asked match hand-computed values | Unit test |
| E18-REQ-06 | Scripted judge with known tokens and latencies | Cost and the two percentiles match | Unit test |
| E18-REQ-07 | A judge that raises on one message | Counted unsure; failures reported separately | Unit test |
| E18-REQ-08, 09 | The starter set | Includes self-arguing messages; the count that got the argued label is reported | Unit test |
| E18-REQ-10 | A file in the ignored folder | Git ignores it | Check |

Verify: Run the harness on the starter set (it needs `ANTHROPIC_API_KEY` and `EXTRACTOR_MODEL`) and read the report. Change a word in the judge prompt and see the version change on new judge entries in the admin view. As admin export a table's judged messages; as a member try it and be refused.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-faster-relevance-judge/epic-faster-relevance-judge.md`, section Requirements
- research — `_bmad-output/initiative-my-personal-dungeon-master/research-relevance-classification-with-a-cheap-mo/research-relevance-classification-with-a-cheap-mo.md`, section F
- decision record — `docs/decisions/adr-relevance-verdict-is-a-marker.md`

## Notes

- Assumption: the prompt version is a short hash of the prompt text, so it changes whenever the text does.
- Assumption: the export reads the admin decision log's judge entries and returns JSON an owner can turn into a labelling file; no new storage.
- Assumption: the harness is a command run with `uv run` that takes a labelled file path and prints a text report.
- The owner's step: label messages, about 150 per class from real play when it exists. The set stays outside the repository.
