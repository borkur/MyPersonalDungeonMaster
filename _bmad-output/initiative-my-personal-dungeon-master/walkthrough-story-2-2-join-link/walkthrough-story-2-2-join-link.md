# Walkthrough: story 2.2, the creator manages the table's join link

Target: commit `29ff5ae` (pushed to main). Current block: 2.

- [x] **1. Intent**
- [ ] **2. Broad strokes** (current)
- [ ] **3. The database: token, closed flag and the join functions**
- [ ] **4. The DM service: join by token and the creator endpoints**
- [ ] **5. The web app: join by token and the creator's controls**
- [ ] **6. Periphery**

## 1. Intent

The table's creator revokes the join link, gets a new one, and closes or opens the table to new guests. Existing members keep their access.

Source: the story description in [the story file](../tickets/epic-table-channels/tickets/story-the-creator-manages-the-table-s-join-link.md), verbatim. Built to [the plan](../tickets/epic-table-channels/tickets/story-the-creator-manages-the-table-s-join-link-plan.md).

## 2. Broad strokes

The link used to be the bare table id, which could never be withdrawn. Now the link carries a revocable token that lives in a service-only table the browser can never read. Open in this order:

- [the migration](../../../supabase/migrations/20261216300000_join_link_token.sql): `table_join_link` (token and closed flag) and the functions that join, read, revoke and close.
- [`join_table`](../../../services/dm/src/dm/main.py): `POST /join/{token}`, which replaced joining by table id.
- [`_creator_action`](../../../services/dm/src/dm/main.py): the wrapper for the four creator-only endpoints.
- [`TableView`](../../../apps/web/src/App.tsx): shows the creator the link, Revoke, and Close or Open.
- [`CreateScreen`](../../../apps/web/src/App.tsx): joins the creator with the token from the new link.

## 3. The database: token, closed flag and the join functions

(not yet presented)

## 4. The DM service: join by token and the creator endpoints

(not yet presented)

## 5. The web app: join by token and the creator's controls

(not yet presented)

## 6. Periphery

(not yet presented)
