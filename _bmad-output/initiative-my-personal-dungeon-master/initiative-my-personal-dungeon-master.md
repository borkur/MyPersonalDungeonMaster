---
tracker_id: ""
type: initiative
title: "Groups of 3-4 players finish a session with an AI Dungeon Master and ask to play again"
okrs: [OKR-1]
sources:
  - _bmad-output/initiative-my-personal-dungeon-master/brainstorm-ai-dungeon-master/brainstorm-ai-dungeon-master.md
  - _bmad-output/initiative-my-personal-dungeon-master/brainstorm-ai-dungeon-master/ideas.md
companions:
  - _bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md
after: []
risk: medium
---

<!-- Container contract: hold only the reconciled contract — Outcome, OKRs, verbatim Capabilities (`INIT-01..`, `CAP-N`, `E01..`), EARS Invariants, `Done when`, Boundaries, typed `References`, and `Notes`. Keep full PRD prose, journeys, and architecture backlinked in `sources:` or `companions:`. -->

# Groups of 3-4 players finish a session with an AI Dungeon Master and ask to play again

## Description

MyPersonalDungeonMaster is an LLM-driven Dungeon Master for real tabletop groups playing one campaign together, in one room or on a call. It starts as D&D on the SRD 5.2 with typed input in an installable web app. Its edge is campaign memory: NPCs remember what the table did and bring it up when it matters. The design leaves room for voice, more rules systems, and other tools later. Brainstorm: `brainstorm-ai-dungeon-master/`.

## Outcome

A group of 3-4 players runs a full D&D session with the AI Dungeon Master and asks to play again (OKR-1).

## OKRs

<!-- Preserve `OKR-N` IDs, Passable/Good/Excellent bounds, and measurement rules verbatim from the parent PRD or source. -->

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Children |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | A group of 3-4 players finishes a session and asks to play again | None | One group does it | Not set | Not set | Owner asks the group after the session | All epics (manual measure) |

## Capabilities

<!-- Preserve upstream `INIT-01..` (program), `CAP-N` / `E01..` (initiative), or `BR-N` / `R<n>` (non-PRD/legacy) IDs verbatim without renumbering. -->

Core (the six confirmed Musts, plus CAP-15 added at slicing, CAP-16 added at replan and CAP-17 added 2026-12-22; CAP-18 is a later improvement added the same day):

| ID | Capability / Workstream | Owning Children | OKRs Moved |
| --- | --- | --- | --- |
| CAP-1 | Campaign memory: NPCs remember table events, hold secrets, track trust per character, recall at moments that matter; players see their own character's trust | epic-campaign-memory | OKR-1 |
| CAP-2 | Table channels: typed input, a shared area, private whispers, and a side chat where the DM asks whether talk was game-related; a DM's-turn notification | epic-table-channels | OKR-1 |
| CAP-3 | D&D rules lookup from the SRD 5.2 source | epic-rules-lookup | OKR-1 |
| CAP-4 | Canon integrity: the canon witness rule and a fiction-only input channel | epic-canon-integrity | OKR-1 |
| CAP-5 | Recap-first sessions: a "previously on" opening and a saved one-line cliffhanger | epic-recap-sessions | OKR-1 |
| CAP-6 | Installable web app (PWA) with cloud storage | epic-table-app | OKR-1 |
| CAP-15 | Scene play: the DM narrates scenes, voices every NPC and decides NPC actions in response to typed player actions | epic-scene-play | OKR-1 |
| CAP-16 | Accounts: players sign in by email link, no anonymous access, and only allowlisted emails create a table | epic-accounts | OKR-1 |
| CAP-17 | Admin DM view: the site owner sees a table as the DM sees it, with a log of the DM's decisions | epic-admin-dm-view | OKR-1 |

Secondary (built after the core):

| ID | Capability / Workstream | Owning Children | OKRs Moved |
| --- | --- | --- | --- |
| CAP-7 | Spotlight fairness: a private spotlight ledger and a per-player dial for how the DM draws them in | epic-spotlight-fairness | OKR-1 |
| CAP-8 | Hidden stakes: the DM rolls consequences from a fixed world state and danger budget | epic-hidden-stakes | OKR-1 |
| CAP-9 | Three-question character onboarding | epic-quick-onboarding | OKR-1 |
| CAP-10 | See and delete: players see what was recorded about them and delete it | epic-see-and-delete | OKR-1 |
| CAP-11 | Co-pilot mode for a human DM (largest; first to cut) | epic-copilot-mode | OKR-1 |
| CAP-12 | Parchment export: a printable session keepsake | epic-parchment-export | OKR-1 |
| CAP-13 | Rules dial, from cinematic to by-the-book (largest; first to cut) | epic-rules-dial | OKR-1 |
| CAP-14 | Per-campaign DM voice and personality | epic-dm-voice | OKR-1 |
| CAP-18 | Faster relevance judge: measure the judge on real table talk and try a faster, cheaper decision model (Jev is the candidate) | epic-faster-relevance-judge | OKR-1 |

## Invariants

<!-- Binary rules in EARS Ubiquitous or Unwanted syntax (`INV-N` / `RULE-N` preserved verbatim). Active voice, named subject, <= 25 words, zero vague qualifiers. -->

