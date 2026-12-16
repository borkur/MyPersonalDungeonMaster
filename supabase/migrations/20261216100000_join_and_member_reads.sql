-- Join a table (upsert the member, replacing the display name) and member-only reads.
-- AD-1, AD-8, E01-REQ-03/04/05/08.

-- Raises SQLSTATE 'DM404' when the table does not exist; lookup and insert are one call.
create function public.join_game_table(p_table_id uuid, p_user_id uuid, p_display_name text)
returns table (member_id uuid, game_table_id uuid, user_id uuid, display_name text, created_at timestamptz)
language plpgsql
security invoker
set search_path = public
as $$
begin
  if not exists (select 1 from game_table g where g.id = p_table_id) then
    raise exception 'table not found' using errcode = 'DM404';
  end if;
  return query
    insert into member as m (game_table_id, user_id, display_name)
      values (p_table_id, p_user_id, p_display_name)
      on conflict on constraint member_game_table_id_user_id_key
      do update set display_name = excluded.display_name
      returning m.id, m.game_table_id, m.user_id, m.display_name, m.created_at;
end;
$$;

revoke all on function public.join_game_table(uuid, uuid, text) from public, anon, authenticated;
grant execute on function public.join_game_table(uuid, uuid, text) to service_role;

-- Membership check that bypasses RLS so the member policy cannot recurse. Returns a boolean only.
create function public.is_table_member(p_table_id uuid)
returns boolean
language sql
stable
security definer
set search_path = public
as $$
  select exists (
    select 1 from public.member m
    where m.game_table_id = p_table_id and m.user_id = (select auth.uid())
  );
$$;

revoke all on function public.is_table_member(uuid) from public, anon;
grant execute on function public.is_table_member(uuid) to authenticated;

grant select on public.game_table to authenticated;
grant select on public.member to authenticated;

create policy game_table_member_read on public.game_table
  for select to authenticated using (public.is_table_member(id));

create policy member_member_read on public.member
  for select to authenticated using (public.is_table_member(game_table_id));
