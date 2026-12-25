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
