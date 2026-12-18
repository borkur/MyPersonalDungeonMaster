-- Relevance markers and the side chat. AD-1, AD-2, AD-5, INV-6, INV-10, E02-REQ-12..20.

create type public.message_relevance as enum ('pending', 'kept', 'dropped', 'asked');

-- Null for whispers and for rows stored before this migration; 'pending' on a new shared message.
alter table public.message add column relevance public.message_relevance;

create table public.side_chat_question (
  id uuid primary key default gen_random_uuid(),
  game_table_id uuid not null references public.game_table (id) on delete cascade,
  message_id uuid not null unique references public.message (id) on delete cascade,
  speaker_member_id uuid not null references public.member (id),
  body text not null check (btrim(body) <> ''),
  answer boolean,
  answered_at timestamptz,
  created_at timestamptz not null default now(),
  check ((answer is null) = (answered_at is null))
);

create index side_chat_question_game_table_id_created_at_idx
  on public.side_chat_question (game_table_id, created_at);

alter table public.side_chat_question enable row level security;
revoke all on public.side_chat_question from anon, authenticated;
grant select on public.side_chat_question to authenticated;
grant select, insert, update, delete on public.side_chat_question to service_role;

create policy side_chat_question_member_read on public.side_chat_question
  for select to authenticated
  using (public.is_table_member(game_table_id));

-- post_message now marks the new shared message pending. Same signature and return shape.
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
  update game_table g set dm_turn_started = false where g.id = p_table_id and g.dm_turn_started;
  return query
    insert into message as msg (game_table_id, member_id, scope, body, relevance)
      values (p_table_id, v_member, 'table', p_body, 'pending')
      returning msg.id, msg.game_table_id, msg.member_id, msg.scope, msg.body, msg.created_at;
end;
$$;

-- Commits a judged outcome (kept or dropped) on a pending shared message. Returns whether it changed.
create function public.set_message_relevance(p_message_id uuid, p_relevance public.message_relevance)
returns boolean
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_rows integer;
begin
  if p_relevance not in ('kept', 'dropped') then
    raise exception 'bad relevance' using errcode = 'DM422';
  end if;
  update message set relevance = p_relevance
    where id = p_message_id and scope = 'table' and relevance = 'pending';
  get diagnostics v_rows = row_count;
  return v_rows > 0;
end;
$$;

-- Marks a pending shared message asked and posts its question, in one transaction.
-- Returns the question id, or null when the message was not pending (nothing changes).
create function public.post_side_chat_question(p_message_id uuid, p_body text)
returns uuid
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_msg message%rowtype;
  v_id uuid;
begin
  select * into v_msg from message where id = p_message_id for update;
  if not found or v_msg.scope <> 'table' or v_msg.relevance is distinct from 'pending' then
    return null;
  end if;
  update message set relevance = 'asked' where id = p_message_id;
  insert into side_chat_question (game_table_id, message_id, speaker_member_id, body)
    values (v_msg.game_table_id, v_msg.id, v_msg.member_id, p_body)
    returning id into v_id;
  return v_id;
end;
$$;

-- Settles a question: only the speaker, only once. Raises 'DM403' when the user is not a member
-- of the table or the question is not in it, 'DM406' when the user is not the speaker, and
-- 'DM409' when it is already answered. Yes keeps the message, no drops it.
create function public.answer_side_chat_question(
  p_table_id uuid, p_question_id uuid, p_user_id uuid, p_relevant boolean
)
returns table (question_id uuid, message_id uuid, answer boolean, answered_at timestamptz)
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_member uuid;
  v_q side_chat_question%rowtype;
begin
  select m.id into v_member from member m
    where m.game_table_id = p_table_id and m.user_id = p_user_id;
  if v_member is null then
    raise exception 'not a member' using errcode = 'DM403';
  end if;
  select * into v_q from side_chat_question q
    where q.id = p_question_id and q.game_table_id = p_table_id for update;
  if not found then
    raise exception 'not a member' using errcode = 'DM403';
  end if;
  if v_q.speaker_member_id <> v_member then
    raise exception 'not the speaker' using errcode = 'DM406';
  end if;
  if v_q.answer is not null then
    raise exception 'already answered' using errcode = 'DM409';
  end if;
  update side_chat_question q set answer = p_relevant, answered_at = now() where q.id = v_q.id;
  update message set relevance = case when p_relevant then 'kept' else 'dropped' end::message_relevance
    where id = v_q.message_id;
  return query
    select q.id, q.message_id, q.answer, q.answered_at from side_chat_question q where q.id = v_q.id;
end;
$$;

revoke all on function public.set_message_relevance(uuid, public.message_relevance) from public, anon, authenticated;
grant execute on function public.set_message_relevance(uuid, public.message_relevance) to service_role;
revoke all on function public.post_side_chat_question(uuid, text) from public, anon, authenticated;
grant execute on function public.post_side_chat_question(uuid, text) to service_role;
revoke all on function public.answer_side_chat_question(uuid, uuid, uuid, boolean) from public, anon, authenticated;
grant execute on function public.answer_side_chat_question(uuid, uuid, uuid, boolean) to service_role;

alter publication supabase_realtime add table public.side_chat_question;
