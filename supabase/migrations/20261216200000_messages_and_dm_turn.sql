-- Table messages and the DM's turn flag. AD-1, AD-2, E02-REQ-01..06, 21..23.

create type public.message_scope as enum ('table', 'members', 'dm_only');

create table public.message (
  id uuid primary key default gen_random_uuid(),
  game_table_id uuid not null references public.game_table (id) on delete cascade,
  member_id uuid not null references public.member (id),
  scope public.message_scope not null default 'table',
  body text not null check (char_length(body) between 1 and 2000 and btrim(body) <> ''),
  created_at timestamptz not null default now()
);

create index message_game_table_id_created_at_idx on public.message (game_table_id, created_at);

alter table public.game_table add column dm_turn_started boolean not null default false;

alter table public.message enable row level security;
revoke all on public.message from anon, authenticated;
grant select on public.message to authenticated;
grant select, insert, update, delete on public.message to service_role;

create policy message_table_scope_read on public.message
  for select to authenticated
  using (scope = 'table' and public.is_table_member(game_table_id));

-- Stores a table message and ends the DM's turn, in one transaction.
-- Raises SQLSTATE 'DM403' when the user is not a member (also for an unknown table).
create function public.post_message(p_table_id uuid, p_user_id uuid, p_body text)
returns table (message_id uuid, game_table_id uuid, member_id uuid, scope public.message_scope, body text, created_at timestamptz)
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_member uuid;
begin
  select m.id into v_member from member m
    where m.game_table_id = p_table_id and m.user_id = p_user_id;
  if v_member is null then
    raise exception 'not a member' using errcode = 'DM403';
  end if;
  update game_table g set dm_turn_started = false where g.id = p_table_id and g.dm_turn_started;
  return query
    insert into message as msg (game_table_id, member_id, scope, body)
      values (p_table_id, v_member, 'table', p_body)
      returning msg.id, msg.game_table_id, msg.member_id, msg.scope, msg.body, msg.created_at;
end;
$$;

-- Marks the DM's turn as started. Repeating it keeps it started.
create function public.start_dm_turn(p_table_id uuid, p_user_id uuid)
returns boolean
language plpgsql
security invoker
set search_path = public
as $$
begin
  if not exists (
    select 1 from member m where m.game_table_id = p_table_id and m.user_id = p_user_id
  ) then
    raise exception 'not a member' using errcode = 'DM403';
  end if;
  update game_table g set dm_turn_started = true where g.id = p_table_id;
  return true;
end;
$$;

revoke all on function public.post_message(uuid, uuid, text) from public, anon, authenticated;
grant execute on function public.post_message(uuid, uuid, text) to service_role;
revoke all on function public.start_dm_turn(uuid, uuid) from public, anon, authenticated;
grant execute on function public.start_dm_turn(uuid, uuid) to service_role;

alter publication supabase_realtime add table public.message;
alter publication supabase_realtime add table public.game_table;
