---
title: 'The owner measures the current relevance judge against a labelled set'
type: feature
ticket: 'story-the-owner-measures-the-current-relevance-judge-against-a-labelled-set'
created: '2026-12-29'
status: built
baseline_revision: '3b8050751655b8f79648f4fb8e2de69ee906ff14'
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

**Traces:** E18-REQ-01, E18-REQ-02, E18-REQ-03, E18-REQ-04, E18-REQ-05, E18-REQ-06, E18-REQ-07, E18-REQ-08, E18-REQ-09, E18-REQ-10, INV-1, INV-6, INV-10, OKR-1

**Problem:** Nobody has measured how well the relevance judge sorts table talk, and the judge's prompt version is not recorded, so no change to it can be compared.

**Approach:** Store a prompt version on every judge log entry, add an admin export of judged messages with their verdicts, and add an offline harness that scores the current judge on a labelled file, with a starter set in the repository.

## Boundaries & Constraints

**Always:** The prompt version is a short hash of the judge's system prompt text, computed in code, so it changes whenever the text does. The export is admin-only (the same gate as the admin view), service-only in the database, reads only the judge entries of the decision log, and returns JSON. The harness runs offline: it takes a labelled file path, builds the judge from the same code the DM service uses, calls the model with `ANTHROPIC_API_KEY` and `EXTRACTOR_MODEL`, and writes nothing to Supabase. Labels are `game`, `off-topic` or `unsure`; a verdict maps `relevant` to game and `not_relevant` to off-topic. A failed call counts as unsure and is also reported as a failure. Intervals are 95 percent Wilson intervals. Cost uses the configured extractor prices. The starter set holds only hand-written messages. Real labelled talk lives in a folder the repository ignores.

**Never:** Changing the live judge, its prompt text, its verdicts, the side-chat question or the message marker; switching models; any other candidate judge (story 2); sending any labelled file anywhere but the model provider already configured; committing real table talk.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E18-REQ-01, 02 | Version | A judge call, then a changed prompt text | Entry holds a version; a later entry holds a different one | — |
| E18-REQ-03 | Export | Admin and a member ask for a table's judged messages | Admin: text, verdict, model, version per message; member 403 | 401 without a token; 404 unknown table |
| E18-REQ-04, 05 | Scoring | A labelled file and a scripted judge | Per-label precision, recall, 95 percent intervals, share asked | Empty label class reports "n/a" |
| E18-REQ-06 | Cost, latency | Scripted tokens and latencies | Cost at configured prices; median and 95th percentile | — |
| E18-REQ-07 | Failure | A judge call raises | Counted unsure; failures reported separately | — |
| E18-REQ-08, 09 | Starter set | The shipped file | Includes self-arguing messages; reports how many got the argued label | — |
| E18-REQ-10 | Real talk | A file in the ignored folder | Ignored by git | — |

</frozen-after-approval>

## Code Map

- `services/dm/src/dm/relevance.py` -- `SYSTEM_PROMPT`, `RelevanceJudge.judge` returns `Judgment` (verdict, usage, latency, model, input, output); `Verdict`.
- `services/dm/src/dm/decisions.py` -- `record_call` writes entries; `Decision` in `tables.py`; judge entries are written in `main.py` `_judge_message`.
- `supabase/migrations/` latest `20261223000000_dm_decision.sql` (table `dm_decision`, `record_decision`, `admin_table_view`) -- new migration for the version column, `record_decision` update and the export function.
- `services/dm/src/dm/main.py` -- `admin_only` and the `/admin/tables` routes; `services/dm/src/dm/spend.py` `Pricing`, `config.py` price settings and `EXTRACTOR_MODEL`.
- `.gitignore`, `services/dm/pyproject.toml`, `HOWTO.md`, `AGENTS.md`.

## Tasks & Acceptance

**Execution:**
- [ ] `supabase/migrations/<next>_judge_prompt_version.sql` -- `dm_decision.prompt_version text`; `record_decision` takes it (default null, so existing callers keep working); `admin_judged_messages(table)` returns judge entries (kind `judgment`) oldest first with the judged text, verdict, model, prompt version and time, service-only with `search_path = public`; `admin_table_view` decisions include the version
- [ ] `services/dm/src/dm/relevance.py` -- `PROMPT_VERSION` computed from `SYSTEM_PROMPT`; `Judgment` carries it
- [ ] `services/dm/src/dm/tables.py`, `decisions.py`, `main.py`, `tests/test_tables_unit.py` -- `Decision.prompt_version`, `record_call` passes it for judge entries, store method and `FakeStore` twin for the export, `GET /admin/tables/{id}/judged` behind `admin_only`
- [ ] `services/dm/src/dm/judge_eval.py` -- the harness: `uv run python -m dm.judge_eval <labelled file>` reading JSON Lines (`{"text": ..., "label": ..., "argues_for": optional}`), running the current judge, and printing the report (per-label precision, recall and intervals, share asked, failures, cost, median and 95th percentile latency, self-arguing result)
- [ ] `services/dm/evals/starter.jsonl` -- hand-written starter messages across the three labels, including self-arguing ones; the existing live-test examples seed it
- [ ] `.gitignore` -- ignore `services/dm/labelled/`
- [ ] `services/dm/tests/` -- unit tests for the version, the scoring maths against hand-computed values, intervals, failures, cost and latency percentiles, the self-arguing report and the file parser; an integration test for the export and its refusal of members
- [ ] `HOWTO.md`, `AGENTS.md` -- how to run the harness and where real labelled files go

**Acceptance Criteria:**
- E18-REQ-02: Changing one character of the judge's system prompt changes the stored version.
- E18-REQ-05: Given scripted verdicts, the reported precision, recall and share asked equal hand-computed values.

## Implementation Notes

## Plan Change Log

## Review Triage Log

Quick review (one reviewer). All of E18-REQ-01..10 met; scoring maths, privacy and the unchanged live judge confirmed.

| Verdict | Route | Finding and evidence |
|---|---|---|
| low | patch | Unset extractor prices printed a silent $0 cost. The report now says cost is not meaningful. |
| low | patch | Failed calls skewed the latency percentiles. Excluded; the sample count and method are printed. |
| low | patch | Docs gave the command without `--env-file .env`, and did not say a failed judge call shows as `unsure` with an error in the export. Fixed. |
| info | note | The plan says kind `judgment`; the log and the export use `judge`, and they match. The frozen block is human-owned and was left as written. |
| info | defer | The export would fail on one non-JSON judge input; every writer emits JSON today. |

## Design Notes

The export reads the decision log rather than adding storage, so it covers messages judged since story 17.2 shipped. The judged text sits inside the stored judge input as JSON (`{"message": ...}`); the export returns the text itself. The prompt version is derived, not hand-maintained, so it cannot go stale. The harness maps the three verdicts to the three labels and counts "asked" as the share that came back unsure, which is what makes the speaker get a side-chat question. Wilson intervals suit small per-label counts. Nothing here changes what the DM does with a message.

## Verification

**Commands:**
- `cd services/dm && uv run pytest` -- expected: pass
- With local Supabase (set `supabase/.temp/rest-version` to v16.8 first, restore v17.1 after): `cd services/dm && uv run pytest` -- expected: pass
- `cd services/dm && uv run python -m dm.judge_eval evals/starter.jsonl` with `ANTHROPIC_API_KEY` and `EXTRACTOR_MODEL` set -- expected: a report

**Manual checks (if no CLI):**
- A person labels messages from real play into a file under `services/dm/labelled/` and runs the harness on it.
