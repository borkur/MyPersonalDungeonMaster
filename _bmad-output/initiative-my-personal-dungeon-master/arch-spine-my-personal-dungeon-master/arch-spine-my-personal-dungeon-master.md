---
title: "Architecture Spine: MyPersonalDungeonMaster"
template: arch-spine
label: "Architecture Spine"
version: 1.0.0
category: delivery
status: final
created: 2026-12-15
updated: 2026-12-15
sources:
  - _bmad-output/initiative-my-personal-dungeon-master/initiative-my-personal-dungeon-master.md
  - _bmad-output/initiative-my-personal-dungeon-master/brainstorm-ai-dungeon-master/brainstorm-ai-dungeon-master.md
---

# Architecture Spine: MyPersonalDungeonMaster

The consistency contract the 15 epics build under. Hobby stakes, so it fixes only what two epics could get incompatibly wrong.

## Table of Contents

- [Context and inherited invariants](#context-and-inherited-invariants)
- [Design paradigm and boundaries](#design-paradigm-and-boundaries)
- [AI and probabilistic boundaries](#ai-and-probabilistic-boundaries)
- [Invariants and decisions](#invariants-and-decisions)
- [Consistency conventions](#consistency-conventions)
- [Stack](#stack)
- [Structural seed and operations](#structural-seed-and-operations)
- [Contract index](#contract-index)
- [Capability map](#capability-map)
- [Explicitly deferred decisions](#explicitly-deferred-decisions)
- [Open questions](#open-questions)

## Context and inherited invariants

Driving ticket: [initiative-my-personal-dungeon-master.md](../initiative-my-personal-dungeon-master.md). Brainstorm: [brainstorm-ai-dungeon-master.md](../brainstorm-ai-dungeon-master/brainstorm-ai-dungeon-master.md). No parent enterprise spine and no code exist, so nothing is ratified from a codebase.

- **Success measure (OKR-1):** a group of 3-4 players finishes a session and asks to play again. Passable is one group; Good and Excellent are not set. It is measured by asking the group, so no numeric latency or throughput bound binds any decision here.
- **Invariants every decision below was checked against:** fiction-only input (INV-1), canon witness (INV-2), rules source (INV-3), frozen world (INV-4), private whispers (INV-5), relevance (INV-6), own trust only (INV-7), NPCs obey rules (INV-8), SRD attribution (INV-9), ask when unsure (INV-10).
- **Shared nouns:** table (one campaign group), member (a player at a table), session, event, NPC, whisper, trust, scope (who may see a row).
- **Confirmed by the owner (2026-12-15):** Python preferred, Supabase accepted, players join by link with accounts in the backlog, React for the web app, the DM service runs as a container locally or on Google Cloud, and both a Claude and a Gemini API key are available. Claude is built first, Gemini second, and the per-session spend ceiling is $5. A local LLM may come later.

## Design paradigm and boundaries

**Paradigm:** a server-authoritative modular monolith. A Python DM service owns every game-state write and every LLM call. The Supabase database is the system of record and enforces who can read what. The TypeScript web app is a thin view that reads through the database's access rules and acts only through the DM service.

```mermaid
flowchart LR
  PWA["Web app (PWA)<br/>TypeScript"] -->|actions| DM["DM service<br/>Python"]
  PWA -->|reads and live updates<br/>through access rules| DB[("Supabase<br/>Postgres, Auth, Realtime")]
  DM -->|writes events and projections<br/>service role| DB
  DM -->|LLM port| LLM["LLM provider<br/>Claude first"]
  DM -->|reads| SRD[("SRD snapshot<br/>in Postgres")]
```

**Entity ownership.** The DM service writes `event`, `npc_fact`, `trust`, `message` and `session`. Supabase Auth owns identity. Row-level security owns visibility. The web app writes nothing to game tables directly. The SRD snapshot is read-only at runtime.

**Backbone.** Auth is a Supabase anonymous sign-in per link join, mapped to a `member` row. Audit is the append-only event log. Telemetry that proves OKR-1 is a `session` row with start and finish times, which supports the owner's manual question to the group.

## AI and probabilistic boundaries

The LLM is probabilistic. Deterministic code keeps authority over everything that must hold.

| Step | Owner | Fallback on outage, bad output or low confidence |
| --- | --- | --- |
| Narration, NPC voicing, NPC choices | LLM (narrator tier) | Post a "the DM pauses" notice and retry once; commit nothing |
| Game-relevance judgment, memory extraction, recall selection | LLM (extractor tier) | Treat as unsure and ask in the side chat (INV-10) |
| Auth, visibility, scope assignment | Code and database rules | None; fail closed |
| Committing events, trust and memory | Code, from validated structured output | Reject and log; never commit free text |
| Canon witness check (INV-2) | Code | Hold the claim as unconfirmed |
| Dice and rules arithmetic | Code, against the SRD snapshot | Ask the player to roll or restate |

- **Grounding before the model sees it.** Context is assembled per audience scope by code. Shared narration never receives whisper or private content (AD-6).
- **Injection posture.** Player text arrives as untrusted data wrapped as an in-world action. The model has no tools that cause side effects. Only code commits (AD-5).
- **Model tiers.** A `narrator` tier and an `extractor` tier, set in configuration with no model ids hard-coded. Claude and Gemini both sit behind one port, and a local model can be added later (AD-4).
- **Circuit breakers.** A $5 per-session spend ceiling and a maximum number of LLM calls per player action (AD-10).
- **Eval gates before shipping an epic.** A trickster test for epic 6, a whisper-leak test for epics 2 and 3, and a rules-citation test for epic 5. Thresholds are pass or fail, since OKR-1 sets no numeric bound.
- **Trace logging.** Log token counts, scope, latency and errors. Do not log message content by default. [ASSUMPTION: players are friends and content logging is off unless the owner turns it on for debugging.]

## Invariants and decisions

### AD-1 — Server-authoritative game state
- **Binds:** all
- **Prevents:** two epics both letting the client write events, trust or secrets, so state disagrees and private data leaks.
- **Rule:** Only the DM service writes game tables, using the service role. The web app never writes them.
- **Why:** INV-4, INV-5 and INV-7 hold only if one trusted place decides what is committed.

### AD-2 — Visibility is data, enforced by database rules
- **Binds:** E02, E03, E04, E08, E11, E12
- **Prevents:** each epic inventing its own "who can see this" check.
- **Rule:** Every row a player could read carries a scope: `table`, a list of member ids, or `dm_only`. Row-level security filters reads by the caller's membership. No endpoint returns rows by bypassing it.
- **Why:** a bug in app code cannot leak a whisper or another player's trust (INV-5, INV-7).

### AD-3 — An append-only event log is the memory spine
- **Binds:** E03, E04, E06, E07, E08, E11, E12, E13
- **Prevents:** memory, trust and recaps each keeping a private copy that drifts.
- **Rule:** Events are appended and never edited. NPC memory, trust, recaps and the spotlight ledger are projections that can be rebuilt from events. A delete is a tombstone event the projections honor.
- **Why:** the canon witness rule (INV-2) and see-and-delete need one record of what happened.

### AD-4 — The LLM sits behind a provider-agnostic port
- **Binds:** E03, E04, E05, E09, E14, E15
- **Prevents:** one vendor's calls spread through the code, blocking a second provider or a local model.
- **Rule:** All model calls go through one interface with `narrator` and `extractor` tiers, structured output, streaming, and a token-count return. Model ids live in configuration. Each provider is one adapter, and the same eval gates run against every adapter.
- **Why:** the owner holds Claude and Gemini keys and may add a local model. [ADOPTED] Claude and Gemini are both supported. The Claude adapter is built first; the Gemini adapter follows.

### AD-5 — The model proposes, code commits
- **Binds:** E03, E04, E06, E09
- **Prevents:** free-text model output changing game state, and prompt injection with side effects.
- **Rule:** The model returns structured output checked against a schema. Code validates it against the rules and the canon witness check, then commits. The model has no write tools.
- **Why:** INV-1, INV-2 and INV-8.

### AD-6 — Scoped model calls
- **Binds:** E02, E03, E04, E12
- **Prevents:** a whisper's content leaking into narration the whole table sees.
- **Rule:** Code builds each call's context for one audience scope. Shared narration receives table-visible facts plus `dm_only` facts, and never whisper content. A whisper reply is a separate call whose output carries the recipients' scope, assigned by code.
- **Why:** INV-5.

### AD-7 — The SRD is a pinned local snapshot
- **Binds:** E05, E09, E10, E13, E14
- **Prevents:** runtime dependence on a third-party API, and non-SRD content reaching players.
- **Rule:** Import a pinned copy of the SRD 5.2 documents into Postgres, filtered to SRD documents only. Rules answers cite snapshot entries. One shared component shows the attribution wherever SRD content appears.
- **Why:** INV-3 and INV-9. Open5e serves `srd-2024` but promises no uptime. [ASSUMPTION: the import source is the Open5e `srd-2024` document, pending the attribution check in Open questions.]

### AD-8 — Join by link, with membership as the access key
- **Binds:** E01, E02, E10
- **Prevents:** access rules keyed on anonymous status, which break when accounts arrive.
- **Rule:** A table link grants an anonymous sign-in and a `member` row. Row-level security keys on membership, not on whether the user is anonymous. A later account links to the same user and keeps its membership.
- **Why:** accounts are a backlog item. After linking, the client token can still say anonymous until the session refreshes, so rules must not depend on that claim.

### AD-9 — A Python DM service and a TypeScript web app
- **Binds:** all
- **Prevents:** logic split across two languages with no clear owner.
- **Rule:** All game and LLM logic lives in the Python DM service. The TypeScript web app holds presentation only, because a browser app needs JavaScript or TypeScript.
- **Why:** the owner prefers Python, and the Python ecosystem fits LLM orchestration.

### AD-10 — Spend and loop circuit breakers
- **Binds:** E03, E04, E09, E12
- **Prevents:** a runaway loop or a long session spending without limit.
- **Rule:** Each session has a token or spend ceiling, and each player action has a maximum number of LLM calls. On breach the DM pauses and tells the table why.
- **Why:** metered cost. The ceiling is $5 per session, set by the owner on 2026-12-15, and lives in configuration.

### AD-11 — The world changes only inside a played session
- **Binds:** all
- **Prevents:** scheduled jobs or background tasks advancing the story.
- **Rule:** World state changes only through events committed during an open session. No scheduler writes world state.
- **Why:** INV-4.

### AD-12 — The DM service ships as one container image
- **Binds:** all
- **Prevents:** code that works only on one machine or only on one cloud.
- **Rule:** The DM service builds as a single container image configured only through environment variables. The same image runs locally and on Google Cloud. Local development uses the container plus the Supabase CLI.
- **Why:** the owner wants to run it locally or on Google Cloud. A local container can also reach a model running on the same machine.

## Consistency conventions

| Concern | Convention |
| --- | --- |
| Database names | `snake_case` tables and columns, singular table names |
| Python and TypeScript names | PEP 8 in Python, `camelCase` in TypeScript, the same domain noun in both |
| IDs | UUIDs generated in the database |
| Times | UTC `timestamptz`, ISO 8601 in the API |
| Event types | past-tense `snake_case`, for example `npc_recalled` |
| Scope values | `table`, `members`, `dm_only`, as one enum shared by all epics |
| Errors | `{ "error": { "code", "message" } }`, with no stack traces or private data |
| Mutation | Only through DM service endpoints; never direct client writes |
| Config and secrets | Environment variables on the server; no secret in the web app |
| Logging | Structured JSON; no message content by default |
| Tests | An epic that touches scope or model output ships its eval gate from the AI section |

## Stack

Versions below were not verified today. Each is pinned when epic 1 builds, from the vendor's current stable release.

| Name | Version | Note |
| --- | --- | --- |
| Python | pin at build | [ASSUMPTION: current stable] |
| FastAPI | pin at build | DM service HTTP and streaming |
| Anthropic Python SDK | pin at build | Claude adapter behind the LLM port |
| Google GenAI Python SDK (`google-genai`) | pin at build | Gemini adapter; a web check showed it on PyPI at a 2.x release. Confirm Gemini model ids against the live model list before pinning |
| Docker | pin at build | Image for the DM service; local development and Google Cloud |
| Supabase (Postgres, Auth, Realtime) | hosted | Row-level security and anonymous sign-in are documented features |
| Postgres extensions | `pgvector` and full-text search | Recall and SRD search; the choice between them is deferred to epic 4 |
| TypeScript, Vite, React | pin at build | React confirmed by the owner |
| PWA tooling | pin at build | [ASSUMPTION: a Vite PWA plugin] |

The Python service plus Supabase choice is recorded in AD-1, AD-2 and AD-9, and the container in AD-12. [ASSUMPTION: Google Cloud Run is the first hosted target for the image, because it runs containers and scales to zero; any container host works.]

## Structural seed and operations

- **Environments:** local (Supabase CLI and the DM container) and one hosted environment. The hosted Supabase free tier pauses idle projects, so a live campaign should use a paid plan. [ASSUMPTION: from a research check, to be confirmed on Supabase's pricing page.]
- **Cost envelope:** hosting roughly $0 to $25 a month, plus metered LLM spend capped at $5 per session (AD-10). [ASSUMPTION: a research check estimated about $1.50 for a 3-hour session of 150 turns on Claude Sonnet 5.5 with prompt caching, and about $3.15 without; thinking tokens excluded. Gemini prices could not be confirmed from a clean source.]
- **Backups and scaling:** rely on the Supabase project's backups. Scale is one table at a time, 3-4 players, so no scaling work is planned.
- **Pre-ship gates:** the trickster test, whisper-leak test and rules-citation test named in AI and probabilistic boundaries.

```
apps/web/            TypeScript PWA
services/dm/         Python DM service (FastAPI) and its Dockerfile
supabase/            migrations, row-level security policies, seed
data/srd/            pinned SRD snapshot and import script
```

```mermaid
erDiagram
  TABLE ||--o{ MEMBER : has
  TABLE ||--o{ SESSION : holds
  MEMBER ||--o{ CHARACTER : plays
  SESSION ||--o{ EVENT : appends
  EVENT ||--o{ MESSAGE : renders
  TABLE ||--o{ NPC : contains
  NPC ||--o{ NPC_FACT : remembers
  NPC ||--o{ TRUST : holds
  CHARACTER ||--o{ TRUST : earns
  SRD_ENTRY }o--|| TABLE : "read by"
```

## Contract index

| Contract | Status | Owning epic | Canonical path |
| --- | --- | --- | --- |
| Event schema | Stubbed | E04 | to be written in that epic's architecture document |
| Message and scope schema | Stubbed | E02 | to be written in that epic's architecture document |
| LLM port interface | Stubbed | E03 | to be written in that epic's architecture document |
| SRD entry schema | Stubbed | E05 | to be written in that epic's architecture document |

## Capability map

| Epic | Capability | Lives in | Governing decisions |
| --- | --- | --- | --- |
| E01 | Table app | `apps/web`, `supabase/` | AD-8, AD-9, AD-12 |
| E02 | Table channels | `apps/web`, `services/dm` | AD-1, AD-2, AD-6, AD-8 |
| E03 | Scene play | `services/dm` | AD-1, AD-4, AD-5, AD-6, AD-10, AD-11 |
| E04 | Campaign memory | `services/dm`, `supabase/` | AD-2, AD-3, AD-5, AD-6, AD-10 |
| E05 | Rules lookup | `services/dm`, `data/srd/` | AD-4, AD-7 |
| E06 | Canon integrity | `services/dm` | AD-3, AD-5 |
| E07 | Recap sessions | `services/dm` | AD-3 |
| E08 | Spotlight fairness | `services/dm` | AD-2, AD-3 |
| E09 | Hidden stakes | `services/dm` | AD-4, AD-5, AD-7, AD-10 |
| E10 | Quick onboarding | `apps/web`, `services/dm` | AD-7, AD-8 |
| E11 | See and delete | `apps/web`, `supabase/` | AD-2, AD-3 |
| E12 | Co-pilot mode | `services/dm`, `apps/web` | AD-2, AD-6, AD-10 |
| E13 | Parchment export | `apps/web` | AD-3, AD-7 |
| E14 | Rules dial | `services/dm` | AD-4, AD-7 |
| E15 | DM voice | `services/dm` | AD-4 |

## Explicitly deferred decisions

| Decision | Owner | Revisit when |
| --- | --- | --- |
| Row-level security policy SQL | E02 | before any whisper is stored |
| Event schema fields and projections | E04 | before the first memory story |
| Prompt design and streaming transport | E03 | at the first narrated reply |
| Recall ranking: vector, full-text, or both | E04 | when recall quality is measured |
| PWA offline behavior | E01 | at the first installable build |
| SRD refresh process | E05 | when a new SRD point release appears |
| Co-pilot protocol and handoff | E12 | when the core wave is done |
| A local-model adapter | after v1 | when the owner wants to run offline |
| A cross-provider quality comparison (Claude vs Gemini) | E03 | when the Gemini adapter lands, to choose the default |
| Accounts | backlog | after the first group plays |
| Voice and audio | later | after text v1 |

## Open questions

- Gemini model ids and prices: the pricing snapshots conflicted, and some showed a price change on 2027-01-01. Verify on the live page before pinning. Owner: Winston, at E03.
- Claude model ids and prices were reported by a research check but not re-verified by me. Re-verify before pinning. Owner: Winston, at E03.
- Exact SRD 5.2.1 attribution wording: copy it from the PDF's legal page, and check whether `srd-2024` matches 5.2.1. Owner: Borkur. Needed by E05.
- A local model works with the container run locally; the hosted service cannot reach it without a tunnel. Owner: Borkur. Needed when switching.
- Legal review of rules licensing before any commercial plan. Owner: Borkur.
