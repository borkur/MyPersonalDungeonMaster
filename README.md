# MyPersonalDungeonMaster

A Dungeon Master for the rest of us!

An LLM-driven Dungeon Master for real tabletop RPG groups, whether they sit around one table or meet on Zoom. It is not an MMO: the people play one campaign together, and the world only moves when the table plays.

**Status:** a working v1 is being built. Players sign in by email link, a table has a shared channel, private whispers and a side chat, and the DM service judges which messages belong to the game. Scene play comes next.

**Stack:** a Python DM service (FastAPI, `services/dm/`), an installable React web app (`apps/web/`), and Supabase for the database, auth and Realtime (`supabase/`). It deploys to Google Cloud Run.

**Run it yourself:** see [`HOWTO.md`](HOWTO.md). To host it, see [`deploy/README.md`](deploy/README.md).

## The idea in short

- **Memory is the product, and the DM is its interface.** NPCs remember what the table did, keep their own secrets, and bring things up at the moment they matter.
- **Listens to everything, keeps only the game.** Table chatter such as ordering pizza is discarded. When the DM is unsure, it asks in a side chat so the story isn't interrupted.
- **Players see their own character's trust levels** with each NPC. There is a shared table area and private whispers.
- **Fair to everyone at the table.** Quiet players and remote players are not lost.
- **Hard to exploit.** A claim about the past only becomes canon if the event log or several players confirm it, and player input is treated as in-world action, never as instructions to the DM.
- **Open rules.** D&D comes first on the SRD 5.2, which is CC-BY-4.0. Other systems come later as rules packs.
- **Text first, voice later.** Cloud backend, installable web app (PWA).

## Read the brainstorm

All of it lives in [`_bmad-output/initiative-my-personal-dungeon-master/brainstorm-ai-dungeon-master/`](_bmad-output/initiative-my-personal-dungeon-master/brainstorm-ai-dungeon-master/):

| File | What it is |
|---|---|
| [`pitch.html`](_bmad-output/initiative-my-personal-dungeon-master/brainstorm-ai-dungeon-master/pitch.html) | One-page pitch. Start here. |
| [`brainstorm-ai-dungeon-master.md`](_bmad-output/initiative-my-personal-dungeon-master/brainstorm-ai-dungeon-master/brainstorm-ai-dungeon-master.md) | Intent doc: the decisions, the v1 scope, the open questions. |
| [`brainstorm.html`](_bmad-output/initiative-my-personal-dungeon-master/brainstorm-ai-dungeon-master/brainstorm.html) | Illustrated keepsake of the whole session. |
| [`ideas.md`](_bmad-output/initiative-my-personal-dungeon-master/brainstorm-ai-dungeon-master/ideas.md) | The raw session log (about 100 ideas, in time order). |

The `.html` files are self-contained. Download them and open them in a browser, since GitHub shows the source and not the rendered page.

## v1 scope

- **Core:** campaign memory with NPC trust and secrets; typed input with a shared area and private whispers; D&D SRD 5.2 rules lookup; the canon witness rule and a fiction-only input channel; recap-first sessions; PWA with cloud storage.
- **Secondary:** spotlight ledger and dial, hidden stakes, three-question onboarding, see-and-delete, co-pilot mode for a human DM, parchment export, a rules dial, per-campaign DM voice.
- **Later:** room mic and speaker identification, Zoom/Meet/Teams, audio and video generation, other RPG systems.

## Open questions

Who pays, who owns campaign data when a player leaves, how much latency a spoken exchange can tolerate, how dice are handled, how a player contests a ruling, and how the DM handles silence. Licensing needs a proper legal review before any commercial plan.

## Join in

Want to add ideas, push back, or run your own session? See [`BMAD.md`](BMAD.md).

## License

See [`LICENSE`](LICENSE).
