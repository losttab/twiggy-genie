import { z } from "zod";
import { policy, requireThat, type Dish, type Profile } from "../guardrails/food.ts";
import { travel, type Restaurant } from "./catalog.ts";
import type { Query } from "./database.ts";

const dishId = z.string().regex(/^D\d{4}$/);
const quantity = z.int().min(1).max(100);
const limit = z.int().min(1).max(2147483647);
export const mutation = z.discriminatedUnion("action", [
  z.strictObject({
    action: z.literal("add"),
    dishId,
    quantity: quantity.default(1),
    spendingLimit: limit.optional(),
  }),
  z.strictObject({ action: z.literal("remove"), dishId }),
  z.strictObject({ action: z.literal("update"), dishId, quantity }),
  z.strictObject({
    action: z.literal("replace"),
    dishId,
    replacementId: dishId,
    quantity: quantity.optional(),
  }),
  z.strictObject({ action: z.literal("clear") }),
]);
export type Cart = {
  id: string;
  restaurant_id: string;
  version: string;
  spending_limit: number | null;
};
type Line = Dish & { quantity: number };

export async function edit(q: Query, user: string, current: Cart | undefined, input: unknown) {
  const m = mutation.parse(input);
  let cart = current;
  if (m.action === "clear") {
    if (cart) await q("update carts set active=false,version=version+1 where id=$1", [cart.id]);
    return;
  }
  let count = "quantity" in m ? m.quantity : undefined;
  if (m.action !== "add") {
    requireThat(cart, "CART_EMPTY");
    const [removed] = await q<{ quantity: number }>(
      "delete from cart_items where cart_id=$1 and dish_id=$2 returning quantity",
      [cart.id, m.dishId],
    );
    requireThat(removed, "ITEM_NOT_FOUND", 404);
    count ??= removed.quantity;
  }
  if (m.action !== "remove") {
    const id = m.action === "replace" ? m.replacementId : m.dishId;
    const [dish] = await q<Dish>("select restaurant_id from dishes where id=$1 for share", [id]);
    requireThat(dish, "DISH_NOT_FOUND", 404);
    if (!cart) {
      [cart] = await q<Cart>("insert into carts(user_id,restaurant_id) values($1,$2) returning *", [
        user,
        dish.restaurant_id,
      ]);
    }
    requireThat(cart.restaurant_id === dish.restaurant_id, "MULTIPLE_RESTAURANTS");
    await q(
      `insert into cart_items(cart_id,restaurant_id,dish_id,quantity) values($1,$2,$3,$4)
      on conflict(cart_id,dish_id) do update set quantity=cart_items.quantity+excluded.quantity`,
      [cart.id, cart.restaurant_id, id, count!],
    );
  }
  requireThat(cart, "CART_EMPTY");
  const [updated] = await q<Cart>(
    `update carts set version=version+1,
    active=exists(select 1 from cart_items where cart_id=$1),
    spending_limit=least(spending_limit,$2::integer) where id=$1 returning *`,
    [cart.id, m.action === "add" ? (m.spendingLimit ?? null) : null],
  );
  return updated;
}

export async function quote(q: Query, p: Profile, cart?: Cart) {
  const rows = cart
    ? await q<Line>(
        `select d.*,i.quantity from cart_items i
    join dishes d on d.id=i.dish_id where cart_id=$1 order by d.id for share of d,i`,
        [cart.id],
      )
    : [];
  if (!cart || !rows.length)
    return { items: [], total: 0, etaMinutes: 0, warnings: [], spendingLimit: null };
  const [r] = await q<Restaurant>(
    "select id,city,lat,lng,is_open from restaurants where id=$1 for share",
    [cart.restaurant_id],
  );
  requireThat(r?.is_open, "RESTAURANT_CLOSED");
  requireThat(p.city.trim().toLowerCase() === r.city.toLowerCase(), "OUTSIDE_CITY");
  const check = policy(p.diet, p.allergens);
  const items = rows.map((d) => {
    const conflict = check(d);
    requireThat(!conflict, conflict ?? "UNSAFE_ITEM");
    requireThat(d.quantity <= 100, "QUANTITY_LIMIT");
    return {
      dishId: d.id,
      name: d.name,
      quantity: d.quantity,
      unitPrice: d.price,
      subtotal: d.price * d.quantity,
    };
  });
  const total = items.reduce((sum, item) => sum + item.subtotal, 0);
  const spendingLimit = cart.spending_limit;
  requireThat(
    total <= 2147483647 && (spendingLimit == null || total <= spendingLimit),
    "SPENDING_LIMIT",
  );
  const warnings: string[] = [];
  if (total > p.budget) warnings.push("ABOVE_DEFAULT_BUDGET");
  if (total > 2000) warnings.push("HIGH_VALUE");
  const trip = travel(r, p);
  return {
    restaurantId: r.id,
    items,
    total,
    spendingLimit,
    warnings,
    ...trip,
    etaMinutes: trip.travelMinutes + Math.max(...rows.map((d) => d.prep_minutes)),
  };
}

export const previewInput = z.strictObject({ spendingLimit: limit.optional() });
