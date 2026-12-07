-- Run once on existing V7 project. Additive, no existing reports or quotas deleted.
create table if not exists public.carddex_entitlements (
 user_id uuid primary key references auth.users(id) on delete cascade,
 paid_until timestamptz, manual_plus boolean not null default false,
 stripe_customer text unique
);
create table if not exists public.carddex_subscriptions (
 subscription_id text primary key, user_id uuid not null references auth.users(id) on delete cascade,
 active boolean not null default false, valid_until timestamptz not null default now(), event_created bigint not null default 0
);
create table if not exists public.carddex_usage_counts (
 user_id uuid references auth.users(id) on delete cascade, kind text not null, period date not null, n integer not null default 0,
 primary key(user_id,kind,period)
);
create table if not exists public.carddex_audio_cache (
 key text primary key, audio text, lease_until timestamptz, lease_token uuid, created_at timestamptz not null default now()
);
alter table public.carddex_entitlements enable row level security;
alter table public.carddex_subscriptions enable row level security;
alter table public.carddex_usage_counts enable row level security;
alter table public.carddex_audio_cache enable row level security;
revoke all on public.carddex_entitlements,public.carddex_subscriptions,public.carddex_usage_counts,public.carddex_audio_cache from anon,authenticated;
grant all on public.carddex_entitlements,public.carddex_subscriptions,public.carddex_usage_counts,public.carddex_audio_cache to service_role;
create or replace function public.carddex_is_plus(p_user uuid) returns boolean language sql stable security definer set search_path=public as $$
 select exists(select 1 from carddex_entitlements where user_id=p_user and (manual_plus or paid_until>now())) or exists(select 1 from carddex_subscriptions where user_id=p_user and active and valid_until>now());
$$;
create or replace function public.carddex_usage(p_user uuid) returns jsonb language plpgsql security definer set search_path=public as $$
declare plus boolean:=carddex_is_plus(p_user); d date:=(now() at time zone 'UTC')::date; w date:=date_trunc('week',now() at time zone 'UTC')::date; used integer;
begin
 select coalesce((select n from carddex_usage_counts where user_id=p_user and kind=case when plus then 'tts-day' else 'tts-week' end and period=case when plus then d else w end),0) into used;
 return jsonb_build_object('plan',case when plus then 'plus' else 'free' end,'limit',100,'used',used,'remaining',greatest(0,100-used),'reset',case when plus then d+1 else w+7 end);
end; $$;
-- One lock protects budget, account allowance and per-audio generation lease.
-- Cached server deliveries count toward the account allowance; device replays do not.
create or replace function public.carddex_voice_begin(p_user uuid,p_key text,p_chars integer,p_daily integer,p_monthly integer,p_lease uuid) returns jsonb language plpgsql security definer set search_path=public as $$
declare d date:=(now() at time zone 'UTC')::date; w date:=date_trunc('week',now() at time zone 'UTC')::date; plus boolean; usage jsonb; cached carddex_audio_cache%rowtype;
begin
 if p_user is null or p_lease is null or p_key !~ '^[a-f0-9]{64}$' or p_chars not between 1 and 900 then return jsonb_build_object('state','invalid'); end if;
 perform pg_advisory_xact_lock(76342119);
 usage:=carddex_usage(p_user); plus:=(usage->>'plan')='plus';
 if (usage->>'remaining')::int<=0 then return jsonb_build_object('state','user_limit'); end if;
 select * into cached from carddex_audio_cache where key=p_key;
 if cached.audio is null and cached.lease_until>now() then return jsonb_build_object('state','busy'); end if;
 if cached.audio is null then
  delete from carddex_audio_cache where created_at<now()-interval '30 days' and (lease_until is null or lease_until<now());
  delete from carddex_audio_cache where key in (select key from carddex_audio_cache where audio is not null order by created_at desc offset 300);
  if not reserve_voice_budget(p_chars,p_daily,p_monthly) then return jsonb_build_object('state','global_limit'); end if;
  insert into carddex_audio_cache(key,lease_until,lease_token) values(p_key,now()+interval '60 seconds',p_lease) on conflict(key) do update set lease_until=excluded.lease_until,lease_token=excluded.lease_token;
 end if;
 insert into carddex_usage_counts values(p_user,'tts-day',d,1) on conflict(user_id,kind,period) do update set n=carddex_usage_counts.n+1;
 insert into carddex_usage_counts values(p_user,'tts-week',w,1) on conflict(user_id,kind,period) do update set n=carddex_usage_counts.n+1;
 return case when cached.audio is not null then jsonb_build_object('state','cached','audio',cached.audio) else jsonb_build_object('state','generate') end;
