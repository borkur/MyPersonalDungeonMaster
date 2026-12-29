-- Story 17.2: a log of every model decision, for the site owner only (E17-REQ-08..16).
-- Row-level security is on and there is no policy, no grant to anon or authenticated and no realtime
-- publication: only the service role writes and reads it. Rows go with their table (cascade).
-- Inputs can hold player text (never a whisper), so the table is sensitive.

create table public.dm_decision (
  id uuid primary key default gen_random_uuid(),
  game_table_id uuid not null references public.game_table (id) on delete cascade,
  game_session_id uuid,
  kind text not null,
  tier text not null,
  model text not null default '',
  input text,
  output text,
  input_tokens integer not null default 0,
  output_tokens integer not null default 0,
  cost_micros bigint not null default 0,
  outcome text not null,
  error text,
  cut boolean not null default false,
  created_at timestamptz not null default clock_timestamp()
);
create index dm_decision_table_created on public.dm_decision (game_table_id, created_at desc);
alter table public.dm_decision enable row level security;
revoke all on public.dm_decision from public, anon, authenticated;

create function public.record_decision(
  p_table_id uuid, p_session_id uuid, p_kind text, p_tier text, p_model text, p_input text, p_output text,
  p_input_tokens integer, p_output_tokens integer, p_cost_micros bigint, p_outcome text, p_error text, p_cut boolean
) returns void
language sql
security invoker
set search_path = public
as $$
  insert into dm_decision (game_table_id, game_session_id, kind, tier, model, input, output,
                           input_tokens, output_tokens, cost_micros, outcome, error, cut)
  values (p_table_id, p_session_id, p_kind, p_tier, coalesce(p_model, ''), p_input, p_output,
          coalesce(p_input_tokens, 0), coalesce(p_output_tokens, 0), coalesce(p_cost_micros, 0),
          p_outcome, p_error, coalesce(p_cut, false));
$$;
revoke all on function public.record_decision(uuid, uuid, text, text, text, text, text, integer, integer, bigint, text, text, boolean) from public, anon, authenticated;
grant execute on function public.record_decision(uuid, uuid, text, text, text, text, text, integer, integer, bigint, text, text, boolean) to service_role;
grant select, insert on public.dm_decision to service_role;

-- admin_table_view now also returns the latest 100 decisions, newest first.
-- One table's DM context as JSON, or null for an unknown table: characters, the open session's NPC
-- roster, the unanswered table talk the next reply would read (same filter and caps as
-- reply_context, but nothing is recorded), and the session state with spend.
create or replace function public.admin_table_view(p_table_id uuid)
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
                                            'spend_micros', v_session.spend_micros) end,
    'decisions', coalesce((
      select jsonb_agg(to_jsonb(d) - 'game_table_id' order by d.created_at desc, d.id desc)
        from (select * from dm_decision where game_table_id = p_table_id
                order by created_at desc, id desc limit 100) d
    ), '[]'::jsonb)
  );
end;
$$;
