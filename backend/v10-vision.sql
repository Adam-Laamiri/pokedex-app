-- Optional enhanced vision only; do not re-run the original schema or change voice limits.
create or replace function public.reserve_vision_budget(p_daily integer,p_monthly integer)
returns boolean language plpgsql security definer set search_path=public as $$
declare d date := (now() at time zone 'UTC')::date;
        m date := date_trunc('month',now() at time zone 'UTC')::date;
        used_daily integer; used_monthly integer;
begin
 if p_daily is null or p_monthly is null or p_daily<1 or p_daily>100 or p_monthly<1 or p_monthly>1000 then return false; end if;
 perform pg_advisory_xact_lock(76342120);
 select coalesce((select n from beta_quota where day=d and kind='vision-day'),0) into used_daily;
 select coalesce((select n from beta_quota where day=m and kind='vision-month'),0) into used_monthly;
 if used_daily>=p_daily or used_monthly>=p_monthly then return false; end if;
 insert into beta_quota(day,kind,n) values(d,'vision-day',1) on conflict(day,kind) do update set n=beta_quota.n+1;
 insert into beta_quota(day,kind,n) values(m,'vision-month',1) on conflict(day,kind) do update set n=beta_quota.n+1;
 return true;
end; $$;
revoke all on function public.reserve_vision_budget(integer,integer) from public, anon, authenticated;
grant execute on function public.reserve_vision_budget(integer,integer) to service_role;
