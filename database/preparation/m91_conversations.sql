-- M9.1 approval artifact. Do not apply without hosted approval.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '60s';
DO $$
BEGIN
  IF to_regclass('public.profiles') IS NULL
     OR NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgrelid = 'public.profiles'::regclass
                    AND tgname = 'profile_revision' AND NOT tgisinternal) THEN
    RAISE EXCEPTION 'Expected migrations 001 and 002 before M9.1';
  END IF;
  IF to_regclass('public.conversations') IS NOT NULL
     OR to_regclass('public.conversation_messages') IS NOT NULL
     OR to_regprocedure('public.effective_conversation_food(uuid,text,text[])') IS NOT NULL THEN
    RAISE EXCEPTION 'Conversation objects already exist; inspect before applying';
  END IF;
END $$;
create table public.conversations (
    id uuid primary key,
    user_id uuid not null references auth.users(id) on delete cascade,
    revision integer not null default 0 check (revision >= 0),
    price_ceiling integer check (price_ceiling >= 0),
    updated_at timestamptz not null default now()
);
create index conversations_owner_recent on public.conversations(user_id, updated_at desc, id desc);

create table public.conversation_messages (
    conversation_id uuid not null references public.conversations(id) on delete cascade,
    position bigint not null check (position > 0),
    role text not null check (role in ('user', 'assistant')),
    content text not null,
    response jsonb,
    request_id uuid,
    primary key (conversation_id, position),
    unique (conversation_id, request_id),
    check ((role = 'user' and position % 2 = 1 and response is null and request_id is null)
        or (role = 'assistant' and position % 2 = 0 and response is not null
            and jsonb_typeof(response) = 'object'))
);

alter table public.conversations enable row level security;
alter table public.conversation_messages enable row level security;
revoke all on public.conversations, public.conversation_messages from public, anon, authenticated;
grant select on public.conversations, public.conversation_messages to authenticated;
create policy read_own_conversations on public.conversations for select to authenticated
    using (user_id = (select auth.uid()));
create policy read_own_conversation_messages on public.conversation_messages for select to authenticated
    using (exists (select 1 from public.conversations c
                   where c.id = conversation_id and c.user_id = (select auth.uid())));

alter table public.conversations
  add column food_exclusions text[] not null default '{}',
  add column food_diets text[] not null default '{}',
  add constraint conversation_food_diets check (food_diets <@ array['veg','jain','eggetarian']::text[]);
create function public.effective_conversation_food(owner uuid, saved_diet text, saved_allergens text[])
returns table(diet text, allergens text[])
language sql stable set search_path = '' as $$
  select
    (select candidate from unnest(array['jain','veg','eggetarian','nonveg']) with ordinality as d(candidate, rank)
     where candidate = saved_diet or exists (
       select 1 from public.conversations c where c.user_id = owner and candidate = any(c.food_diets)
     ) order by rank limit 1),
    array(select distinct tag from (
      select unnest(saved_allergens) as tag
      union all
      select unnest(c.food_exclusions) from public.conversations c where c.user_id = owner
    ) tags order by tag);
$$;
revoke all on function public.effective_conversation_food(uuid,text,text[]) from public, anon, authenticated;
COMMIT;
