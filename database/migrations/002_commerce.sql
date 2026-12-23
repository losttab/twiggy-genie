begin;
alter table public.profiles
  add column lat double precision check (lat between -90 and 90),
  add column lng double precision check (lng between -180 and 180),
  add constraint paired_coordinates check ((lat is null) = (lng is null)),
  add column revision bigint not null default 1;

-- Even a change followed by a revert must invalidate a pending checkout.
create function public.bump_profile_revision() returns trigger language plpgsql
set search_path = '' as $$
begin
  new.revision := old.revision + 1;
  return new;
end $$;
create trigger profile_revision before update on public.profiles
  for each row execute function public.bump_profile_revision();

alter table public.carts add column active boolean not null default true,
  add column spending_limit integer check (spending_limit > 0);
create unique index one_active_cart on public.carts(user_id) where active;
alter table public.order_confirmations add column snapshot jsonb,
  add column profile_revision bigint;
alter table public.order_items add column dish_name text;
alter table public.orders add column eta_minutes integer check (eta_minutes > 0);

create function public.validate_order_transition() returns trigger language plpgsql
set search_path = '' as $$
begin
  if tg_op = 'INSERT' then
    if new.status = 'PLACED' then return new; end if;
  elsif (old.status,new.status) in (
    ('PLACED','ACCEPTED'),('ACCEPTED','PREPARING'),
    ('PREPARING','OUT_FOR_DELIVERY'),('OUT_FOR_DELIVERY','DELIVERED'),
    ('PLACED','CANCELLED'),('ACCEPTED','CANCELLED')
  ) then return new;
  end if;
  raise exception 'INVALID_TRANSITION';
end $$;
create trigger order_transition before insert or update of status on public.orders
  for each row execute function public.validate_order_transition();
commit;
