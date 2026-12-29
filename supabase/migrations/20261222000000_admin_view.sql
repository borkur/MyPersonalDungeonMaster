-- The site owner's read-only view of a table. E17-REQ-03..06, INV-5.
-- Both functions only read. Neither touches whisper or side-chat tables, and neither records
-- anything on a claim.

-- Every table: name, creator's display name, member count, open session id (null when none).
create function public.admin_list_tables()
returns table (table_id uuid, name text, creator text, member_count bigint, open_session_id uuid, created_at timestamptz)
language sql
stable
security invoker
set search_path = public
as $$
  select g.id, g.name,
         (select nullif(m.display_name, '') from member m where m.game_table_id = g.id and m.user_id = g.created_by limit 1),
         (select count(*) from member m where m.game_table_id = g.id),
         (select s.id from game_session s where s.game_table_id = g.id and s.ended_at is null limit 1),
         g.created_at
    from game_table g
    order by g.created_at desc, g.id;
$$;

-- One table's DM context as JSON, or null for an unknown table: characters, the open session's NPC
-- roster, the unanswered table talk the next reply would read (same filter and caps as
-- reply_context, but nothing is recorded), and the session state with spend.
create function public.admin_table_view(p_table_id uuid)
returns jsonb
language plpgsql
stable
security invoker
set search_path = public
as $$
declare
  v_table game_table%rowtype;
  v_session game_session%rowtype;
  v_talk jsonb := '[]'::jsonb;
begin
  select * into v_table from game_table g where g.id = p_table_id;
  if not found then
    return null;
  end if;
  select * into v_session from game_session s
    where s.game_table_id = p_table_id and s.ended_at is null;
  if found then
    select coalesce(jsonb_agg(jsonb_build_object('speaker', t.speaker, 'text', t.body) order by t.created_at, t.id), '[]'::jsonb)
      into v_talk
      from (
        select u.*, sum(char_length(u.body)) over (order by u.created_at, u.id) as running
          from (
            select msg.id, msg.body, msg.created_at, m.display_name as speaker
              from message msg join member m on m.id = msg.member_id
              where msg.game_table_id = p_table_id and msg.scope = 'table' and msg.member_id is not null
                and msg.created_at >= v_session.opened_at
                and msg.replied_at is null
                and (msg.relevance is null or msg.relevance = 'kept')
              order by msg.created_at, msg.id
              limit 50
          ) u
      ) t
      where t.running <= 20000;
  end if;
  return jsonb_build_object(
    'table_id', v_table.id,
    'name', v_table.name,
    'characters', coalesce((
      select jsonb_agg(
               jsonb_build_object('member', m.display_name, 'name', coalesce(c.name, m.display_name), 'line', coalesce(c.line, ''))
               order by m.created_at, m.id)
        from member m left join character c on c.member_id = m.id
        where m.game_table_id = p_table_id
    ), '[]'::jsonb),
    'roster', case when v_session.id is null then '[]'::jsonb else coalesce((
      select jsonb_agg(jsonb_build_object('name', n.name, 'voice', n.voice) order by n.created_at, n.name)
        from npc n where n.game_session_id = v_session.id
    ), '[]'::jsonb) end,
    'talk', v_talk,
    'session', case when v_session.id is null then jsonb_build_object('open', false)
                    else jsonb_build_object('open', true, 'session_id', v_session.id, 'opened_at', v_session.opened_at,
                                            'spend_micros', v_session.spend_micros) end
  );
end;
$$;

revoke all on function public.admin_list_tables() from public, anon, authenticated;
grant execute on function public.admin_list_tables() to service_role;
revoke all on function public.admin_table_view(uuid) from public, anon, authenticated;
grant execute on function public.admin_table_view(uuid) to service_role;
