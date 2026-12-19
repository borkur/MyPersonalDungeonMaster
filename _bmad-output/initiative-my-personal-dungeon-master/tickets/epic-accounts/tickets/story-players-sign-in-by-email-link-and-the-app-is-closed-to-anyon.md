---
id: 1
type: story
title: "Players sign in by email link and the app is closed to anyone else"
parent: epic-accounts
covers: [E16-REQ-01, E16-REQ-02, E16-REQ-03, E16-REQ-04, E16-REQ-05, E16-REQ-06, E16-REQ-07, E16-REQ-08, E16-REQ-09]
okrs: [OKR-1]
invariants: [INV-11]
context: [_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md, _bmad-output/initiative-my-personal-dungeon-master/tickets/epic-accounts/epic-accounts.md]
after: []
refined: true
hitl: true
risk: high
plan_checkpoint: true
---

# Players sign in by email link and the app is closed to anyone else

## Description

A visitor signs in with an email link, and a signed-out player who opens a join link signs in and lands on that join screen. Anonymous access is removed from the app, the DM service and the hosted project. A person configures the hosted sign-in and the email sender.

## Requirements

- **E16-REQ-01 — Sign-in screen:** WHILE a visitor is not signed in, the web app shall show the sign-in screen and no table data.
- **E16-REQ-01 — No anonymous sign-in call:** The web app shall make no anonymous sign-in request.
- **E16-REQ-02 — Request a link:** WHEN a visitor submits an email address, the web app shall ask for a sign-in link to be sent to it.
- **E16-REQ-02 — Link sent notice:** WHEN the link request succeeds, the web app shall tell the visitor to check their email.
- **E16-REQ-03 — Sign in:** WHEN a visitor opens a valid sign-in link, the web app shall sign the visitor in as the account for that email.
- **E16-REQ-04 — One account per email:** WHEN the same email signs in on another device, the web app shall sign in the same account.
- **E16-REQ-05 — Bad link:** IF a sign-in link is expired or already used, THEN the web app shall show an error and offer a new link.
- **E16-REQ-06 — Join after sign-in:** WHEN a signed-out visitor opens a join link, the web app shall sign the visitor in and then show that join screen.
- **E16-REQ-07 — Stay signed in:** WHEN a signed-in member reopens the app on the same device, the web app shall keep the member signed in.
- **E16-REQ-08 — No anonymous sign-in:** The hosted auth service shall allow no anonymous sign-in.
- **E16-REQ-09 — Anonymous refused (INV-11):** IF a request carries the token of an anonymous user, THEN the DM service shall refuse it and change nothing.
- **E16-REQ-09 — Every endpoint:** The DM service shall apply that refusal to every endpoint except health.

## Invariants & Boundaries

- Binding invariants: `INV-11` (accounts only).
- Must not change: membership-keyed access rules and Realtime (AD-8); the join, table, whisper and side-chat behavior for a signed-in member.
- Out of scope: the creator allowlist (story 16.2), passwords or other providers, sign out, migrating old anonymous members, rate limits.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E16-REQ-01 Sign-in screen | No session | Sign-in screen only; no table data; no anonymous request made | Component test |
| E16-REQ-02, 03 Sign in | Valid email, then its link | Link requested, notice shown, signed in as that account | Component test; the manual Verify |
| E16-REQ-04 Same account | The same email on a second profile | The same user id | Integration test against local Supabase |
| E16-REQ-05 Bad link | An expired or used link | Error and an offer of a new link | Component test |
| E16-REQ-06 Join after sign-in | A join link opened signed out | Sign-in first, then the join screen for that link | Component test; the manual Verify |
| E16-REQ-07 Stay signed in | Reopen on the same device | Still signed in | Component test |
| E16-REQ-08 No anonymous | An anonymous sign-in against the project | Refused | Integration test; the hosted check |
| E16-REQ-09 Refused | A token from an anonymous user on each endpoint | Refused, nothing stored, no model call | Integration test per endpoint |

Verify: On the deployed URL in a fresh browser see only the sign-in screen. Enter an email, open the link from the email, and be signed in. In a second fresh profile open a join link, sign in, and land on that join screen. Then send a request with a token from an anonymous sign-in and see it refused.

## References

- parent — `_bmad-output/initiative-my-personal-dungeon-master/tickets/epic-accounts/epic-accounts.md`, section Requirements
- architecture — `_bmad-output/initiative-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master/arch-spine-my-personal-dungeon-master.md`, AD-1, AD-8, AD-9
- deploy — `deploy/README.md`

## Notes

- hitl: a person turns off anonymous sign-ins and enables the email link on the hosted Supabase project, sets the redirect URLs for the Cloud Run web address, and sets up an email sender if the built-in one is too limited; the builder lists the steps in `deploy/README.md`.
- Assumption: the DM service tells an anonymous token from the claims the auth service returns for the user.
- Assumption: the service verifies each token with the auth service as it does today; the builder keeps that method.
- Risk: high — a mistake locks every player out or leaves a door open. Checks beyond the criteria: run the manual Verify on the deployed URL before the story is accepted, and confirm the old anonymous browser profile is refused and sent to the sign-in screen.
