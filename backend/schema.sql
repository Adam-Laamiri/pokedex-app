-- Run in your own Supabase SQL editor once. No direct anonymous access.
create table if not exists public.beta_reports (
 id uuid primary key, created_at timestamptz not null default now(), wrong text,
 correct jsonb not null, image text not null, notes text not null default '',
 status text not null default 'pending' check(status in ('pending','approved','rejected'))
);
alter table public.beta_reports enable row level security;
revoke all on public.beta_reports from anon, authenticated;
create table if not exists public.beta_quota (
 day date not null, kind text not null, n integer not null, primary key(day,kind)
);
alter table public.beta_quota enable row level security;
revoke all on public.beta_quota from anon, authenticated;
create or replace function public.reserve_beta_quota(p_kind text,p_limit integer) returns boolean language plpgsql security definer set search_path=public as $$
declare current_count integer;
begin
 if p_kind not in ('report','tts') or p_limit<1 or p_limit>1000 then return false; end if;
 insert into public.beta_quota(day,kind,n) values ((now() at time zone 'UTC')::date,p_kind,1)
 on conflict(day,kind) do update set n=beta_quota.n+1 where beta_quota.n<p_limit returning n into current_count;
 return current_count is not null;
end; $$;
revoke all on function public.reserve_beta_quota(text,integer) from public, anon, authenticated;
grant execute on function public.reserve_beta_quota(text,integer) to service_role;

-- V7: hard global daily request count and monthly character budget for voice.
-- A reservation is charged before the external call, even if the provider fails.
-- The single transaction lock serializes reservations and avoids concurrent overspend.
create or replace function public.reserve_voice_budget(p_chars integer,p_daily integer,p_monthly integer)
returns boolean language plpgsql security definer set search_path=public as $$
declare d date := (now() at time zone 'UTC')::date;
        m date := date_trunc('month',now() at time zone 'UTC')::date;
        used_daily integer; used_monthly integer;
begin
 if p_chars is null or p_daily is null or p_monthly is null or p_chars<1 or p_chars>900 or p_daily<1 or p_daily>100 or p_monthly<1 or p_monthly>250000 then return false; end if;
 perform pg_advisory_xact_lock(76342119);
 select coalesce((select n from beta_quota where day=d and kind='tts'),0) into used_daily;
 select coalesce((select n from beta_quota where day=m and kind='tts-month-chars'),0) into used_monthly;
 if used_daily>=p_daily or used_monthly+p_chars>p_monthly then return false; end if;
 insert into beta_quota(day,kind,n) values(d,'tts',1) on conflict(day,kind) do update set n=beta_quota.n+1;
 insert into beta_quota(day,kind,n) values(m,'tts-month-chars',p_chars) on conflict(day,kind) do update set n=beta_quota.n+p_chars;
 return true;
end; $$;
revoke all on function public.reserve_voice_budget(integer,integer,integer) from public, anon, authenticated;
grant execute on function public.reserve_voice_budget(integer,integer,integer) to service_role;
