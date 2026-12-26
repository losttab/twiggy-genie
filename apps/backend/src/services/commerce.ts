import { z } from "zod";
import { requireThat, type Profile } from "../guardrails/food.ts";
import { transitions } from "../simulator/lifecycle.ts";
import { transaction, type Transaction, type Query } from "./database.ts";
import { search, menu } from "./catalog.ts";
import { edit, quote, previewInput, type Cart } from "./cart.ts";

type Order = { id: string; status: string; total: number; eta_minutes: number; created_at: Date };
const confirmationId = z.uuid();
const acknowledge = z.strictObject({ confirmationId, confirmedTotal: z.int().positive() });
const placement = z.strictObject({
  confirmationId,
  confirmed: z.literal(true),
  acceptBudgetOverrun: z.boolean().default(false),
});

async function lifecycle(q: Query, user: string, id: string, cancel: boolean) {
  const [order] = await q<Order>(
    `select id,status,total,eta_minutes,created_at from orders
    where user_id=$1 and id=$2 for update`,
    [user, id],
  );
  requireThat(order, "ORDER_NOT_FOUND", 404);
  const [clock] = await q<{ elapsed: number }>(
    `select extract(epoch from clock_timestamp()-created_at)::float8
    as elapsed from orders where id=$1`,
    [id],
  );
  const steps = transitions(order.status, clock.elapsed);
  const state = steps.at(-1) ?? order.status;
  if (cancel) {
    requireThat(["PLACED", "ACCEPTED"].includes(state), "CANCELLATION_CLOSED");
    steps.push("CANCELLED");
  }
  for (const next of steps) {
    await q("update orders set status=$2 where id=$1", [id, next]);
    order.status = next;
  }
  const items = await q(
    `select dish_id,dish_name,quantity,unit_price from order_items
    where order_id=$1 order by dish_id`,
    [id],
  );
  return { ...order, items };
}