end; $$;
create or replace function public.carddex_voice_finish(p_key text,p_lease uuid,p_audio text) returns boolean language plpgsql security definer set search_path=public as $$
begin
 if p_audio is null then delete from carddex_audio_cache where key=p_key and lease_token=p_lease and audio is null; return true; end if;
 if length(p_audio)>2500000 then return false; end if;
 update carddex_audio_cache set audio=p_audio,lease_until=null,lease_token=null where key=p_key and lease_token=p_lease;
 return found;
end; $$;
create or replace function public.carddex_report_quota(p_user uuid) returns boolean language plpgsql security definer set search_path=public as $$
declare n_now int; d date:=(now() at time zone 'UTC')::date;
begin
 insert into carddex_usage_counts values(p_user,'reports',d,1) on conflict(user_id,kind,period) do update set n=carddex_usage_counts.n+1 where carddex_usage_counts.n<20 returning n into n_now;
 return n_now is not null;
end; $$;
-- Owner-reviewed examples only. Raw user photographs are not exposed by the index endpoint.
create table if not exists public.carddex_review_vectors(report_id uuid primary key references beta_reports(id) on delete cascade, card_id text not null, language text not null check(language in ('en','ja')), vector text not null check(length(vector)=768), active boolean not null default false);
alter table public.carddex_review_vectors enable row level security;
revoke all on public.carddex_review_vectors from anon,authenticated;
grant all on public.carddex_review_vectors to service_role;
create or replace function public.carddex_review_index() returns jsonb language sql security definer set search_path=public as $$
 select coalesce(jsonb_agg(jsonb_build_object('id',v.card_id,'language',v.language,'vector',v.vector)),'[]'::jsonb) from (select v.* from carddex_review_vectors v join beta_reports b on b.id=v.report_id where v.active and b.status='approved' order by v.report_id limit 5000) v;
$$;
create or replace function public.carddex_update_review(p_id uuid,p_status text,p_vector text default null,p_activate boolean default false) returns boolean language plpgsql security definer set search_path=public as $$
declare r beta_reports%rowtype;
begin
 if p_status not in ('approved','rejected','pending') then return false; end if;
 select * into r from beta_reports where id=p_id for update;if not found then return false;end if;
 update beta_reports set status=p_status where id=p_id;
 if p_status='approved' and p_vector ~ '^[A-Za-z0-9+/]{768}$' then
 insert into carddex_review_vectors values(p_id,r.correct->>'id',r.correct->>'language',p_vector,p_activate) on conflict(report_id) do update set vector=excluded.vector,active=excluded.active;
 else update carddex_review_vectors set active=false where report_id=p_id;end if;
 return true;
end; $$;
revoke all on function public.carddex_is_plus(uuid),public.carddex_usage(uuid),public.carddex_voice_begin(uuid,text,integer,integer,integer,uuid),public.carddex_voice_finish(text,uuid,text),public.carddex_report_quota(uuid),public.carddex_review_index(),public.carddex_update_review(uuid,text,text,boolean) from public,anon,authenticated;
grant execute on function public.carddex_is_plus(uuid),public.carddex_usage(uuid),public.carddex_voice_begin(uuid,text,integer,integer,integer,uuid),public.carddex_voice_finish(text,uuid,text),public.carddex_report_quota(uuid),public.carddex_review_index(),public.carddex_update_review(uuid,text,text,boolean) to service_role;
create or replace function public.carddex_billing_info(p_user uuid) returns jsonb language sql security definer set search_path=public as $$
 select jsonb_build_object('customer',(select stripe_customer from carddex_entitlements where user_id=p_user),'plus',carddex_is_plus(p_user));
