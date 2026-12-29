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
refined: true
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

## Requirements

Access

- **E17-REQ-01 — Admin list:** The DM service shall read the admin emails from the `ADMIN_EMAILS` setting, compared case-insensitively, and treat an unset setting as no admin.
- **E17-REQ-02 — Admin only (INV-12, INV-11):** IF the caller has no signed-in non-anonymous account with a confirmed email on the admin list, THEN the DM service shall refuse every DM view request and return nothing.

The view

- **E17-REQ-03 — Table list:** WHEN an admin asks, the DM service shall return every table with its name, creator, member count and whether a session is open.
- **E17-REQ-04 — DM context:** WHEN an admin opens a table, the DM service shall return the characters, the NPC roster, the unanswered kept table talk, the session state and the session's spend and ceiling.
- **E17-REQ-05 — No whispers (INV-5):** The DM service shall leave every whisper and side-chat message out of the DM view.
- **E17-REQ-06 — Read only:** The DM service shall offer no request that changes anything through the DM view.
- **E17-REQ-07 — Admin screen:** WHEN the signed-in account is on the admin list, the web app shall show a link to the admin screen, and the screen shall list the tables and show the chosen table's view.

The decision log

- **E17-REQ-08 — Record:** WHEN the DM service makes a model call, it shall store one entry holding the table, session, kind (opening scene, reply or relevance judgment), model and tier, input text, output text, tokens, cost, outcome and time.
- **E17-REQ-09 — Failed call:** IF a model call fails or returns invalid output, THEN the DM service shall store an entry that names the error and holds no output.
- **E17-REQ-10 — Stops:** WHEN the spend ceiling or the call cap stops the DM without a call, the DM service shall store an entry naming the cause.
- **E17-REQ-11 — Bounds:** IF an input or an output is over 30,000 characters, THEN the DM service shall store the first 30,000 characters and mark the entry as cut.
- **E17-REQ-12 — Admin-only storage (INV-12):** The DM service shall keep the log readable only through the DM view, never to table members by any request or live feed.
- **E17-REQ-13 — No whispers (INV-5):** The DM service shall store as input only what the model received, which holds no whisper.
- **E17-REQ-14 — Retention:** WHEN a table is deleted, the DM service shall delete that table's log entries.
- **E17-REQ-15 — Log shown:** WHEN an admin opens a table, the DM service shall return its entries newest first, relevance verdicts included.
- **E17-REQ-16 — Storing fails:** IF storing an entry fails, THEN the DM service shall record an error label and leave the call's outcome unchanged.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| 1 | The site owner opens any table and sees what the DM sees | E17-REQ-01 to E17-REQ-07 | INV-5, INV-11, INV-12 | OKR-1 |
| 2 | The view shows a log of every model decision | E17-REQ-08 to E17-REQ-16 | INV-5, INV-12 | OKR-1 |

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
- Decision: 2026-12-29 — decision logs are kept as long as their table and deleted with it; no expiry job. Owner's decision.
- Decision: 2026-12-29 — the view includes the relevance verdicts from epic-table-channels, as log entries. Owner's decision.
- Decision: 2026-12-29 — each entry stores the exact input and output text, capped at 30,000 characters each; the log is readable only through the admin view. Owner's decision.
- Decision: 2026-12-29 — two stories in one lane: the view first (the admin gate and the context), then the log; the log changes the scene and judge code the view does not touch. PO's cut.
- Source conflict: the Description and a touch point say epic-scene-play records the DM's decisions. It does not: stories 3.1 to 3.3 log labels, counts and costs only, never text. The decision log is therefore new work here (story 2).
- Source conflict: the 2026-12-22 decision says the view shows whispers addressed to the DM. No such whisper exists; whispers go between players only and the DM never reads one (INV-5). E17-REQ-05 hides every whisper; the owner confirms or changes this when approving the stories.
