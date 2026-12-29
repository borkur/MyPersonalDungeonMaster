-- Story 18.1: record which judge prompt made each decision, and export judged messages (E18-REQ-01..03).

alter table public.dm_decision add column prompt_version text;

-- record_decision gains an optional prompt version; existing callers that omit it keep working.
drop function public.record_decision(uuid, uuid, text, text, text, text, text, integer, integer, bigint, text, text, boolean);
create function public.record_decision(
  p_table_id uuid, p_session_id uuid, p_kind text, p_tier text, p_model text, p_input text, p_output text,
  p_input_tokens integer, p_output_tokens integer, p_cost_micros bigint, p_outcome text, p_error text, p_cut boolean,
  p_prompt_version text default null
) returns void
language sql
security invoker
set search_path = public
as $$
  insert into dm_decision (game_table_id, game_session_id, kind, tier, model, input, output,
                           input_tokens, output_tokens, cost_micros, outcome, error, cut, prompt_version)
  values (p_table_id, p_session_id, p_kind, p_tier, coalesce(p_model, ''), p_input, p_output,
          coalesce(p_input_tokens, 0), coalesce(p_output_tokens, 0), coalesce(p_cost_micros, 0),
          p_outcome, p_error, coalesce(p_cut, false), p_prompt_version);
$$;
revoke all on function public.record_decision(uuid, uuid, text, text, text, text, text, integer, integer, bigint, text, text, boolean, text) from public, anon, authenticated;
grant execute on function public.record_decision(uuid, uuid, text, text, text, text, text, integer, integer, bigint, text, text, boolean, text) to service_role;

-- A table's judge entries, oldest first, as JSON: the judged text (from the stored judge input
-- {"message": ...}; null when the input was cut), the verdict, model, prompt version and time.
-- Null for an unknown table. Ceiling stops have no input and are left out. Service role only.
create function public.admin_judged_messages(p_table_id uuid)
returns jsonb
language plpgsql
stable
security invoker
set search_path = public
as $$
begin
  if not exists (select 1 from game_table g where g.id = p_table_id) then
    return null;
  end if;
  return coalesce((
    select jsonb_agg(jsonb_build_object(
             'text', case when d.cut then null else (d.input::jsonb) ->> 'message' end,
             'verdict', d.outcome,
             'model', d.model,
             'prompt_version', d.prompt_version,
             'error', d.error,
             'created_at', d.created_at)
           order by d.created_at, d.id)
      from dm_decision d
      where d.game_table_id = p_table_id and d.kind = 'judge' and d.input is not null
  ), '[]'::jsonb);
end;
$$;
revoke all on function public.admin_judged_messages(uuid) from public, anon, authenticated;
grant execute on function public.admin_judged_messages(uuid) to service_role;
