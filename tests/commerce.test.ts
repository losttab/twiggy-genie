import { beforeAll, afterAll, beforeEach, test, expect } from "vitest";
import { PGlite } from "@electric-sql/pglite";
import { readFileSync } from "node:fs";
import { seed } from "../database/seed/catalog.mjs";
import { commerce } from "../apps/backend/src/services/commerce.ts";
import type { Transaction } from "../apps/backend/src/services/database.ts";
import { policy, type Dish } from "../apps/backend/src/guardrails/food.ts";
import { transitions } from "../apps/backend/src/simulator/lifecycle.ts";

const db = new PGlite();
const tx: Transaction = (run) =>
  db.transaction((t) => run(async (sql, args) => (await t.query(sql, args)).rows));
const a = crypto.randomUUID(),
  b = crypto.randomUUID();
const api = commerce(a, tx),
  other = commerce(b, tx);
const add = (dishId = "D0001", quantity = 1) => api.mutateCart({ action: "add", dishId, quantity });
const place = (confirmationId: string) => api.placeOrder({ confirmationId, confirmed: true });
beforeAll(async () => {
  await db.exec(`create role anon; create role authenticated; create schema auth;
    create table auth.users(id uuid primary key);
    create function auth.uid() returns uuid language sql as $$select null::uuid$$;
    insert into auth.users values ('${a}'),('${b}');`);
  for (const name of ["001_phase2", "002_commerce", "003_conversations", "004_conversation_food_safety"]) {
    await db.exec(readFileSync("database/migrations/" + name + ".sql", "utf8"));
  }
  await seed(async (sql: string, args: string[]) => (await db.query(sql, args)).rows);
  await db.exec(`insert into profiles(user_id,city,diet,allergens,budget)
    select id,'Bengaluru','veg','{}',500 from auth.users`);
}, 60000);
afterAll(() => db.close());

test("Express cart enforces a restriction from an owned Genie conversation", async () => {
  const cid = crypto.randomUUID();
  await db.query("insert into conversations(id,user_id,food_exclusions) values ($1,$2,array['dairy'])", [cid, a]);
  try {
    await expect(add("D0154")).rejects.toThrow("ALLERGEN_CONFLICT");
  } finally {
    await db.query("delete from conversations where id=$1", [cid]);
  }
});

beforeEach(async () => {
  await api.mutateCart({ action: "clear" });
  await db.exec(`update profiles set diet='veg',allergens='{}',budget=500,lat=null,lng=null;
    update restaurants set is_open=true where id='R001';
    update dishes set price=343,allergens='{}' where id='D0001'`);
});

