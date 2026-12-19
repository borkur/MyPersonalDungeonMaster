---
title: 'Show a dropped message in italics with a discreet icon'
type: feature
ticket: ''
created: '2026-12-19'
status: built
baseline_revision: '5902a9b0dbf50e7175a4b1011090d34567b8d42d'
route: oneshot
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - docs/decisions/adr-relevance-verdict-is-a-marker.md
  - _bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-channels/epic-table-channels-retrospective.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** INV-6, INV-10 (epic-table-channels retrospective action A1, findings F1 and F6; owner decision 2026-12-19)

**Problem:** The DM judges a message off-topic and marks it `dropped`, but the shared list shows it like any other, so the table cannot tell. The judge sets the marker with an UPDATE after the insert, and the web app only re-reads on INSERT.

**Approach:** Read the marker with each message. Show a `dropped` message in italics with a discreet icon in front that carries the text "judged off-topic". Nothing is hidden. Every other message, including a null marker (old rows), looks as before. Re-read on UPDATE of `message` too. Web app only; the read stays row-level-security read-only (AD-1).

**Success signal:** In the two-profile drive, an off-topic message first appears normal, then turns italic with the icon within a few seconds, for everyone, without a reload.

</frozen-after-approval>

## Implementation Notes

Oneshot: a web-only change of roughly 100 lines with its tests, in the existing list and subscription code. Resolved without asking: the icon is a small text glyph (⊘) so it renders alike on every platform, with a title and an accessible name; everyone at the table sees it, the sender included.

## Review Triage Log

Pass 1 (quick): 1 patch, 1 deferred, 3 rejected.

- ADR stale (medium, patched): `docs/decisions/adr-relevance-verdict-is-a-marker.md` said nothing reads the marker yet. Added a dated update note; the decision stands.
- Epic wording still says "only after the answer" (low, deferred): reconciling INV-10 and `Done when` is a spec edit for `bmad-agent-po` (retrospective A1); recorded in deferred-work.md.
- Every UPDATE on `message` reloads six queries (low, rejected): at most two extra reloads per message, overlapping ones are discarded by the `latest` counter; a narrower re-read adds structure for no visible gain.
- Only one test fixture sets `dropped` (low, rejected): the other mocks leave it undefined, which is falsy and untyped, so nothing breaks.
- The live "turns italic without reload" signal has no automated check (low, rejected): the Realtime test covers the UPDATE signal and the marker read; the end-to-end look is the manual drive named in the plan.
