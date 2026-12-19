---
id: 2
type: story
title: "Only allowlisted emails can create a table"
parent: epic-accounts
covers: [E16-REQ-10, E16-REQ-11, E16-REQ-12, E16-REQ-13, E16-REQ-14]
okrs: [OKR-1]
invariants: [INV-11]
context: [_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md, _bmad-output/initiative-my-personal-dungeon-master/tickets/epic-accounts/epic-accounts.md]
after: [1]
refined: true
hitl: true
risk: medium
---

# Only allowlisted emails can create a table

## Description

The DM service lets only emails on a configured allowlist create a table, and the web app tells anyone else that creating a table is by invitation. A person sets the allowlist on the hosted service.

## Requirements

- **E16-REQ-10 — Allowlist (INV-11):** IF the caller's email is not on the creator allowlist, THEN the DM service shall create no table and return a forbidden error.
- **E16-REQ-11 — Allowlist source:** The DM service shall read the creator allowlist from configuration and compare emails ignoring case.
- **E16-REQ-12 — Fail closed:** IF the creator allowlist is empty or unset, THEN the DM service shall let no one create a table.
- **E16-REQ-13 — Confirmed email:** The DM service shall match the allowlist only against an email the auth service has confirmed.
- **E16-REQ-14 — Invitation notice:** IF table creation is refused as forbidden, THEN the web app shall tell the player that creating a table is by invitation.
- **E16-REQ-14 — Joining unaffected:** WHEN a signed-in account that is not listed opens a valid join link, the DM service shall add it as a member.

## Invariants & Boundaries

- Binding invariants: `INV-11` (accounts only).
- Must not change: joining by link, the join link controls, and every endpoint other than create-table.
- Out of scope: a screen to edit the allowlist, invitations sent by the app, per-member spend limits.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E16-REQ-10 Refused | A signed-in unlisted email creates a table | Forbidden error, no table, no member | Integration test |
| E16-REQ-10, 11 Listed | A listed email, in a different letter case | Table created | Integration test |
| E16-REQ-12 Fail closed | Allowlist empty, then unset | Forbidden for every caller | Unit test |
| E16-REQ-13 Confirmed | A token whose email is not confirmed | Forbidden | Unit test |
| E16-REQ-14 Notice | The create request is refused | The invitation notice, no table | Component test |
| E16-REQ-14 Join | An unlisted account opens a valid link | Joins as a member | Integration test |

Verify: On the deployed URL, with your own email in the allowlist, sign in and create a table. Sign in with another email that is not listed, see creating a table refused with the invitation notice, then open the first table's join link as that account and join it.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-accounts/epic-accounts.md`, section Requirements
- architecture — `_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md`, AD-1, AD-12
- deploy — `deploy/README.md`

## Notes

- hitl: a person sets the allowlist variable on the Cloud Run service and redeploys; the builder adds the variable to `.env.example` and `deploy/README.md`.
- Assumption: the allowlist is one environment variable of comma-separated emails, so changing it needs a redeploy.
- Assumption: a token's email counts as confirmed only when the auth service reports it confirmed; a magic-link sign-in confirms it.
