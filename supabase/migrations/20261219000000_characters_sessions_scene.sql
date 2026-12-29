-- Characters, sessions, NPCs and the opening scene. AD-1, AD-2, INV-4, E03-REQ-01..10, 15..24.

create table public.character (
  id uuid primary key default gen_random_uuid(),
  game_table_id uuid not null references public.game_table (id) on delete cascade,
  member_id uuid not null unique references public.member (id) on delete cascade,
  name text not null check (char_length(name) between 1 and 60 and btrim(name) <> ''),
  line text not null check (char_length(line) between 1 and 300 and btrim(line) <> ''),
  updated_at timestamptz not null default now()
);
create index character_game_table_id_idx on public.character (game_table_id);

create table public.game_session (
  id uuid primary key default gen_random_uuid(),
  game_table_id uuid not null references public.game_table (id) on delete cascade,
  opened_by uuid not null,
  opened_at timestamptz not null default now(),
  ended_at timestamptz
);
-- One open session per table.
create unique index game_session_one_open_idx on public.game_session (game_table_id) where ended_at is null;

create table public.npc (
  id uuid primary key default gen_random_uuid(),
  game_table_id uuid not null references public.game_table (id) on delete cascade,
  game_session_id uuid not null references public.game_session (id) on delete cascade,
  name text not null check (char_length(name) between 1 and 60 and btrim(name) <> ''),
  voice text not null check (char_length(voice) between 1 and 300 and btrim(voice) <> ''),
  created_at timestamptz not null default now(),
  unique (game_session_id, name)
);

-- A DM message has no member author; an NPC message carries the NPC's name.
alter table public.message alter column member_id drop not null;
alter table public.message add column npc_name text check (npc_name is null or char_length(npc_name) between 1 and 60);
alter table public.message
  add constraint message_author_or_dm check (member_id is not null or scope = 'table');

alter table public.character enable row level security;
alter table public.game_session enable row level security;
alter table public.npc enable row level security;
revoke all on public.character, public.game_session, public.npc from anon, authenticated;
grant select on public.character, public.game_session, public.npc to authenticated;
grant select, insert, update, delete on public.character, public.game_session, public.npc to service_role;

create policy character_member_read on public.character
  for select to authenticated using (public.is_table_member(game_table_id));
create policy game_session_member_read on public.game_session
  for select to authenticated using (public.is_table_member(game_table_id));
create policy npc_member_read on public.npc
  for select to authenticated using (public.is_table_member(game_table_id));

-- Stores (or replaces) the member's character. Raises 'DM403' when the user is not a member.
create function public.set_character(p_table_id uuid, p_user_id uuid, p_name text, p_line text)
returns table (character_id uuid, member_id uuid, game_table_id uuid, name text, line text)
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
  return query
    insert into character as c (game_table_id, member_id, name, line)
      values (p_table_id, v_member, p_name, p_line)
      on conflict on constraint character_member_id_key
      do update set name = excluded.name, line = excluded.line, updated_at = now()
      returning c.id, c.member_id, c.game_table_id, c.name, c.line;
end;
$$;

-- Opens the table's session. Raises 'DM403' when the user is not the table's creator (or the table
-- is unknown), 'DM409' when a session is already open, 'DM422' when the creator has no character.
create function public.open_session(p_table_id uuid, p_user_id uuid)
returns table (session_id uuid, game_table_id uuid, opened_at timestamptz)
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_table game_table%rowtype;
begin
  select * into v_table from game_table g where g.id = p_table_id for update;
  if not found or v_table.created_by <> p_user_id then
    raise exception 'not the creator' using errcode = 'DM403';
  end if;
  if exists (select 1 from game_session s where s.game_table_id = p_table_id and s.ended_at is null) then
    raise exception 'session open' using errcode = 'DM409';
  end if;
  if not exists (
    select 1 from character c join member m on m.id = c.member_id
      where c.game_table_id = p_table_id and m.user_id = p_user_id
  ) then
    raise exception 'no character' using errcode = 'DM422';
  end if;
  return query
    insert into game_session as s (game_table_id, opened_by)
      values (p_table_id, p_user_id)
      returning s.id, s.game_table_id, s.opened_at;
end;
$$;

-- Commits a scene in one transaction: the NPC roster, then the DM messages in order. Every message
-- is stored with scope 'table', whatever the caller passes (AD-6). p_messages is a JSON array of
-- {"npc_name": string|null, "body": string}. Raises 'DM409' unless the session is open (INV-4).
-- Returns the number of messages stored.
create function public.commit_scene(p_session_id uuid, p_npcs jsonb, p_messages jsonb)
returns integer
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_session game_session%rowtype;
  v_item jsonb;
  v_count integer := 0;
begin
  select * into v_session from game_session s where s.id = p_session_id for share;
  if not found or v_session.ended_at is not null then
    raise exception 'session not open' using errcode = 'DM409';
  end if;
  for v_item in select * from jsonb_array_elements(coalesce(p_npcs, '[]'::jsonb)) loop
    insert into npc (game_table_id, game_session_id, name, voice)
      values (v_session.game_table_id, v_session.id, v_item->>'name', v_item->>'voice')
      on conflict (game_session_id, name) do update set voice = excluded.voice;
  end loop;
  for v_item in select * from jsonb_array_elements(coalesce(p_messages, '[]'::jsonb)) loop
    -- clock_timestamp so messages of one scene keep their order
    insert into message (game_table_id, member_id, scope, body, npc_name, created_at)
      values (v_session.game_table_id, null, 'table', v_item->>'body', v_item->>'npc_name', clock_timestamp());
    v_count := v_count + 1;
  end loop;
  return v_count;
end;
$$;

revoke all on function public.set_character(uuid, uuid, text, text) from public, anon, authenticated;
grant execute on function public.set_character(uuid, uuid, text, text) to service_role;
revoke all on function public.open_session(uuid, uuid) from public, anon, authenticated;
grant execute on function public.open_session(uuid, uuid) to service_role;
revoke all on function public.commit_scene(uuid, jsonb, jsonb) from public, anon, authenticated;
grant execute on function public.commit_scene(uuid, jsonb, jsonb) to service_role;

alter publication supabase_realtime add table public.character;
alter publication supabase_realtime add table public.game_session;
alter publication supabase_realtime add table public.npc;
