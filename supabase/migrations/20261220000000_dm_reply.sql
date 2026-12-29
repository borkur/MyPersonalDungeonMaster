-- The DM answers the table. INV-5, E03-REQ-21, 25..31.

-- E03-REQ-28 (supersedes E02-REQ-23): a member's message no longer ends the DM's turn.
-- Same signature and return shape as the side-chat version.
create or replace function public.post_message(p_table_id uuid, p_user_id uuid, p_body text)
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
  return query
    insert into message as msg (game_table_id, member_id, scope, body, relevance)
      values (p_table_id, v_member, 'table', p_body, 'pending')
      returning msg.id, msg.game_table_id, msg.member_id, msg.scope, msg.body, msg.created_at;
end;
$$;

-- start_dm_turn set the flag with no claim; begin_reply replaces it.
drop function public.start_dm_turn(uuid, uuid);

-- The claim on a reply: one writer per session at a time.
alter table public.game_session add column reply_claim uuid;
alter table public.game_session add column reply_claimed_at timestamptz;
-- The messages the claim's model input carried; finish_reply marks exactly these answered.
alter table public.game_session add column reply_message_ids uuid[];
-- Set when a reply has consumed the message; a message with no mark is still unanswered.
alter table public.message add column replied_at timestamptz;

-- Claims the DM's turn for a reply. Raises 'DM403' when the user is not a member, 'DM409' when the
-- table has no open session. Returns one row (session_id, claim_id) when this call claimed the turn,
-- and no row when a reply is already being written (a claim older than five minutes is stale).
create function public.begin_reply(p_table_id uuid, p_user_id uuid)
returns table (session_id uuid, claim_id uuid)
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_session game_session%rowtype;
  v_claim uuid;
begin
  if not exists (select 1 from member m where m.game_table_id = p_table_id and m.user_id = p_user_id) then
    raise exception 'not a member' using errcode = 'DM403';
  end if;
  select * into v_session from game_session s
    where s.game_table_id = p_table_id and s.ended_at is null for update;
  if not found then
    raise exception 'no open session' using errcode = 'DM409';
  end if;
  if v_session.reply_claim is not null and v_session.reply_claimed_at > now() - interval '5 minutes' then
    return;
  end if;
  v_claim := gen_random_uuid();
  update game_session s set reply_claim = v_claim, reply_claimed_at = now() where s.id = v_session.id;
  update game_table g set dm_turn_started = true where g.id = p_table_id;
  return query select v_session.id, v_claim;
end;
$$;

-- The model input for a reply, as one JSON object: the session's NPC roster, the table's members
-- with their characters, and the unanswered talk, oldest first (at most 50 messages and about 20,000
-- characters). It reads only scope 'table' messages written by members, and of those only kept ones
-- and ones with no relevance marker (INV-5): whispers and side chat cannot enter. It records the ids
-- it returned on the claim and refreshes the claim time. Raises 'DM409' unless the session is open
-- and p_claim_id is its claim.
create function public.reply_context(p_table_id uuid, p_claim_id uuid)
returns jsonb
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_session game_session%rowtype;
  v_ids uuid[];
  v_talk jsonb;
begin
  select * into v_session from game_session s
    where s.game_table_id = p_table_id and s.ended_at is null for update;
  if not found or v_session.reply_claim is null or v_session.reply_claim <> p_claim_id then
    raise exception 'session not open or claim lost' using errcode = 'DM409';
  end if;
  select coalesce(array_agg(t.id order by t.created_at, t.id), '{}'::uuid[]),
         coalesce(jsonb_agg(jsonb_build_object('speaker', t.speaker, 'text', t.body) order by t.created_at, t.id), '[]'::jsonb)
    into v_ids, v_talk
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
  update game_session s set reply_message_ids = v_ids, reply_claimed_at = now() where s.id = v_session.id;
  return jsonb_build_object(
    'roster', coalesce((
      select jsonb_agg(jsonb_build_object('name', n.name, 'voice', n.voice) order by n.created_at, n.name)
        from npc n where n.game_session_id = v_session.id
    ), '[]'::jsonb),
    'characters', coalesce((
      select jsonb_agg(
               jsonb_build_object('member', m.display_name, 'name', coalesce(c.name, m.display_name), 'line', coalesce(c.line, ''))
               order by m.created_at, m.id)
        from member m left join character c on c.member_id = m.id
        where m.game_table_id = p_table_id
    ), '[]'::jsonb),
    'talk', v_talk
  );
