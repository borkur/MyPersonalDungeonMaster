-- Whispers: members-scope and dm_only messages with recipients. AD-1, AD-2, INV-5, E02-REQ-07..11.

create table public.message_recipient (
  message_id uuid not null references public.message (id) on delete cascade,
  member_id uuid not null references public.member (id),
  primary key (message_id, member_id)
);

create index message_recipient_member_id_idx on public.message_recipient (member_id);

-- A recipient must belong to the message's table and must not be its sender, whoever writes the row.
-- Raises 'DM422'. whisper() checks first for a clean error; this guards direct writes.
create function public.check_message_recipient()
returns trigger
language plpgsql
security invoker
set search_path = public
as $$
begin
  if not exists (
    select 1
    from message msg
    join member rm on rm.id = new.member_id and rm.game_table_id = msg.game_table_id
    where msg.id = new.message_id and msg.member_id <> new.member_id
  ) then
    raise exception 'bad recipient' using errcode = 'DM422';
  end if;
  return new;
end;
$$;

create trigger message_recipient_check
  before insert or update on public.message_recipient
  for each row execute function public.check_message_recipient();

alter table public.message_recipient enable row level security;
revoke all on public.message_recipient from anon, authenticated;
grant select on public.message_recipient to authenticated;
grant select, insert, update, delete on public.message_recipient to service_role;

-- May the caller read this whisper? Its sender, or (scope members) a named recipient.
-- Bypasses RLS so the policies on message and message_recipient cannot recurse. Boolean only.
create function public.can_read_whisper(p_message_id uuid)
returns boolean
language sql
stable
security definer
set search_path = public
as $$
  select exists (
    select 1
    from public.message msg
    join public.member sender on sender.id = msg.member_id
    where msg.id = p_message_id
      and msg.scope in ('members', 'dm_only')
      and (
        sender.user_id = (select auth.uid())
        or (
          msg.scope = 'members'
          and exists (
            select 1
            from public.message_recipient r
            join public.member rm on rm.id = r.member_id
            where r.message_id = msg.id and rm.user_id = (select auth.uid())
          )
        )
      )
  );
$$;

revoke all on function public.can_read_whisper(uuid) from public, anon;
grant execute on function public.can_read_whisper(uuid) to authenticated;

create policy message_whisper_read on public.message
  for select to authenticated
  using (scope in ('members', 'dm_only') and public.can_read_whisper(id));

create policy message_recipient_read on public.message_recipient
  for select to authenticated
  using (public.can_read_whisper(message_id));

-- Stores a whisper and its recipients in one transaction; leaves dm_turn_started alone.
-- Raises 'DM403' when the user is not a member (also for an unknown table), and 'DM422'
-- when a recipient is not a member of the same table or is the sender.
-- An empty recipient list stores a dm_only whisper.
create function public.whisper(p_table_id uuid, p_user_id uuid, p_body text, p_recipient_ids uuid[])
returns table (message_id uuid, game_table_id uuid, member_id uuid, scope public.message_scope, body text, created_at timestamptz)
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_member uuid;
  v_ids uuid[];
  v_scope public.message_scope;
  v_message uuid;
begin
  select m.id into v_member from member m
    where m.game_table_id = p_table_id and m.user_id = p_user_id;
  if v_member is null then
    raise exception 'not a member' using errcode = 'DM403';
  end if;
  if exists (select 1 from unnest(coalesce(p_recipient_ids, '{}')) as x(id) where x.id is null) then
    raise exception 'bad recipient' using errcode = 'DM422';
  end if;
  select coalesce(array_agg(distinct x.id), '{}') into v_ids from unnest(coalesce(p_recipient_ids, '{}')) as x(id);
  if exists (
    select 1 from unnest(v_ids) as x(id)
    where x.id = v_member
       or not exists (select 1 from member m where m.id = x.id and m.game_table_id = p_table_id)
  ) then
    raise exception 'bad recipient' using errcode = 'DM422';
  end if;
  v_scope := case when cardinality(v_ids) = 0 then 'dm_only' else 'members' end;
  insert into message as msg (game_table_id, member_id, scope, body)
    values (p_table_id, v_member, v_scope, p_body)
    returning msg.id into v_message;
  insert into message_recipient (message_id, member_id)
    select v_message, x.id from unnest(v_ids) as x(id);
  return query
    select msg.id, msg.game_table_id, msg.member_id, msg.scope, msg.body, msg.created_at
    from message msg where msg.id = v_message;
end;
$$;

revoke all on function public.whisper(uuid, uuid, text, uuid[]) from public, anon, authenticated;
grant execute on function public.whisper(uuid, uuid, text, uuid[]) to service_role;
