# Walkthrough: story 2.5, the join screen shows the table's name

Target: commit `9994236` (pushed to `main`). Current block: none (walkthrough accepted).

- [x] **1. Intent**
- [x] **2. Broad strokes**
- [x] **3. The lookup: database function and DM endpoint**
- [x] **4. The join screen**
- [x] **5. Tests and periphery**

## 1. Intent

A player who opens a valid join link sees the table's name before joining; a revoked or unknown link shows none. Closes the gap found while driving stories 1 and 2: the name sits behind the member-only read policy, so the join screen cannot read it.

Source: the story file [the join screen shows the table's name](../tickets/epic-table-channels/tickets/story-the-join-screen-shows-the-table-s-name.md) (description verbatim) and its [plan](../tickets/epic-table-channels/tickets/story-the-join-screen-shows-the-table-s-name-plan.md).

## 2. Broad strokes

The join screen asks the DM service for the table's name, and the DM service asks the database through a function only the service role can call. The browser never reads `game_table` or the token table.

- [the migration](../../../supabase/migrations/20261217100000_join_link_table_name.sql): `join_link_table_name(token)` returns just the table name, or null; execute for the service role only.
- [`table_name_for_link`](../../../services/dm/src/dm/tables.py): calls the function; null becomes `InvalidLink`, other failures `StorageError`.
- [`GET /join/{link_token}`](../../../services/dm/src/dm/main.py): bearer token required, token parsed as a UUID, returns `{"name": ...}` or 404 `invalid_link` or 503.
- [`getJoinTarget` in api.ts](../../../apps/web/src/api.ts) and [deps.ts](../../../apps/web/src/deps.ts): the client call and dependency.
- [`JoinScreen`](../../../apps/web/src/App.tsx): looks the name up once the session is ready, shows it, or shows the error and no form for a bad link.

## 3. The lookup: database function and DM endpoint

The lookup is a read-only function that takes a token and returns text. The endpoint checks the caller is signed in, turns anything that is not a valid link into one 404, and returns the name and nothing else.

- [`join_link_table_name`](../../../supabase/migrations/20261217100000_join_link_table_name.sql): `security invoker`, execute for the service role only; revoked and unknown tokens both find no row.
- [`table_name_for_link`](../../../services/dm/src/dm/tables.py): any exception becomes `StorageError` (type only); a non-string result becomes `InvalidLink`.
- [`join_target`](../../../services/dm/src/dm/main.py): 401, 404 for malformed or unknown tokens, 503 on storage failure; logs the exception type only. A closed table's name is still returned.

A fresh second opinion found no leak (see the log). Rate limiting stays deferred.

## 4. The join screen

`JoinScreen` makes sure the player has a session, then asks for the table's name. The join form appears only after that lookup has settled, and not at all for a bad link.

- [`request` and `getJoinTarget`](../../../apps/web/src/api.ts): `request` takes an optional method; a GET sends only the bearer header and no body. [`deps.ts`](../../../apps/web/src/deps.ts) unwraps the name.
- [`JoinScreen`](../../../apps/web/src/App.tsx): the name goes in an `<h2>`; an `invalid_link` error hides the form; other errors show the message and keep the form; a `looked` flag (the review patch) keeps the form hidden until the lookup settles; a `cancelled` flag drops late replies.

## 5. Tests and periphery

- [unit tests](../../../services/dm/tests/test_tables_unit.py): name only, 401, 404 for bad links, 503.
- [integration tests](../../../services/dm/tests/test_integration.py): real Supabase; valid, revoked, closed and bad links, browser-role refusal, unreachable database.
- [App.test.tsx](../../../apps/web/src/App.test.tsx), [api.test.ts](../../../apps/web/src/api.test.ts), [deps.test.ts](../../../apps/web/src/deps.test.ts): the screen (including the pending-lookup case), the GET and the dependency.
- [the plan](../tickets/epic-table-channels/tickets/story-the-join-screen-shows-the-table-s-name-plan.md): built, with the review triage.

Driven by hand on local Supabase: all checks passed. Open: apply the migration to the hosted database before redeploying.
