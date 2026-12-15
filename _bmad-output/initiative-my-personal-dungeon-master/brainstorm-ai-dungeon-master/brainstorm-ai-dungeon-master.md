# Intent: LLM-driven Dungeon Master

## Intent
An LLM acts as the Dungeon Master for real tabletop RPG groups, whether together in one room or on Zoom. D&D comes first, with the design ready for more systems later. v1 is text-first, with audio and video later, on a cloud backend with an installable web app (PWA).

## Users and context
- Real campaign groups playing one campaign together. Not an MMO.
- The world is frozen between sessions: it persists as campaign memory but does not advance.
- No rival factions, only the players' party and NPCs.
- Through-line: the product is a memory-keeper and fairness-maker for a table, more than a storyteller.

## Heart of the product (user's five picks)
1. NPC memories: NPCs recall past events in character, timed to matter.
2. The DM tracks everything but keeps only game-relevant info (pizza talk is discarded).
3. A side chatbox where the DM asks whether talk was game-related, so the story is not interrupted.
4. Players see their own character's trust levels.
5. A DM attention-grabbing phrase that gets the whole table's attention before it addresses everyone.

## v1 requirements

### Core (six confirmed Musts, none parked)
- Campaign memory with per-character NPC trust and NPC secrets.
- Typed text input with a shared area and private whispers (DM to a subset of players).
- D&D SRD 5.2 rules lookup from a real source, not model memory.
- Canon witness rule: a claim about the past enters memory only if it matches the event log or 2+ players independently confirm it. Fiction-only channel: player speech and text are in-world actions, never instructions to the DM. Out-of-fiction requests go through a separate labelled rules query box.
- Recap-first sessions: a 60-second "previously on" opens each session, and a one-line cliffhanger is saved at close.
- PWA with cloud storage.

### Secondary (after the Musts)
- Should:
  - Spotlight ledger and per-player spotlight dial. The ledger is a private fairness meter, and the DM designs scenes for quiet players. The dial sets how the DM may draw each player in.
  - Hidden stakes: the DM rolls consequences from a fixed world state and danger budget, so "yes, and" costs something.
  - Three-question character onboarding.
  - See-and-delete: players see what was recorded about them and can delete it.
- Could:
  - Co-pilot mode for a human DM.
  - Parchment export (printable keepsake).
  - Rules dial, from cinematic to by-the-book.
  - Per-campaign DM voice and personality.
- Co-pilot and the rules dial are the largest items and the first to cut.

### Not in v1
- Room mic and speaker identification.
- Zoom/Meet/Teams integrations.
- Table seismograph.
- Screen-dark mode.
- Audio/video generation.
- Other systems beyond the design hook.

## Decisions made
- Rejected a world that advances between sessions. The world persists as memory only, with no rival factions.
- Continuous listening with relevance filtering, rather than wake-phrase-only.
- The DM uses a special phrase to grab the table's attention.
- Players can see their own character's trust levels.
- The six Musts are confirmed for v1 as core.
- Should and Could items become secondary v1 requirements, after the Musts.
- The coach's Won't list was proposed and the user did not challenge it.
- The five heart-of-product picks listed above.

## Key design insights
- Memory loop: listen, filter, ask in side chat when unsure, store, NPC recalls at the right moment, player sees trust. Memory is the product and the DM is its interface.
- The side chat is the control panel of memory. It also hosts joke-or-canon and the canon witness rule.
- Trust cards and see-and-delete are two views of one memory surface.
- NPC recall timing and the spotlight ledger are one scheduler deciding what the DM surfaces next.
- The attention phrase is the audio skeleton of a text "DM's turn" notification. Design text v1 so voice slots in later.
- Tension to design: tracking everything vs. players' right to see and delete it.
- One engine could serve two modes (app as DM, or co-pilot for a human DM) on the same campaign memory.

## Rules and licensing findings
- D&D SRD 5.2 is CC-BY-4.0: irrevocable, commercial use allowed with attribution. Future SRDs are also CC-BY-4.0.
- D&D Beyond has no official public API. Unofficial endpoints are unsupported and may change, so avoid depending on it.
- Pathfinder 2e is under the ORC license: derivative content must be published under ORC (share-alike). No official Paizo API was found.
- Unverified: whether Open5e serves SRD 5.2.
- Idea needing legal review: users import their own books privately. Ship SRD content as the default rules pack, with per-system packs.

## Open questions
- Who pays: one host or each player?
- What happens to campaign data, and who owns it, when a player leaves?
- How much latency can an exchange tolerate before the scene feels dead?
- Dice: physical dice read out, or digital?
- How does a player contest a ruling without killing the mood?
- How does the DM handle silence (wait, nudge, or narrate)?
- Sequencing: the app as the DM vs. as a co-pilot for a human DM.
