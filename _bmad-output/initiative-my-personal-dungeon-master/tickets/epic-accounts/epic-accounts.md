---
tracker_id: ""
type: epic
title: "Only signed-in accounts reach the DM, and only listed hosts create tables"
parent: initiative-my-personal-dungeon-master
covers: [CAP-16]
okrs: [OKR-1]
invariants: [INV-11]
sources:
  - _bmad-output/initiative-my-personal-dungeon-master/initiative-my-personal-dungeon-master.md
companions:
  - _bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md
after: [epic-table-channels]
refined: true
risk: high
---

# Only signed-in accounts reach the DM, and only listed hosts create tables

## Description

The hosted app lets anyone with the URL sign in anonymously, create a table and post messages, and each shared message costs a paid model call. This epic replaces anonymous access with an account that signs in by an email link, and lets only an allowlist of emails create a table. Joiners need an account and a valid join link.

## Outcome

A stranger with the URL can neither create a table nor spend model tokens, and the owner's players sign in by email and join by link.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | A group of 3-4 players finishes a session and asks to play again | None | One group does it | Not set | Not set | Owner asks the group after the session | Unsliced |

## Invariants

- **INV-11 — Accounts only:** The DM service shall serve a table or a model call only to a caller with a signed-in, non-anonymous account.

## Requirements

Sign-in

- **E16-REQ-01 — Sign-in screen:** WHILE a visitor is not signed in, the web app shall show the sign-in screen and no table data.
- **E16-REQ-02 — Request a link:** WHEN a visitor submits an email address, the web app shall ask for a sign-in link to be sent to it.
- **E16-REQ-03 — Sign in:** WHEN a visitor opens a valid sign-in link, the web app shall sign the visitor in as the account for that email.
- **E16-REQ-04 — One account per email:** WHEN the same email signs in on another device, the web app shall sign in the same account.
- **E16-REQ-05 — Bad link:** IF a sign-in link is expired or already used, THEN the web app shall show an error and offer a new link.
- **E16-REQ-06 — Join after sign-in:** WHEN a signed-out visitor opens a join link, the web app shall sign the visitor in and then show that join screen.
- **E16-REQ-07 — Stay signed in:** WHEN a signed-in member reopens the app on the same device, the web app shall keep the member signed in.

No anonymous access

- **E16-REQ-08 — No anonymous sign-in:** The hosted auth service shall allow no anonymous sign-in.
- **E16-REQ-09 — Anonymous refused (INV-11):** IF a request carries the token of an anonymous user, THEN the DM service shall refuse it and change nothing.

Creating tables

- **E16-REQ-10 — Allowlist (INV-11):** IF the caller's email is not on the creator allowlist, THEN the DM service shall create no table and return a forbidden error.
- **E16-REQ-11 — Allowlist source:** The DM service shall read the creator allowlist from configuration and compare emails ignoring case.
- **E16-REQ-12 — Fail closed:** IF the creator allowlist is empty or unset, THEN the DM service shall let no one create a table.
- **E16-REQ-13 — Confirmed email:** The DM service shall match the allowlist only against an email the auth service has confirmed.
- **E16-REQ-14 — Invitation notice:** IF table creation is refused as forbidden, THEN the web app shall tell the player that creating a table is by invitation.

## Done when

- A visitor with no account sees only the sign-in screen and gets in with an email link (E16-REQ-01, E16-REQ-03).
- A signed-out player who opens a join link signs in and lands on that join screen, then joins (E16-REQ-06).
- A request with an anonymous token is refused, and the hosted project allows no anonymous sign-in (E16-REQ-08, E16-REQ-09).
- A signed-in email that is not on the allowlist cannot create a table and is told it is by invitation; a listed email can (E16-REQ-10, E16-REQ-14).
- On the deployed URL a stranger can neither create a table nor spend model tokens (INV-11).

## Boundaries

- Non-goal: passwords, Google or other sign-in providers, and account recovery beyond a new email link.
- Non-goal: moving anonymous members to accounts; old anonymous tables are abandoned.
- Non-goal: sign out, profile pages, removing a member, or deleting an account.
- Non-goal: per-member or per-table rate limits and spend ceilings, which belong to epic-scene-play and `deferred-work.md`.
- Touch point: join link, join endpoint and create-table endpoint — epic-table-app and epic-table-channels built them; this epic changes who may call them. Owner: this epic.
- Touch point: the hosted Supabase project, the Cloud Run service and its environment — a person changes them (see `deploy/README.md`).

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/initiative-my-personal-dungeon-master.md`, section Capabilities (CAP-16)
- architecture — `_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md`, AD-1, AD-2, AD-8, AD-9
- built before — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-table-app/epic-table-app.md`, E01-REQ-03 and E01-REQ-07

## Notes

- Decision: 2026-12-19 — replan: the hosted app lets anyone with the URL sign in anonymously, create a table and spend tokens, so accounts and sign-in move from the backlog to before epic-scene-play. Owner's decision.
- Decision: 2026-12-19 — hobby stakes, so no epic PRD, no UX design and no Winston document. Specialist offers skipped.
- Decision: 2026-12-19 — everyone signs in, joiners too: no anonymous access remains. Supersedes E01-REQ-03 ("without an account"). Owner's decision.
- Decision: 2026-12-19 — sign-in is an email link (magic link). Owner's decision.
- Decision: 2026-12-19 — only an allowlist of emails can create a table; any signed-in account with a valid join link can join. Owner's decision.
- Decision: 2026-12-19 — start fresh: existing anonymous members and tables are abandoned, not migrated. Owner's decision.
- Decision: 2026-12-19 — AD-8's anonymous sign-in is superseded here; its rule that access rules key on membership, not on the anonymous flag, still holds. The spine's "Accounts: backlog" deferral is now stale; a fresh chat with Winston can update the spine, and nothing here waits on it.
- Decision: 2026-12-19 — sliced into two stories, in build order: sign in by email link with no anonymous access, then the creator allowlist. The allowlist needs a confirmed email, which the first story provides.
- Assumption: the allowlist is one environment variable of comma-separated emails on the DM service; changing it needs a redeploy.
- Assumption: the hosted auth service's built-in email sender may be too limited for real use; the builder checks the current Supabase documentation and, if it is, a person sets up a mail sender.
- Assumption: the email link opens the web app, which finishes the sign-in; the builder fixes the redirect settings for local and hosted.
- Assumption: Realtime and row-level security keep keying on membership (AD-8), so no policy changes.
- Parked: sign out and account deletion, until a player asks.
