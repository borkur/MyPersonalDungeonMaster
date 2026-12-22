---
tracker_id: ""
type: epic
title: "The site owner sees a table as the DM sees it, with the DM's decisions"
parent: initiative-my-personal-dungeon-master
covers: [CAP-17]
okrs: [OKR-1]
invariants: [INV-5, INV-11, INV-12]
sources:
  - _bmad-output/initiative-my-personal-dungeon-master/initiative-my-personal-dungeon-master.md
companions:
  - _bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md
after: [epic-scene-play, epic-accounts]
refined: false
risk: medium
---

# The site owner sees a table as the DM sees it, with the DM's decisions

## Description

The site owner opens any table in the web app and sees it from the DM's side: the context the DM worked from and a log of each decision the DM or the model made. The view is read-only. It waits on scene play, where the DM first narrates and decides, and on accounts, which provide sign-in and a confirmed email.

## Outcome

The site owner can tell why the DM did what it did at a table, without reading server logs.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | A group of 3-4 players finishes a session and asks to play again | None | One group does it | Not set | Not set | Owner asks the group after the session | Unsliced |

## Invariants

- **INV-5 — Private whispers:** The DM shall deliver a whisper only to the players it names.
- **INV-11 — Accounts only:** The DM service shall serve a table or a model call only to a caller with a signed-in, non-anonymous account.
- **INV-12 — Admin only:** The DM service shall serve the DM view only to a caller whose confirmed email is on the admin list.

## Done when

- A listed admin opens a table and sees the DM's context and its decision log (INV-12).
- A signed-in account that is not on the admin list is refused (INV-12, INV-11).
- A whisper between players never appears in the view; a whisper addressed to the DM does (INV-5).
- Each model decision since scene play shows its inputs, its output and the model used.

## Boundaries

- Non-goal: editing, replaying or steering the DM from the view; it is read-only.
- Non-goal: logs for players, which belong to epic-see-and-delete.
- Non-goal: roles or an admin per table; the admin is the site owner.
- Touch point: the decisions and context scene play produces — epic-scene-play records them; owner: epic-scene-play.
- Touch point: the confirmed-email check built for the creator allowlist — epic-accounts built it; this epic reuses it for a separate admin list.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/initiative-my-personal-dungeon-master.md`, section Capabilities (CAP-17)
- decision record — `docs/decisions/adr-relevance-verdict-is-a-marker.md` (the relevance verdict is the one model decision stored today)

## Notes

- Decision: 2026-12-22 — a new epic, not a story in an existing one: it needs an admin role, a read endpoint, a web screen and a decision log the DM service writes. Owner's decision.
- Decision: 2026-12-22 — the admin is the site owner only, from a separate admin email list in DM service configuration. Owner's decision.
- Decision: 2026-12-22 — the view shows whispers addressed to the DM and hides whispers between players, so INV-5 holds without an exception. Owner's decision.
- Decision: 2026-12-22 — ships after scene play, with no earlier slice. Owner's decision.
- Decision: 2026-12-22 — hobby stakes: no epic PRD, no UX design, no Winston document. Refine when scene play is built, since the first story depends on how scene play records DM decisions.
- Open question: How long are decision logs kept? Owner: Borkur.
- Open question: Does the view include the relevance verdicts from epic-table-channels? Owner: Borkur.
- Open question: Is the exact text of each model prompt shown and stored? It affects cost and what the log holds. Owner: Borkur.
