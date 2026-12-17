# Review log: story 2.2 the creator manages the join link

Target: commit 29ff5ae (pushed to main)

## 1 — setup — start

Session: unavailable · Timestamp: 2026-12-16

- Action: created narrative and log for the walkthrough of commit 29ff5ae.
- Open: the story's manual two-profile check has not been run.

## Block 1 drive result

Drove the nine-step script in three browser profiles against local Supabase. Create, join by token, revoke (old link dead, new link works), close and open all behaved as designed. One report, a "new guest joined while closed", turned out to be two existing members renaming their identities: browser windows share one anonymous session, and a closed table allows renames from members (E02-REQ-31). A curl test with a fresh user got 403 `table_closed` and added no row; the DB held three members with their original join times. No defect. Services stopped and `rest-version` restored to v17.1.

## Wrap-up

All six blocks accepted. Deferrals taken into the epic (commit `9ea4d3c`): join-screen table name became story 5; the Realtime-under-RLS test and the Auth reply guard joined story 3. Rate limiting and the AGENTS.md pointer stay deferred.