$$;
create or replace function public.carddex_set_customer(p_user uuid,p_customer text) returns boolean language plpgsql security definer set search_path=public as $$
begin
 if p_customer !~ '^cus_[A-Za-z0-9]+$' then return false;end if;
 insert into carddex_entitlements(user_id,stripe_customer) values(p_user,p_customer) on conflict(user_id) do update set stripe_customer=excluded.stripe_customer where carddex_entitlements.stripe_customer is null or carddex_entitlements.stripe_customer=excluded.stripe_customer;
 return found;
end; $$;
create or replace function public.carddex_subscription_event(p_user uuid,p_customer text,p_sub text,p_active boolean,p_until timestamptz,p_created bigint) returns boolean language plpgsql security definer set search_path=public as $$
begin
 if not exists(select 1 from carddex_entitlements where user_id=p_user and stripe_customer=p_customer) or p_sub !~ '^sub_[A-Za-z0-9]+$' then return false;end if;
 insert into carddex_subscriptions values(p_sub,p_user,p_active,p_until,p_created) on conflict(subscription_id) do update set active=excluded.active,valid_until=excluded.valid_until,event_created=excluded.event_created where carddex_subscriptions.user_id=excluded.user_id and carddex_subscriptions.event_created<=excluded.event_created;
 return found;
end; $$;
create or replace function public.carddex_owner_stats() returns jsonb language sql security definer set search_path=public as $$
 select jsonb_build_object('accounts',(select count(*) from auth.users),'plus_accounts',(select count(*) from auth.users u where carddex_is_plus(u.id)), 'reports_pending',(select count(*) from beta_reports where status='pending'),'active_review_vectors',(select count(*) from carddex_review_vectors where active),'cached_audio',(select count(*) from carddex_audio_cache where audio is not null),'cache_bytes',(select coalesce(sum(length(audio)),0) from carddex_audio_cache),'generations_today',coalesce((select n from beta_quota where day=(now() at time zone 'UTC')::date and kind='tts'),0),'characters_this_month',coalesce((select n from beta_quota where day=date_trunc('month',now() at time zone 'UTC')::date and kind='tts-month-chars'),0));
$$;
revoke all on function public.carddex_billing_info(uuid),public.carddex_set_customer(uuid,text),public.carddex_subscription_event(uuid,text,text,boolean,timestamptz,bigint),public.carddex_owner_stats() from public,anon,authenticated;
grant execute on function public.carddex_billing_info(uuid),public.carddex_set_customer(uuid,text),public.carddex_subscription_event(uuid,text,text,boolean,timestamptz,bigint),public.carddex_owner_stats() to service_role;
-- Keep existing V7 configured limits; permit larger owner-set caps later (not increased automatically).
create or replace function public.reserve_voice_budget(p_chars integer,p_daily integer,p_monthly integer)
returns boolean language plpgsql security definer set search_path=public as $$
declare d date := (now() at time zone 'UTC')::date;
 m date := date_trunc('month',now() at time zone 'UTC')::date;
 used_daily integer; used_monthly integer;
begin
 if p_chars is null or p_daily is null or p_monthly is null or p_chars<1 or p_chars>900 or p_daily<1 or p_daily>10000 or p_monthly<1 or p_monthly>2000000 then return false; end if;
 perform pg_advisory_xact_lock(76342119);
 select coalesce((select n from beta_quota where day=d and kind='tts'),0) into used_daily;
 select coalesce((select n from beta_quota where day=m and kind='tts-month-chars'),0) into used_monthly;
 if used_daily>=p_daily or used_monthly+p_chars>p_monthly then return false; end if;
 insert into beta_quota(day,kind,n) values(d,'tts',1) on conflict(day,kind) do update set n=beta_quota.n+1;
 insert into beta_quota(day,kind,n) values(m,'tts-month-chars',p_chars) on conflict(day,kind) do update set n=beta_quota.n+p_chars;
 return true;
end; $$;
revoke all on function public.reserve_voice_budget(integer,integer,integer) from public,anon,authenticated;
grant execute on function public.reserve_voice_budget(integer,integer,integer) to service_role;
