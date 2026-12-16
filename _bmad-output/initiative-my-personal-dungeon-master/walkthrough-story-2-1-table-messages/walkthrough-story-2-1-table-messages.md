# Walkthrough: story 2.1, members type to the table and hand the turn to the DM

Target: commit `cf2a817` (local, not pushed). Current block: 4.

- [x] **1. Intent** (changed in review: two fixes to the live read path)
- [x] **2. Broad strokes**
- [x] **3. The database: messages, scope and the DM's turn** (changed in review: blank-body check, three tests)
- [ ] **4. The DM service endpoints** (current)
- [ ] **5. The web table view and live updates**
- [ ] **6. Periphery**

## 1. Intent

Members type messages into a shared area that every member sees live, finds again on reopen, and that whispers and the side chat later build on. Any member presses a button to start the DM's turn, and everyone sees a notice. (Story 2.1, requirements E02-REQ-01 to 06 and 21 to 23, invariant INV-1 "fiction only": a stored message is player text and never an instruction.)

Source: the story description in [the story file](../tickets/epic-table-channels/tickets/story-members-type-to-the-table-and-hand-the-turn-to-the-dm.md), verbatim.

## 2. Broad strokes

Writes go through the DM service; reads and live updates go straight from the browser to Supabase under the member's own token and row-level security. Open in this order:

- [the migration](../../../supabase/migrations/20261216200000_messages_and_dm_turn.sql): the `message` table, the read policy, and the two functions that write.
- [`_table_action`](../../../services/dm/src/dm/main.py): the one place both endpoints check the token and map errors.
- [`SupabaseTableStore.post_message`](../../../services/dm/src/dm/tables.py): calls the database function and maps "not a member".
- [`subscribeTable`](../../../apps/web/src/session.ts): Realtime signal that something changed.
- [`TableView`](../../../apps/web/src/App.tsx): reads everything again on each signal and shows messages, the button and the notice.

## 3. The database: messages, scope and the DM's turn

(not yet presented)

## 4. The DM service endpoints

(not yet presented)

## 5. The web table view and live updates

(not yet presented)

## 6. Periphery

(not yet presented)
