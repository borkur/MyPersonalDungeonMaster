-- The table's name for a join link token; null for an unknown or revoked token.
-- Returns the name only, so a caller cannot get the token or creator (AD-1, AD-8).
create function public.join_link_table_name(p_token uuid)
returns text
language sql
stable
security invoker
set search_path = public
as $$
  select g.name
    from table_join_link l
    join game_table g on g.id = l.game_table_id
   where l.token = p_token;
$$;

revoke all on function public.join_link_table_name(uuid) from public, anon, authenticated;
grant execute on function public.join_link_table_name(uuid) to service_role;
