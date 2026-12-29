---
title: 'The owner tries candidate judges on the same set and records a decision'
type: feature
ticket: 'story-the-owner-tries-candidate-judges-on-the-same-set-and-records-a-decision'
created: '2026-12-29'
status: built
baseline_revision: '15bd38285734d3b7bb22bac3eaaca8f48f9a6b45'
route: full
route_source: auto
risk: low
review: quick
review_source: auto
lenses_ran: [quick]
review_loop_iteration: 0
context: [_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md, _bmad-output/initiative-my-personal-dungeon-master/tickets/epic-faster-relevance-judge/epic-faster-relevance-judge.md, _bmad-output/initiative-my-personal-dungeon-master/research-relevance-classification-with-a-cheap-mo/research-relevance-classification-with-a-cheap-mo.md, _bmad-output/initiative-my-personal-dungeon-master/deferred-work.md]
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E18-REQ-11, E18-REQ-12, E18-REQ-13, E18-REQ-14, E18-REQ-15, E18-REQ-16, INV-1, INV-6, INV-10, OKR-1

**Problem:** The harness scores only the current judge, so there is nothing to compare it with and no recorded basis for keeping or switching it.

**Approach:** The harness runs the current judge and four candidates on the same labelled file, prints one comparison, and a decision record template is ready for the owner to fill from the numbers.

## Boundaries & Constraints

**Always:** Every candidate runs offline in the harness only, on the same messages in the same order, with the same measures as story 1. The candidates are: the current judge; the current prompt given the previous three messages of context; three samples of the current judge where any disagreement counts as unsure; the current prompt on the larger tier (the narrator model, with the narrator prices); and Jev when `JEV_API_KEY` is set. A labelled item may carry an optional `context` list of earlier messages; items without it give the context candidate no context. The error-cost column weighs a wrong "dropped" (a game message called off-topic) at 3, a wrong "kept" (an off-topic message called game) at 1 and a wrong "unsure" at 0.5, with the weights set in the harness's configuration. The harness records any per-label scores a provider returns and states whether the Haiku response carries log probabilities, from the actual response. A failed call counts as unsure and is reported, as in story 1. No labelled text appears in logs or errors. The decision record is a template in `docs/decisions/` with the numbers and the choice left for the owner to fill in; it says "undecided" until then.

**Never:** Changing which judge the DM service runs, its prompt, or its settings; switching to a candidate; sending labelled text to any provider other than the configured Anthropic account, and to Jev only when its key is set and the owner has read its terms; committing real table talk; training.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E18-REQ-11 | Candidates | Scripted models per candidate and a small labelled file | Each candidate's measures, computed on the same messages | A failed call counts as unsure |
| E18-REQ-12 | Jev | Key unset; then set with a scripted Jev | Skipped with a note; then included | Jev errors count as failures |
| E18-REQ-13 | Comparison | Candidates with known errors | One table; error-cost column weighs wrong "dropped" highest | — |
| E18-REQ-14 | Scores | A response with and without scores | Scores recorded; the log-probability statement matches the response | — |
| E18-REQ-15 | Record | The repository | A decision record template exists, saying undecided | — |
| E18-REQ-16 | Live judge | The harness runs | The DM service's judge and settings are unchanged | — |

</frozen-after-approval>

## Code Map

- `services/dm/src/dm/judge_eval.py` -- the harness from story 1: `Item`, `Outcome`, `run(judge, items)`, `score`, `format_report`, `main`.
- `services/dm/src/dm/relevance.py` -- `RelevanceJudge`, `SYSTEM_PROMPT`, `parse_verdict`, `Verdict`, `Judgment`; do not change them.
- `services/dm/src/dm/llm.py` -- `ClaudeAdapter(key, models)` with a `complete(tier, system, user)`; the larger tier is `ClaudeAdapter(key, {"extractor": NARRATOR_MODEL})`.
- `services/dm/src/dm/config.py`, `spend.py` -- narrator and extractor prices, `Pricing`.
- `_bmad-output/initiative-my-personal-dungeon-master/research-relevance-classification-with-a-cheap-mo/digests/jev-r1-1.md` -- what is known of Jev's request and response shape.
- `docs/decisions/` -- existing decision records for the format; `services/dm/evals/starter.jsonl`; `HOWTO.md`, `AGENTS.md`.

