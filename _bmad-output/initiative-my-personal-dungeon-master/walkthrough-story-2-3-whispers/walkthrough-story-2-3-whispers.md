# Walkthrough: story 2.3, members whisper privately

Target: commit `88dfc74` (local, not pushed). Current block: none (walkthrough accepted).

- [x] **1. Intent**
- [x] **2. Broad strokes**
- [x] **3. The database: recipients, the read rule and `whisper()`**
- [x] **4. The DM service: the whisper endpoint and the Auth guard**
- [x] **5. The web app: the whispers list and form**
- [x] **6. The Realtime test and periphery**

## 1. Intent

On story 1's messages, a member sends a whisper to chosen members or to the DM alone, and only those people ever see it.

Two gaps from stories 1 and 2 ride along: live delivery under row-level security gets an automated test, and a non-JSON reply from Supabase Auth becomes a 503 instead of an unhandled 500.

Source: the story description in [the story file](../tickets/epic-table-channels/tickets/story-members-whisper-privately-to-chosen-players-or-the-dm.md), verbatim, plus the two deferrals added to it on 2026-12-17. Built to [the plan](../tickets/epic-table-channels/tickets/story-members-whisper-privately-to-chosen-players-or-the-dm-plan.md).

## 2. Broad strokes

A whisper is a `message` row whose scope is `members` or `dm_only`, with its recipients in a new table. The database decides who may read it, so the browser and the DM service only ask. Open in this order:

- [the migration](../../../supabase/migrations/20261217000000_whispers.sql): `message_recipient`, the `can_read_whisper` read rule and its two policies, and the `whisper()` function that stores a whisper and its recipients together.
- [`post_whisper`](../../../services/dm/src/dm/main.py): `POST /tables/{id}/whispers`, which checks the input and calls `whisper()`.
- [`listWhispers`](../../../apps/web/src/session.ts): reads whispers and their recipients under the member's own token, so the database filters them.
- [`TableView`](../../../apps/web/src/App.tsx): the Whispers list, apart from the shared area, and the whisper form.
- [the Realtime test](../../../apps/web/src/realtime.test.ts): two members and an outsider subscribe and show who receives what.

## 3. The database: recipients, the read rule and `whisper()`

Accepted. `message_recipient` holds each whisper's recipients, with a guard trigger (DM422 unless the recipient is at the message's table and is not the sender). `can_read_whisper` drives both read policies; `whisper()` stores message and recipients in one transaction, and an empty list means DM-only.

## 4. The DM service: the whisper endpoint and the Auth guard

Accepted. `POST /tables/{id}/whispers` bounds the input, maps `BadRecipient` to 422, logs only table id and scope. The Auth verifier now turns a non-JSON reply into a storage error.

## 5. The web app: the whispers list and form

Accepted. `listWhispers` reads under the member's token; `TableView` shows the Whispers list apart from the shared area, and the form with a checkbox per other member.

## 6. The Realtime test and periphery

Accepted. The Realtime-under-RLS test (with warm-up) shows who receives what; tests across the service and web cover the rest. Known limit: the outsider's "nothing arrived" check can't be warmed.