end;
$$;

-- Stores the reply (roster, then messages, each with scope 'table'), marks exactly the messages the
-- model input carried as answered (unless p_answered is false: a pause notice answers nothing, so
-- the talk stays for the next reply), and ends the turn, in one transaction. An existing NPC keeps its
-- voice. Raises 'DM409' unless the session is open and p_claim_id is still its claim.
-- Returns the number of messages stored.
create function public.finish_reply(
  p_session_id uuid, p_claim_id uuid, p_npcs jsonb, p_messages jsonb, p_answered boolean default true
)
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
  select * into v_session from game_session s where s.id = p_session_id for update;
  if not found or v_session.ended_at is not null
     or v_session.reply_claim is null or v_session.reply_claim <> p_claim_id then
    raise exception 'session not open or claim lost' using errcode = 'DM409';
  end if;
  for v_item in select * from jsonb_array_elements(coalesce(p_npcs, '[]'::jsonb)) loop
    insert into npc (game_table_id, game_session_id, name, voice)
      values (v_session.game_table_id, v_session.id, v_item->>'name', v_item->>'voice')
      on conflict (game_session_id, name) do nothing;
  end loop;
  for v_item in select * from jsonb_array_elements(coalesce(p_messages, '[]'::jsonb)) loop
    insert into message (game_table_id, member_id, scope, body, npc_name, created_at)
      values (v_session.game_table_id, null, 'table', v_item->>'body', v_item->>'npc_name', clock_timestamp());
    v_count := v_count + 1;
  end loop;
  if p_answered then
    update message set replied_at = now()
      where id = any(coalesce(v_session.reply_message_ids, '{}'::uuid[])) and replied_at is null;
  end if;
  update game_session s set reply_claim = null, reply_claimed_at = null, reply_message_ids = null
    where s.id = v_session.id;
  update game_table g set dm_turn_started = false where g.id = v_session.game_table_id;
  return v_count;
end;
$$;

-- Gives the claim up without a reply: clears the claim and the flag when p_claim_id is still the
-- claim. Messages stay unanswered. Returns whether it released.
create function public.release_reply(p_session_id uuid, p_claim_id uuid)
returns boolean
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_session game_session%rowtype;
begin
  select * into v_session from game_session s where s.id = p_session_id for update;
  if not found or v_session.reply_claim is null or v_session.reply_claim <> p_claim_id then
    return false;
  end if;
  update game_session s set reply_claim = null, reply_claimed_at = null, reply_message_ids = null
    where s.id = v_session.id;
  update game_table g set dm_turn_started = false where g.id = v_session.game_table_id;
  return true;
end;
$$;

-- Whether the user is a member of the table.
create function public.is_member_of(p_table_id uuid, p_user_id uuid)
returns boolean
language sql
stable
security invoker
set search_path = public
as $$
  select exists (select 1 from member m where m.game_table_id = p_table_id and m.user_id = p_user_id);
$$;

revoke all on function public.begin_reply(uuid, uuid) from public, anon, authenticated;
grant execute on function public.begin_reply(uuid, uuid) to service_role;
revoke all on function public.reply_context(uuid, uuid) from public, anon, authenticated;
grant execute on function public.reply_context(uuid, uuid) to service_role;
revoke all on function public.finish_reply(uuid, uuid, jsonb, jsonb, boolean) from public, anon, authenticated;
grant execute on function public.finish_reply(uuid, uuid, jsonb, jsonb, boolean) to service_role;
revoke all on function public.release_reply(uuid, uuid) from public, anon, authenticated;
grant execute on function public.release_reply(uuid, uuid) to service_role;
revoke all on function public.is_member_of(uuid, uuid) from public, anon, authenticated;
grant execute on function public.is_member_of(uuid, uuid) to service_role;
