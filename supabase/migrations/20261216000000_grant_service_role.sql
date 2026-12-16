-- Hosted projects do not grant new public tables to service_role by default,
-- so the DM service needs its privileges stated (AD-1: only the service writes).
grant select, insert, update, delete on public.game_table to service_role;
grant select, insert, update, delete on public.member to service_role;
