-- A session ends and runaway spend is capped. INV-4, E03-REQ-11, 12, 32..35.

-- Spend on model calls in whole micro-dollars, so the increment is exact.
alter table public.game_session add column spend_micros bigint not null default 0;

-- Ends the table's open session. It locks only the session row (never game_table first), the same
-- order finish_reply and release_reply use, so ending during a finishing reply cannot deadlock. Raises 'DM403' when the user is not the table's creator (or the
-- table is unknown), 'DM409' when no session is open. Clears any reply claim and the turn flag, so
-- a reply still being written raises 'DM409' from finish_reply and commits nothing (INV-4).
create function public.end_session(p_table_id uuid, p_user_id uuid)
returns table (session_id uuid, ended_at timestamptz)
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_table game_table%rowtype;
  v_session game_session%rowtype;
begin
  select * into v_table from game_table g where g.id = p_table_id;
  if not found or v_table.created_by <> p_user_id then
    raise exception 'not the creator' using errcode = 'DM403';
  end if;
  select * into v_session from game_session s
    where s.game_table_id = p_table_id and s.ended_at is null for update;
  if not found then
    raise exception 'no open session' using errcode = 'DM409';
  end if;
  update game_session s
    set ended_at = now(), reply_claim = null, reply_claimed_at = null, reply_message_ids = null
    where s.id = v_session.id;
  update game_table g set dm_turn_started = false where g.id = p_table_id;
  return query select s.id, s.ended_at from game_session s where s.id = v_session.id;
end;
$$;

-- Adds a model call's cost to a session's spend, atomically. Returns the new total, or null when
-- the session is unknown. Negative amounts are ignored.
create function public.add_spend(p_session_id uuid, p_micros bigint)
returns bigint
language sql
security invoker
set search_path = public
as $$
  update game_session s set spend_micros = s.spend_micros + greatest(p_micros, 0)
    where s.id = p_session_id
    returning s.spend_micros;
$$;

-- The table's open session and its spend so far; no row when no session is open.
create function public.open_session_spend(p_table_id uuid)
returns table (session_id uuid, spend_micros bigint)
language sql
stable
security invoker
set search_path = public
as $$
  select s.id, s.spend_micros from game_session s
    where s.game_table_id = p_table_id and s.ended_at is null;
$$;

revoke all on function public.end_session(uuid, uuid) from public, anon, authenticated;
grant execute on function public.end_session(uuid, uuid) to service_role;
revoke all on function public.add_spend(uuid, bigint) from public, anon, authenticated;
grant execute on function public.add_spend(uuid, bigint) to service_role;
revoke all on function public.open_session_spend(uuid) from public, anon, authenticated;
grant execute on function public.open_session_spend(uuid) to service_role;
