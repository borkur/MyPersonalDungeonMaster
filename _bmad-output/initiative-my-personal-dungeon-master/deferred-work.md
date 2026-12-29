## Deferred from: walkthrough of story 2.1 (2026-12-16)

- The DM service has no rate limiting. Any junk bearer token costs one blocking Supabase Auth call per request, and any member can post or press the DM's turn without limit [services/dm/src/dm/main.py]. Pre-existing pattern on every endpoint; tolerable for a hobby app, revisit before the app is public.

## Deferred from: walkthrough of story 2.4 (2026-12-18)

- No cap on model calls per member or table: every shared message of up to 2000 characters costs one paid judge call, so one member looping the endpoint spends without limit [services/dm/src/dm/main.py `_judge_message`]. The spend and loop breakers (AD-10) belong to epic-scene-play; revisit with the rate limiting above.
- A message stays `pending` forever if the service restarts or the commit fails after the 201, so the speaker is never asked [services/dm/src/dm/main.py `_judge_message`]. It fails safe (nothing is kept). Fix with a sweep that re-judges old `pending` rows when the DM starts using kept talk.
- Message text can steer its own verdict (it can only choose kept, dropped or asked). If kept talk later feeds the DM's context it becomes a prompt-injection path; treat kept talk as untrusted input in the story that uses it [services/dm/src/dm/relevance.py].
- Rows stored before story 2.4's migration have a null `message.relevance`, and whispers keep null by design [supabase/migrations/20261218000000_side_chat.sql]. The first story that reads the marker (what the DM does with kept talk, hiding dropped talk) must treat null as "old row or whisper", not as kept or dropped. Also unguarded there: a null `p_relevant` reaches the table's check constraint as a raw error, and the question body has no length cap in the database; neither is reachable today, and fixing them needs a new migration.

## Deferred from: hosted check of the dropped-message display (2026-12-19)

- After a deploy, a browser tab that was already open keeps running the old web code until it is reloaded. The service worker updates in the background (`registerType: 'autoUpdate'` in [apps/web/vite.config.ts](../../apps/web/vite.config.ts)) but does not reload open pages. On the hosted check the table creator's open tab showed a dropped message as plain text until a reload, while a freshly opened tab showed it in italics. Add a "new version available, reload" prompt or reload on activation when open tables matter across deploys.

## Deferred from: review of story 3.1 (2026-12-29)

- `commit_scene` checks only that the session is open, so two calls for one session append two opening scenes, and `for share` does not serialize concurrent commits [supabase/migrations/20261219000000_characters_sessions_scene.sql]. Nothing calls it twice today. Make it idempotent (a flag on `game_session`) before story 3.2 or any retry reuses it.
- If the service restarts after a session opens but before the scene commits, the session stays open with no scene and nothing retries it; the table cannot end it until story 3.3 adds ending [services/dm/src/dm/scene.py, services/dm/src/dm/main.py]. Add a sweep or a retry control with story 3.3.
- While the opening scene is pending (up to about three minutes with the retry) the web shows an open session and no messages, with no "the DM is thinking" state, so a slow scene looks like a stuck one [apps/web/src/App.tsx].

## Deferred from: review of story 3.2 (2026-12-29)

- Any member can press the DM's turn once per finished reply, and each press can make up to two model calls on the two-worker scene pool shared with opening scenes, with an unbounded queue [services/dm/src/dm/main.py `dm-turn`]. Add back-pressure and a per-table limit with story 3.3's spend and call caps and the rate limiting above.
- After a crash or deploy mid-reply the turn flag stays set until the claim goes stale (five minutes); there is no sweeper or startup reconciliation [supabase/migrations/20261220000000_dm_reply.sql].
- `game_session.reply_claim` and `reply_claimed_at` are readable by members and broadcast over Realtime. The claim id grants nothing, but use a column-level grant or a separate table [same migration].
- The roster and character lists in the model input have no size cap, so a very long session eventually exceeds the model's context and fails into the pause notice [`reply_context`].
- A DM's-turn press with nothing unanswered (for example while all recent talk is still being judged) still calls the model and posts a reply to nothing; decide the behavior (skip, or let the DM advance the scene) and count the spend with story 3.3 [services/dm/src/dm/main.py `dm-turn`, `reply_context`].
- A backlog over 50 messages, or over 20,000 characters, is answered one chunk per press and the DM is not told more is waiting [`reply_context`].

## Deferred from: story 3.3 review (2026-12-29)

- With the per-million-token prices unset (the default) cost counts zero and the ceiling never fires; only the per-press call cap limits spend, and nothing limits repeated presses. Set the prices on Cloud Run, and consider a per-session call count as a second ceiling [`config.py`, `spend.py`].
- Judge calls with no open session are not counted; ending and reopening a session resets spend and the ceiling [`main.py` `_judge_message`].
- Billed calls that raised (timeout, empty reply) add no cost, so spend is a lower bound; carry usage on `LlmError` [`llm.py`, `scene.py`].
- Ceiling and cap notices can repeat on every press; concurrent workers can overshoot the ceiling by several calls; a failing spend lookup leaves a judged message pending; `spend_micros` is readable by members and each increment is a realtime event; a ceiling or cap of zero blocks the opening scene too; End session has no confirmation.

## Deferred from: story 17.1 review (2026-12-29)

- Admin and creator email matching uses `lower()`; compare with NFKC and casefold, or reject non-ASCII emails [`services/dm/src/dm/main.py` `is_admin`, `may_create`, `config.py`].
- The Admin link probes `GET /admin/tables` on every home load and an admin downloads the full unpaginated list; add `GET /admin/me` and paging [`apps/web/src/App.tsx` `AdminLink`].

## Deferred from: story 17.2 review (2026-12-29)

- Ceiling and cap stops add one log row per press or message and can push earlier entries out of the 100 the view shows; collapse repeats, and page the list [`services/dm/src/dm/decisions.py` `record_stop`, `admin_table_view`].
- The admin response can reach several MB (100 entries of up to 30,000 characters each way); send the text only when an entry is expanded.
- Failed-call entries carry an empty model id, entry text columns are unbounded, and a NUL character in model output makes its entry insert fail (swallowed) [`scene.py` `_generate`, `dm_decision`].

## Deferred from: story 18.1 review (2026-12-29)

- `admin_judged_messages` reads the judged text with `input::jsonb`, so one judge entry whose input is not JSON would fail the whole export; guard the cast if story 2 changes the judge input format [`supabase/migrations/20261224000000_judge_prompt_version.sql`].

## Deferred from: story 18.2 review (2026-12-29)

- `ProbingClaude.complete` copies the base adapter's call and can drift if `ClaudeAdapter` changes; the log-probability statement pools responses across candidates sharing an adapter; the larger tier runs under the default 512-token and 20-second limits; the three-sample judge sums latency [`services/dm/src/dm/judge_candidates.py`].
- The Jev client's request and response shapes are guesses from vendor material and untested against the real service; confirm them once the owner has an account [`HttpJevClient`].