// The caller supplies an authenticated identity, never an ID from a request body.
export function commerce(user: string, db: Transaction = transaction) {
  z.uuid().parse(user);
  function withProfile<T>(run: (q: Query, p: Profile) => Promise<T>) {
    return db(async (q) => {
      // One stable lock serializes even the first cart creation and concurrent profile edits.
      const [p] = await q<Profile>("select * from profiles where user_id=$1 for update", [user]);
      requireThat(p, "PROFILE_REQUIRED");
      const [scope] = await q<Pick<Profile, "diet" | "allergens">>(
        "select scope.* from profiles p cross join lateral public.effective_conversation_food(p.user_id,p.diet,p.allergens) scope where p.user_id=$1",
        [user],
      );
      return run(q, { ...p, ...scope });
    });
  }
  function withCart<T>(run: (q: Query, p: Profile, cart?: Cart) => Promise<T>) {
    return withProfile(async (q, p) => {
      const [cart] = await q<Cart>("select * from carts where user_id=$1 and active for update", [
        user,
      ]);
      return run(q, p, cart);
    });
  }

  function checkout(input: unknown, ack: true): Promise<{ acknowledged: boolean }>;
  function checkout(input: unknown, ack: false): Promise<Order>;
  function checkout(input: unknown, ack: boolean) {
    const data = ack ? acknowledge.parse(input) : placement.parse(input);
    return withCart(async (q, p, cart) => {
      const [c] = await q<{
        cart_id: string;
        cart_version: string;
        profile_revision: string;
        expired: boolean;
        consumed_at: Date | null;
        high_value_ack_at: Date | null;
      }>(
        `select *,expires_at<=clock_timestamp() as expired
        from order_confirmations where user_id=$1 and id=$2 for update`,
        [user, data.confirmationId],
      );
      requireThat(c, "INVALID_CONFIRMATION");
      requireThat(!c.consumed_at, "CONFIRMATION_USED");
      requireThat(!c.expired, "CONFIRMATION_EXPIRED");
      requireThat(
        cart &&
          c.cart_id === cart.id &&
          c.cart_version === cart.version &&
          c.profile_revision === p.revision,
        "STALE_CONFIRMATION",
      );
      const summary = await quote(q, p, cart);
      const [same] = await q(
        `select 1 from order_confirmations where id=$1 and snapshot=$2::text::jsonb`,
        [data.confirmationId, JSON.stringify(summary)],
      );
      requireThat(same, "STALE_CONFIRMATION");
      if ("confirmedTotal" in data) {
        requireThat(
          summary.total > 2000 && summary.total === data.confirmedTotal,
          "TOTAL_MISMATCH",
        );
        await q("update order_confirmations set high_value_ack_at=clock_timestamp() where id=$1", [
          data.confirmationId,
        ]);
        return { acknowledged: true };
      }
      requireThat(summary.total <= 2000 || c.high_value_ack_at, "HIGH_VALUE_CONFIRMATION_REQUIRED");
      requireThat(summary.total <= p.budget || data.acceptBudgetOverrun, "BUDGET_ACK_REQUIRED");
      const [used] = await q(
        `update order_confirmations set consumed_at=clock_timestamp()
        where id=$1 and consumed_at is null and expires_at>clock_timestamp() returning id`,
        [data.confirmationId],
      );
      requireThat(used, "CONFIRMATION_EXPIRED");
      const [order] = await q<Order>(
        `insert into orders(user_id,restaurant_id,confirmation_id,total,
        address_snapshot,status,eta_minutes,created_at) values($1,$2,$3,$4,$5,'PLACED',$6,clock_timestamp())
        returning id,status,total,eta_minutes,created_at`,
        [
          user,
          cart.restaurant_id,
          data.confirmationId,
          summary.total,
          p.address ?? p.city,
          summary.etaMinutes,
        ],
      );
      await q(
        `insert into order_items(order_id,restaurant_id,dish_id,quantity,unit_price,dish_name)
        select $1,i.restaurant_id,d.id,i.quantity,d.price,d.name from cart_items i
        join dishes d on d.id=i.dish_id where cart_id=$2`,
        [order.id, cart.id],
      );
      await q("update carts set active=false where id=$1", [cart.id]);
      return order;
    });
  }

  return {
    searchRestaurants: (filters: unknown = {}) => withProfile((q, p) => search(q, p, filters)),
    getMenu: (id: string) =>
      withProfile((q, p) =>
        menu(
          q,
          p,
          z
            .string()
            .regex(/^R\d{3}$/)
            .parse(id),
        ),
      ),
    viewCart: () => withCart((q, p, c) => quote(q, p, c)),
    mutateCart: (input: unknown) =>
      withCart(async (q, p, c) => quote(q, p, await edit(q, user, c, input))),
    previewOrder: (input: unknown = {}) =>
      withCart(async (q, p, cart) => {
        requireThat(cart, "CART_EMPTY");
        const { spendingLimit } = previewInput.parse(input);
        if (spendingLimit && spendingLimit < (cart.spending_limit ?? Infinity)) {
          [cart] = await q<Cart>(
            "update carts set spending_limit=$2,version=version+1 where id=$1 returning *",
            [cart.id, spendingLimit],
          );
        }
        const summary = await quote(q, p, cart);
        requireThat(summary.items.length, "CART_EMPTY");
        const [confirmation] = await q<{ confirmationId: string; expiresAt: Date }>(
          `insert into order_confirmations
        (user_id,cart_id,restaurant_id,cart_version,total,expires_at,profile_revision,snapshot)
        values($1,$2,$3,$4,$5,clock_timestamp()+interval '5 minutes',$6,$7::text::jsonb)
        returning id as "confirmationId",expires_at as "expiresAt"`,
          [
            user,
            cart.id,
            cart.restaurant_id,
            cart.version,
            summary.total,
            p.revision,
            JSON.stringify(summary),
          ],
        );
        return { ...summary, ...confirmation };
      }),
    acknowledgeHighValue: (input: unknown) => checkout(input, true),
    placeOrder: (input: unknown) => checkout(input, false),
    trackOrder: (id: string) => db((q) => lifecycle(q, user, z.uuid().parse(id), false)),
    cancelOrder: (id: string) => db((q) => lifecycle(q, user, z.uuid().parse(id), true)),
  };
}