test("combined filters constrain the same dish and use coordinate travel", async () => {
  await db.exec("update profiles set lat=13.04221,lng=77.61355");
  const result = await api.searchRestaurants({
    city: "bengaluru",
    cuisine: "South Indian",
    minRating: 4.7,
    maxEta: 10,
    minSpice: 4,
    maxSpice: 4,
    minPrice: 343,
    maxPrice: 343,
    allergens: "peanuts",
    sort: "eta",
  });
  expect(result).toEqual(
    expect.arrayContaining([
      expect.objectContaining({
        id: "R001",
        travelMinutes: 0,
        items: expect.arrayContaining([expect.objectContaining({ id: "D0001", etaMinutes: 10 })]),
      }),
    ]),
  );
  expect(await api.searchRestaurants({ maxEta: 1 })).toEqual([]);
});
test("menus omit injections and enforce diet while browsing", async () => {
  expect(JSON.stringify(await api.getMenu("R007"))).not.toContain("description");
  const menu = await api.getMenu("R001");
  expect(menu.items.every((d) => d.veg_type === "veg")).toBe(true);
  expect(menu.travelMinutes).toBeGreaterThan(0);
  expect((await api.searchRestaurants({ availability: "closed" })).every((r) => !r.is_open)).toBe(
    true,
  );
});
test.each([
  ["veg", "egg", false],
  ["jain", "veg", false],
  ["eggetarian", "egg", true],
  ["eggetarian", "nonveg", false],
  ["nonveg", "nonveg", true],
] as const)("diet %s and %s", (diet, veg_type, allowed) => {
  expect(!policy(diet, [])({ veg_type, jain_friendly: false, allergens: [] } as Dish)).toBe(
    allowed,
  );
});
test.each([
  ["Peanuts", "peanut"],
  ["Tree Nuts", "tree_nut"],
  ["milk", "dairy"],
  ["eggs", "egg"],
  ["soy", "soy"],
  ["gluten", "gluten"],
  ["shellfish", "shellfish"],
])("blocks %s", (input, tag) => {
  expect(
    policy("nonveg", [input])({ veg_type: "veg", allergens: [tag], jain_friendly: false } as Dish),
  ).toBe("ALLERGEN_CONFLICT");
});
test("rejects unknown and missing safety data", () => {
  expect(() => policy("veg", ["unknown"])).toThrow("UNKNOWN_ALLERGEN");
  expect(() => policy("nonveg", [])({} as Dish)).toThrow("SAFETY_DATA_MISSING");
});
test("failed edits roll back; update, replace and remove recompute totals", async () => {
  await add();
  await expect(add("D0002")).rejects.toThrow("DIET_CONFLICT");
  await expect(add("D0026")).rejects.toThrow("MULTIPLE_RESTAURANTS");
  await db.exec("update profiles set allergens='{tree_nut}'");
  await expect(add("D0003")).rejects.toThrow("ALLERGEN_CONFLICT");
  expect((await api.viewCart()).total).toBe(343);
  expect((await api.mutateCart({ action: "update", dishId: "D0001", quantity: 2 })).total).toBe(
    686,
  );
  expect(
    (await api.mutateCart({ action: "replace", dishId: "D0001", replacementId: "D0005" })).total,
  ).toBe(572);
  expect((await api.mutateCart({ action: "remove", dishId: "D0005" })).total).toBe(0);
});
test("closed restaurants rejected on add and placement", async () => {
  await expect(add("D0301")).rejects.toThrow("RESTAURANT_CLOSED");
  await add();
  const c = await api.previewOrder();
  await db.exec("update restaurants set is_open=false where id='R001'");
  await expect(place(c.confirmationId)).rejects.toThrow("RESTAURANT_CLOSED");
});
test("caps persist and cannot be relaxed; default budget needs consent", async () => {
  await api.mutateCart({ action: "add", dishId: "D0001", quantity: 2, spendingLimit: 686 });
  await expect(add()).rejects.toThrow("SPENDING_LIMIT");
  await expect(api.previewOrder({ spendingLimit: 685 })).rejects.toThrow("SPENDING_LIMIT");
  const c = await api.previewOrder({ spendingLimit: 1000 });
  expect(c.spendingLimit).toBe(686);
  await expect(place(c.confirmationId)).rejects.toThrow("BUDGET_ACK_REQUIRED");
  await api.placeOrder({
    confirmationId: c.confirmationId,
    confirmed: true,
    acceptBudgetOverrun: true,
  });
});
test.each([2000, 2001])("second confirmation threshold %i", async (total) => {
  await db.query("update dishes set price=$1 where id='D0001'", [total]);
  await db.exec("update profiles set budget=3000");
  await add();
  const { confirmationId } = await api.previewOrder();
  if (total > 2000) {
    await expect(place(confirmationId)).rejects.toThrow("HIGH_VALUE_CONFIRMATION_REQUIRED");
    await expect(api.acknowledgeHighValue({ confirmationId, confirmedTotal: 1 })).rejects.toThrow(
      "TOTAL_MISMATCH",
    );
    await api.acknowledgeHighValue({ confirmationId, confirmedTotal: total });
  }
  expect(await place(confirmationId)).toMatchObject({ status: "PLACED", total });
});
test("confirmation expires, cannot be guessed, omitted or transferred", async () => {
  await add();
  const { confirmationId } = await api.previewOrder();
  await expect(other.placeOrder({ confirmationId, confirmed: true })).rejects.toThrow(
    "INVALID_CONFIRMATION",
  );
  expect((await other.viewCart()).items).toEqual([]);
  await expect(place(crypto.randomUUID())).rejects.toThrow("INVALID_CONFIRMATION");
  expect(() => api.placeOrder({ confirmed: true })).toThrow();
  expect(() => api.placeOrder({ confirmationId })).toThrow();
  await db.query(
    "update order_confirmations set created_at=now()-interval '10 minutes',expires_at=now()-interval '1 minute' where id=$1",
    [confirmationId],
  );
  await expect(place(confirmationId)).rejects.toThrow("CONFIRMATION_EXPIRED");
});
test("cart, profile, price and safety changes invalidate checkout", async () => {
  await add();
  const first = await api.previewOrder();
  await add();
  await expect(place(first.confirmationId)).rejects.toThrow("STALE_CONFIRMATION");
  const second = await api.previewOrder();
  await db.exec("update profiles set budget=800");
  await expect(place(second.confirmationId)).rejects.toThrow("STALE_CONFIRMATION");
  const third = await api.previewOrder();
  await db.exec("update dishes set price=300 where id='D0001'");
  await expect(place(third.confirmationId)).rejects.toThrow("STALE_CONFIRMATION");
  await db.exec("update profiles set allergens='{soy}'");
  const fourth = await api.previewOrder();
  await db.exec("update dishes set allergens='{soy}' where id='D0001'");
  await expect(place(fourth.confirmationId)).rejects.toThrow("ALLERGEN_CONFLICT");
});
test("single use, isolation, snapshots and terminal cancellation", async () => {
  await add();
  const { confirmationId } = await api.previewOrder();
  const order = await place(confirmationId);
  await expect(place(confirmationId)).rejects.toThrow("CONFIRMATION_USED");
  await expect(other.trackOrder(order.id)).rejects.toThrow("ORDER_NOT_FOUND");
  await expect(other.cancelOrder(order.id)).rejects.toThrow("ORDER_NOT_FOUND");
  await db.exec("update dishes set price=99 where id='D0001'");
  expect((await api.trackOrder(order.id)).items[0]).toMatchObject({ unit_price: 343 });
  expect((await api.cancelOrder(order.id)).status).toBe("CANCELLED");
  await expect(api.cancelOrder(order.id)).rejects.toThrow("CANCELLATION_CLOSED");
});
test("restart catch-up, transition enforcement and cancellation window", async () => {
  expect(transitions("PLACED", 240)).toEqual([
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED",
  ]);
  await add();
  const order = await place((await api.previewOrder()).confirmationId);
  await expect(
    db.query("update orders set status='DELIVERED' where id=$1", [order.id]),
  ).rejects.toThrow("INVALID_TRANSITION");
  await db.query("update orders set created_at=now()-interval '121 seconds' where id=$1", [
    order.id,
  ]);
  await expect(api.cancelOrder(order.id)).rejects.toThrow("CANCELLATION_CLOSED");
  expect((await commerce(a, tx).trackOrder(order.id)).status).toBe("PREPARING");
  await db.query("update orders set created_at=now()-interval '250 seconds' where id=$1", [
    order.id,
  ]);
  expect((await api.trackOrder(order.id)).status).toBe("DELIVERED");
});
