# Working with BMad in this repo

This project is planned with [BMad](https://docs.bmad-method.org), a set of AI skills that run inside Claude Code. The skills, their settings and everything we produce are committed to git, so **git is how we collaborate**: you pull the latest, add to it on a branch, and open a pull request. Nobody needs to be online at the same time.

## What you need

- [Claude Code](https://claude.com/claude-code) (the CLI, desktop app or an IDE extension)
- [`uv`](https://docs.astral.sh/uv/), which the BMad skills use to run their scripts
- Git, and access to this repository

You do **not** need to run the BMad installer. The skills (`.claude/skills/`) and settings (`_bmad/`) are already in the repo.

## First time

```bash
git clone git@github.com:borkur/MyPersonalDungeonMaster.git
cd MyPersonalDungeonMaster
claude
```

Then read [`README.md`](README.md) and the one-page pitch in `_bmad-output/initiative-my-personal-dungeon-master/brainstorm-ai-dungeon-master/`. If BMad asks about first-run setup, say `bmad` and follow it. Your personal state stays on your machine and is git-ignored.

## Where things live

| Path | What | Commit it? |
|---|---|---|
| `_bmad-output/` | Everything we produce: brainstorms, intent docs, later PRDs and tickets | Yes |
| `_bmad/config.toml` | Shared project settings | Yes, through a PR |
| `_bmad/custom/` | Team overrides of BMad skills | Yes, through a PR |
| `AGENTS.md` | The project's instructions for AI agents (read by `CLAUDE.md`) | Yes, through a PR |
| `.claude/skills/` | The installed BMad skills | Only when updating BMad |

## Ways to take part

### 1. React to what's there (no AI needed)

Read the pitch and the intent doc, then open a **GitHub issue** or a **PR comment** with your reaction, a question, or an idea. The "Open questions" in the intent doc are a good place to start.

### 2. Run your own brainstorm session (recommended for new ideas)

Each person gets their own session folder, which avoids merge conflicts:

```bash
git pull
git switch -c brainstorm/<your-name>-<topic>
claude
```

In Claude Code, say `help me brainstorm <your topic>`. It runs `bmad-brainstorming` and creates a new folder such as `_bmad-output/brainstorm-<topic>/`. When you finish:

```bash
git add _bmad-output
git commit -m "Brainstorm: <topic>"
git push -u origin brainstorm/<your-name>-<topic>
```

Then open a pull request. Borkur will read it, and you can talk it through in the PR.

### 3. Extend the existing brainstorm

When you start a session, BMad lists earlier sessions and offers to resume them. You can resume ours, but this is where collisions happen, so:

- `ideas.md` is an **append-only log**. Always branch first and `git pull` before you start.
- If two people appended to the same file, git reports a conflict at the end of the file. Keep **both** sides' lines, in either order, and delete the conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`).
- Prefer starting a new session over resuming one. It is cleaner.

### 4. Pick up the next stage

The intent doc is written as input for BMad's planning agents. Ask Claude Code for **Sofia** (product owner) to turn it into an initiative and tickets, or **John** (product manager) for a PRD. Do this on a branch and open a PR, and tell Borkur first so we don't both do it.

## Rules of the road

- **Never push straight to `main`.** Branch, push, open a PR. Borkur merges.
- **Pull before you start**, and again before you push: `git pull --rebase origin main`.
- **One topic per branch**, named `brainstorm/...`, `docs/...` or `plan/...`.
- **Keep AI output honest.** Read what BMad writes before you commit it. It can be confidently wrong, especially about licensing and about rules.
- **Don't commit secrets or personal data.** If you're unsure about a file, leave it out.
- **Edits to `AGENTS.md`, `_bmad/config.toml` or `_bmad/custom/`** change how everyone's AI behaves. Put them in their own small PR with a clear description.

## Useful things to say to Claude Code

| Say | What happens |
|---|---|
| `bmad help` or `where do I start?` | The BMad Agent advises on the next step |
| `help me brainstorm <topic>` | Runs a brainstorming session |
| `bmad update` | Updates BMad (do this in its own PR) |
| `bmad status` | Shows what's installed and what's missing |

## Stuck?

Ask Borkur, or ask the BMad Agent in Claude Code: `bmad, how do I ...?`