## Tasks & Acceptance

**Execution:**
- [ ] `services/dm/src/dm/judge_eval.py` -- add candidate judges behind one small interface (`judge(item) -> Judgment`), a `--candidates` option naming which to run (default all available), per-candidate scoring with each candidate's own model prices, the comparison table with the error-cost column, and the scores and log-probability statement
- [ ] `services/dm/src/dm/judge_eval.py` (or a small `judge_candidates.py`) -- context judge (prompt with up to three earlier messages as quoted data), three-sample judge, larger-tier judge, Jev judge behind a client the tests can script; Jev reads `JEV_API_KEY` and skips with a note when it is unset
- [ ] `services/dm/evals/starter.jsonl` -- add `context` to a few items and a few more items so the context candidate has something to use
- [ ] `docs/decisions/adr-relevance-judge-choice.md` -- template with the candidates, the numbers table to paste, the owner's choice marked undecided, and the error-cost weights
- [ ] `services/dm/tests/test_judge_eval.py` -- unit tests for every matrix row with scripted models
- [ ] `HOWTO.md`, `AGENTS.md`, `services/dm/.env.example` -- the candidates, `JEV_API_KEY` (optional, not for the DM service), the owner's steps

**Acceptance Criteria:**
- E18-REQ-13: The comparison table prints every candidate's measures and error cost in one table.
- E18-REQ-16: The harness leaves the DM service's judge, prompt and settings unchanged.

## Implementation Notes

## Plan Change Log

## Review Triage Log

Quick review (one reviewer). E18-REQ-11..16 met; cost maths, larger tier, skip logic, privacy and the untouched live judge confirmed.

| Verdict | Route | Finding and evidence |
|---|---|---|
| medium | patch | The context and Jev reports printed the current judge's prompt hash. Each candidate now reports the hash of the prompt it used (Jev n/a). |
| medium | patch | The "text goes to Jev" warning printed after the run, and a Jev key in the environment includes Jev by default. The warning now prints before any Jev call; docs say not to set the key until the terms are read. |
| medium | patch | Provider scores were only counted. The report now prints the mean score per label; docs say so. |
| low | patch | Duplicate `--candidates` names ran twice (now rejected); unused parameter removed; the starter set's two context-only items lower non-context candidates by design (documented); decision template gets a "Jev terms read" line; the REQ-16 test now pins the live prompt's hash. |
| low | defer | `ProbingClaude.complete` copies the base adapter's call and can drift; the log-probability statement pools responses from candidates that share an adapter and cannot say the API offers no such option; a larger tier runs with the default 512 token and 20 s limits; samples sum latency. |

## Design Notes

The decision record cannot hold numbers until the owner runs the harness on real talk after the first sessions, so this story ships the template and the owner fills it; the epic closes when they do. The three-sample judge relies on the model's default randomness, since the model port sends no temperature; if samples never differ the candidate behaves like the current judge, which the report will show. Jev's request shape comes from the research digest, which is vendor material; the Jev judge is exercised only with a scripted client until the owner has an account, so its real-service behavior stays unverified and the report says so. The larger tier reuses the narrator model so no new setting is needed.

## Verification

**Commands:**
- `cd services/dm && uv run pytest` -- expected: pass
- `cd services/dm && uv run --env-file .env python -m dm.judge_eval evals/starter.jsonl` with the keys and `NARRATOR_MODEL` set -- expected: a comparison table (Jev skipped with a note)

**Manual checks (if no CLI):**
- After the first sessions the owner runs the harness on a labelled real-talk file, pastes the table into the decision record and fills in the choice.
