-- Revocable join-link token and a closed flag, held service-only (AD-1, AD-8).
-- E02-REQ-24..31.

create table public.table_join_link (
  game_table_id uuid primary key references public.game_table (id) on delete cascade,
  token uuid not null unique default gen_random_uuid(),
  closed boolean not null default false
);

alter table public.table_join_link enable row level security; -- no policy: no browser access
revoke all on public.table_join_link from public, anon, authenticated;
grant all on public.table_join_link to service_role;

insert into public.table_join_link (game_table_id)
  select id from public.game_table
  on conflict do nothing;

create function public.add_table_join_link()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.table_join_link (game_table_id) values (new.id);
  return new;
end;
$$;

revoke all on function public.add_table_join_link() from public, anon, authenticated;

create trigger game_table_add_join_link
  after insert on public.game_table
  for each row execute function public.add_table_join_link();

drop function public.join_game_table(uuid, uuid, text);

-- 'DM404' unknown token; 'DM409' table closed and the caller is not yet a member.
create function public.join_game_table_by_token(p_token uuid, p_user_id uuid, p_display_name text)
returns table (member_id uuid, game_table_id uuid, user_id uuid, display_name text, created_at timestamptz)
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_table_id uuid;
  v_closed boolean;
begin
  select l.game_table_id, l.closed into v_table_id, v_closed
    from table_join_link l where l.token = p_token;
  if v_table_id is null then
    raise exception 'invalid link' using errcode = 'DM404';
  end if;
  if v_closed and not exists (
    select 1 from member m where m.game_table_id = v_table_id and m.user_id = p_user_id
  ) then
    raise exception 'table closed' using errcode = 'DM409';
  end if;
  return query
    insert into member as m (game_table_id, user_id, display_name)
      values (v_table_id, p_user_id, p_display_name)
      on conflict on constraint member_game_table_id_user_id_key
      do update set display_name = excluded.display_name
      returning m.id, m.game_table_id, m.user_id, m.display_name, m.created_at;
end;
$$;

-- Raises 'DM403' unless the user created the table.
create function public.get_join_link(p_table_id uuid, p_user_id uuid)
returns table (token uuid, closed boolean)
language plpgsql
security invoker
set search_path = public
as $$
begin
  if not exists (select 1 from game_table g where g.id = p_table_id and g.created_by = p_user_id) then
    raise exception 'not creator' using errcode = 'DM403';
  end if;
  return query select l.token, l.closed from table_join_link l where l.game_table_id = p_table_id;
end;
$$;

create function public.revoke_join_link(p_table_id uuid, p_user_id uuid)
returns table (token uuid, closed boolean)
language plpgsql
security invoker
set search_path = public
as $$
begin
  if not exists (select 1 from game_table g where g.id = p_table_id and g.created_by = p_user_id) then
    raise exception 'not creator' using errcode = 'DM403';
  end if;
  return query
    update table_join_link l set token = gen_random_uuid()
      where l.game_table_id = p_table_id
      returning l.token, l.closed;
end;
$$;

create function public.set_table_closed(p_table_id uuid, p_user_id uuid, p_closed boolean)
returns table (token uuid, closed boolean)
language plpgsql
security invoker
set search_path = public
as $$
begin
  if not exists (select 1 from game_table g where g.id = p_table_id and g.created_by = p_user_id) then
    raise exception 'not creator' using errcode = 'DM403';
  end if;
  return query
    update table_join_link l set closed = p_closed
      where l.game_table_id = p_table_id
      returning l.token, l.closed;
end;
$$;

revoke all on function public.join_game_table_by_token(uuid, uuid, text) from public, anon, authenticated;
revoke all on function public.get_join_link(uuid, uuid) from public, anon, authenticated;
revoke all on function public.revoke_join_link(uuid, uuid) from public, anon, authenticated;
revoke all on function public.set_table_closed(uuid, uuid, boolean) from public, anon, authenticated;
grant execute on function public.join_game_table_by_token(uuid, uuid, text) to service_role;
grant execute on function public.get_join_link(uuid, uuid) to service_role;
grant execute on function public.revoke_join_link(uuid, uuid) to service_role;
grant execute on function public.set_table_closed(uuid, uuid, boolean) to service_role;

-- Creates the table, its first member and returns the join token, in one transaction.
drop function public.create_game_table(text, uuid);

create function public.create_game_table(p_name text, p_user_id uuid)
returns table (game_table_id uuid, member_id uuid, created_at timestamptz, join_token uuid)
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_table_id uuid;
  v_member_id uuid;
  v_created timestamptz;
  v_token uuid;
begin
  insert into game_table (name, created_by)
    values (p_name, p_user_id)
    returning id, game_table.created_at into v_table_id, v_created;
  insert into member (game_table_id, user_id)
    values (v_table_id, p_user_id)
    returning id into v_member_id;
  select l.token into v_token from table_join_link l where l.game_table_id = v_table_id;
  return query select v_table_id, v_member_id, v_created, v_token;
end;
$$;

revoke all on function public.create_game_table(text, uuid) from public, anon, authenticated;
grant execute on function public.create_game_table(text, uuid) to service_role;
