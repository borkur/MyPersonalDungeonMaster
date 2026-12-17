# Review log: story 2.5 join screen shows the table's name

Target: commit 9994236

## 1 — setup — start

Session: unavailable · Timestamp: 2026-12-17

- Action: created narrative and log for the walkthrough of commit 9994236.
- Open: the story's manual two-profile check has not been run; plan Verification lists it.

## 2 — blocks 2-3 — second opinion on the endpoint

Session: unavailable · Timestamp: 2026-12-17

- Action: fresh subagent read the migration, `join_target`, `table_name_for_link` and the join-link migration for leaks and enumeration.
- Result: no real finding. Response is name-only; function revoked from public/anon/authenticated; unknown, revoked and malformed tokens give the same 404; Dockerfile uses `--no-access-log`. Accepted as-is: closed table's name shown on a valid token (per story); local plain `uvicorn` logs request paths (dev-only, pre-existing for POST).
- Evidence: services/dm/src/dm/main.py:210, supabase/migrations/20261217100000_join_link_table_name.sql

## 3 — blocks 4-5 — presented; drive of the two-profile check

Session: unavailable · Timestamp: 2026-12-17

- Action: presented blocks 4 and 5; drove the plan's manual check on local Supabase (DM on 8001, web on 5173, separate profiles).
- Result: all passed per the user: name shows on a valid link before joining; revoked, malformed and unknown links show the error with no name and no form; closed table still shows its name and refuses on joining; no form flash.
- Open: migration `20261217100000` not yet applied to the hosted database (`supabase db push --remote`, then redeploy).

## 4 — all blocks — accepted

Session: unavailable · Timestamp: 2026-12-17

- Result: user accepted block 5; all five blocks checked. Follow-through: commit the walkthrough files and push `main`.
