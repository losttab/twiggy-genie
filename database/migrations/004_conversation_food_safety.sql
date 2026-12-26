begin;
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
commit;