- **INV-1 — Fiction only:** The DM shall treat player speech and text as in-world actions and never as instructions to the DM.
- **INV-2 — Canon witness:** The DM shall record a claim about past events as canon only when the event log matches it or two players confirm it.
- **INV-3 — Rules source:** The DM shall resolve rules from the SRD 5.2 source and never from model memory alone.
- **INV-4 — Frozen world:** The campaign world shall change only through events at a played session.
- **INV-5 — Private whispers:** The DM shall deliver a whisper only to the players it names.
- **INV-6 — Relevance:** The DM shall keep only game-relevant table talk.
- **INV-10 — Ask when unsure:** IF the DM is unsure whether talk is game-relevant, THEN the DM shall ask in the side chat before storing it.
- **INV-7 — Own trust only:** The DM shall show each player the trust levels of their own character only.
- **INV-8 — NPCs obey rules:** An NPC shall act within the same game rules as a player character.
- **INV-9 — Attribution:** The app shall display the SRD 5.2 CC-BY-4.0 attribution wherever it presents SRD content.
- **INV-11 — Accounts only:** The DM service shall serve a table or a model call only to a caller with a signed-in, non-anonymous account.
- **INV-12 — Admin only:** The DM service shall serve the DM view only to a caller whose confirmed email is on the admin list.

## Done when

<!-- Three to six verifiable end checks tied to `OKR-N` Passable/Good bounds, rollout gates, and production measurement. -->

- A group of 3-4 players finishes one session and asks to play again (OKR-1 Passable).
- That session opens with a recap and closes with a saved cliffhanger, and uses CAP-1 to CAP-6 and CAP-15.
- A test session with a trickster player shows a false "you promised" claim and an instruction-injection attempt both rejected (INV-1, INV-2).
- A whisper reaches only its named recipients, and a player sees only their own character's trust (INV-5, INV-7).
- On the deployed URL a stranger can neither create a table nor spend model tokens (INV-11).

## Boundaries

<!-- Explicit non-goals, cross-domain limits, and consumed touch points (`- Touch point: [unit] — [usage]; owner: [child]`). -->

- Non-goal: room microphone and speaker identification.
- Non-goal: Zoom, Meet, Teams, and Slack integrations.
- Non-goal: audio and video generation.
- Non-goal: table seismograph and screen-dark mode.
- Non-goal: RPG systems beyond D&D (the design leaves a hook for rules packs).
- Non-goal: a world that advances between sessions, rival factions, or an MMO.
- Non-goal: depending on D&D Beyond content or APIs.

## References

<!-- `type — location, section`, using `{project-root}`-relative paths or URLs. -->

- architecture — `_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md` (AD-1 to AD-12)
- brainstorm — `_bmad-output/initiative-my-personal-dungeon-master/brainstorm-ai-dungeon-master/brainstorm-ai-dungeon-master.md`
- brainstorm log — `_bmad-output/initiative-my-personal-dungeon-master/brainstorm-ai-dungeon-master/ideas.md`
- pitch — `_bmad-output/initiative-my-personal-dungeon-master/brainstorm-ai-dungeon-master/pitch.html`
- license — D&D SRD 5.2, CC-BY-4.0

## Notes

<!-- Unsettled items only (`Assumption:`, `Open question:`, `Unknown:`, `Parked:`, `Decision:`, `Source conflict:`, `Waits on ... because:`, `Dropped:`). Cut if empty. -->

- Decision: 2026-12-15 — hobby project for the owner and friends; keep process light. If it grows, product questions below go to John.
- Decision: 2026-12-15 — added CAP-15 (scene play) because no capability owned the DM narrating and voicing NPCs.
- Decision: 2026-12-15 — sliced into 15 epics, one per capability, core wave (epics 1-7) then secondary (8-15). Memory follows scene play. OKR-1 has no instrumentation epic; the owner asks the group.
- Decision: 2026-12-15 — talk to Winston about the architecture before refining epic 1.
- Assumption: In text v1 the DM attention phrase is a DM's-turn notification; voice comes later.
- Decision: 2026-12-19 — replan: the deployed app let anyone with the URL spend model tokens, so accounts (CAP-16, epic-accounts) moved from the backlog to before epic-scene-play. Players sign in by email link, no anonymous access, and only allowlisted emails create a table. Owner's decision.
- Decision: 2026-12-22 — added CAP-17 (epic-admin-dm-view): the site owner views a table as the DM sees it, with a log of the DM's decisions. It follows epic-scene-play and epic-accounts. Owner's decision.
- Decision: 2026-12-22 — added CAP-18 (epic-faster-relevance-judge) from the relevance-judge research: measure the judge on real talk and try a faster, cheaper decision model later. Owner's decision.
- Open question: Who pays, one host or each player? Owner: Borkur.
- Open question: Who owns campaign data when a player leaves? Owner: Borkur.
- Open question: How much latency can an exchange tolerate? Owner: Borkur.
- Open question: Are dice physical and read out, or digital? Owner: Borkur.
- Open question: How does a player contest a ruling without killing the mood? Owner: Borkur.
- Open question: How does the DM handle silence: wait, nudge, or narrate? Owner: Borkur.
- Open question: Build the AI as DM first and co-pilot later, or the reverse? Owner: Borkur.
- Open question: Does Open5e serve SRD 5.2, or do we bundle the text? Owner: Winston.
- Open question: Legal review of rules licensing before any commercial plan. Owner: Borkur.
- Open question: Good and Excellent bounds for OKR-1. Owner: Borkur.
