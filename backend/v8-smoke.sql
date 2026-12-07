-- Optional owner-only smoke test AFTER the migration and creating a test account.
-- All writes rolled back; no provider call, no actual audio, no payment.
-- Uses the newest account; use a development database or isolated test account.
begin;
do $$
declare u uuid; k text; lease uuid:=gen_random_uuid(); x jsonb; d date:=(now() at time zone 'UTC')::date; w date:=date_trunc('week',now() at time zone 'UTC')::date;
begin
 select id into u from auth.users order by created_at desc limit 1;
 if u is null then raise exception 'Create a test account first';end if;
 perform pg_advisory_xact_lock(76342119);
 delete from carddex_usage_counts where user_id=u;
 delete from carddex_subscriptions where user_id=u;
 insert into carddex_entitlements(user_id,manual_plus,paid_until) values(u,false,null) on conflict(user_id) do update set manual_plus=false,paid_until=null;
 k:=md5(gen_random_uuid()::text)||md5(gen_random_uuid()::text);
 insert into carddex_audio_cache(key,audio) values(k,'SUQz');
 x:=carddex_usage(u); if x->>'plan'<>'free' or (x->>'remaining')::int<>100 then raise exception 'Free quota invalid';end if;
 for i in 1..100 loop
  x:=carddex_voice_begin(u,k,10,1,1,lease);if x->>'state'<>'cached' then raise exception 'Cached request % blocked: %',i,x;end if;
 end loop;
 x:=carddex_voice_begin(u,k,10,1,1,lease);if x->>'state'<>'user_limit' then raise exception 'Free account limit not enforced';end if;
 update carddex_entitlements set manual_plus=true where user_id=u;
 delete from carddex_usage_counts where user_id=u and kind='tts-day';
 x:=carddex_usage(u);if x->>'plan'<>'plus' or (x->>'remaining')::int<>100 then raise exception 'Plus quota invalid';end if;
 for i in 1..100 loop
  x:=carddex_voice_begin(u,k,10,1,1,lease);if x->>'state'<>'cached' then raise exception 'Plus request % blocked',i;end if;
 end loop;
 x:=carddex_voice_begin(u,k,10,1,1,lease);if x->>'state'<>'user_limit' then raise exception 'Plus account limit not enforced';end if;
 raise notice 'V8 smoke passed: 100/week Free, 100/day Plus, cache bypasses provider budget, request 101 rejected.';
end $$;
rollback;
