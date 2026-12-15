-- game_table: one campaign group ("table" is reserved in SQL). AD-1, E01-REQ-06.
create table public.game_table (
  id uuid primary key default gen_random_uuid(),
  name text not null check (length(btrim(name)) > 0),
  created_by uuid not null,
  created_at timestamptz not null default now()
);

-- member: a player at a table. The creator's display_name stays empty until story 1.2.
create table public.member (
  id uuid primary key default gen_random_uuid(),
  game_table_id uuid not null references public.game_table (id) on delete cascade,
  user_id uuid not null,
  display_name text not null default '',
  created_at timestamptz not null default now(),
  unique (game_table_id, user_id)
);

-- Row-level security on, no policy: every non-service-role request is denied.
-- Story 1.2 adds the member-only read policy.
alter table public.game_table enable row level security;
alter table public.member enable row level security;

-- Belt and braces: no table privileges for the web app's roles.
revoke all on public.game_table from anon, authenticated;
revoke all on public.member from anon, authenticated;

-- Creates the table and its first member in one transaction.
create function public.create_game_table(p_name text, p_user_id uuid)
returns table (game_table_id uuid, member_id uuid, created_at timestamptz)
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_table_id uuid;
  v_member_id uuid;
  v_created timestamptz;
begin
  insert into game_table (name, created_by)
    values (p_name, p_user_id)
    returning id, game_table.created_at into v_table_id, v_created;
  insert into member (game_table_id, user_id)
    values (v_table_id, p_user_id)
    returning id into v_member_id;
  return query select v_table_id, v_member_id, v_created;
end;
$$;

revoke all on function public.create_game_table(text, uuid) from public, anon, authenticated;
grant execute on function public.create_game_table(text, uuid) to service_role;
