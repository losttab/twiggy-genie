begin;

create table public.profiles (
  user_id uuid primary key references auth.users on delete cascade,
  address text check (length(trim(address)) between 1 and 500),
  city text not null check (length(trim(city)) between 1 and 100),
  diet text not null check (diet in ('veg','jain','eggetarian','nonveg')),
  allergens text[] not null check (cardinality(allergens) <= 50 and array_position(allergens,null) is null),
  budget integer not null check (budget > 0)
);

create table public.restaurants (
  id text primary key check (id ~ '^R[0-9]{3}$'),
  name text not null, city text not null, cuisine text not null, description text not null,
  lat double precision not null check (lat between -90 and 90),
  lng double precision not null check (lng between -180 and 180),
  rating numeric not null check (rating between 0 and 5),
  open_hours text not null, is_open boolean not null,
  price_band smallint not null check (price_band between 1 and 4)
);
create index restaurants_city_cuisine on public.restaurants(city,cuisine);

create table public.dishes (
  id text primary key check (id ~ '^D[0-9]{4}$'),
  restaurant_id text not null references public.restaurants,
  name text not null,
  veg_type text not null check (veg_type in ('veg','egg','nonveg')),
  jain_friendly boolean not null check (not jain_friendly or veg_type='veg'),
  spice_level smallint not null check (spice_level between 0 and 5),
  allergens text[] not null,
  price integer not null check (price > 0),
  prep_minutes integer not null check (prep_minutes > 0),
  rating numeric not null check (rating between 0 and 5),
  unique (restaurant_id,id)
);

create table public.carts (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users on delete cascade,
  restaurant_id text not null references public.restaurants,
  version bigint not null default 1 check (version > 0),
  unique (id,restaurant_id), unique (id,user_id,restaurant_id)
);

create index carts_owner on public.carts(user_id);

create table public.order_confirmations (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users on delete cascade,
  cart_id uuid not null, restaurant_id text not null,
  cart_version bigint not null check (cart_version > 0),
  total integer not null check (total > 0),
  created_at timestamptz not null default now(),
  expires_at timestamptz not null check (expires_at > created_at),
  consumed_at timestamptz check (consumed_at >= created_at and consumed_at < expires_at),
  high_value_ack_at timestamptz,
  foreign key (cart_id,user_id,restaurant_id) references public.carts(id,user_id,restaurant_id) on delete cascade,
  unique (id,user_id,restaurant_id,total)
);
create index confirmations_owner on public.order_confirmations(user_id,expires_at);

create table public.orders (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users on delete cascade,
  restaurant_id text not null references public.restaurants,
  confirmation_id uuid not null unique,
  total integer not null check (total > 0),
  address_snapshot text not null,
  status text not null check (status in ('PLACED','ACCEPTED','PREPARING','OUT_FOR_DELIVERY','DELIVERED','CANCELLED')),
  created_at timestamptz not null default now(),
  foreign key (confirmation_id,user_id,restaurant_id,total)
    references public.order_confirmations(id,user_id,restaurant_id,total),
  unique (id,restaurant_id)
);
create index orders_owner on public.orders(user_id,created_at desc);

create table public.cart_items (
  cart_id uuid not null, restaurant_id text not null, dish_id text not null,
  quantity integer not null check (quantity > 0),
  primary key (cart_id,dish_id),
  foreign key (cart_id,restaurant_id) references public.carts(id,restaurant_id) on delete cascade,
  foreign key (restaurant_id,dish_id) references public.dishes(restaurant_id,id)
);

create table public.order_items (
  order_id uuid not null, restaurant_id text not null, dish_id text not null,
  unit_price integer not null check (unit_price > 0),
  quantity integer not null check (quantity > 0),
  primary key (order_id,dish_id),
  foreign key (order_id,restaurant_id) references public.orders(id,restaurant_id) on delete cascade,
  foreign key (restaurant_id,dish_id) references public.dishes(restaurant_id,id)
);

-- Override Supabase default grants. Commerce writes require trusted server code.
alter table public.profiles enable row level security;
alter table public.restaurants enable row level security;
alter table public.dishes enable row level security;
alter table public.carts enable row level security;
alter table public.cart_items enable row level security;
alter table public.orders enable row level security;
alter table public.order_items enable row level security;
alter table public.order_confirmations enable row level security;
revoke all on public.profiles, public.restaurants, public.dishes, public.carts,
  public.cart_items, public.orders, public.order_items, public.order_confirmations from public, anon, authenticated;
grant select on public.profiles, public.restaurants, public.dishes, public.carts,
  public.cart_items, public.orders, public.order_items, public.order_confirmations to authenticated;
grant insert, update on public.profiles to authenticated;

create policy own_profile on public.profiles for all to authenticated
  using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
create policy read_restaurants on public.restaurants for select to authenticated
  using (true);
create policy read_dishes on public.dishes for select to authenticated
  using (true);
create policy read_carts on public.carts for select to authenticated
  using (user_id = (select auth.uid()));
create policy read_orders on public.orders for select to authenticated
  using (user_id = (select auth.uid()));
create policy read_order_confirmations on public.order_confirmations for select to authenticated
  using (user_id = (select auth.uid()));
create policy read_cart_items on public.cart_items for select to authenticated
  using (exists (select 1 from public.carts where id = cart_id and user_id = (select auth.uid())));
create policy read_order_items on public.order_items for select to authenticated
  using (exists (select 1 from public.orders where id = order_id and user_id = (select auth.uid())));
commit;
