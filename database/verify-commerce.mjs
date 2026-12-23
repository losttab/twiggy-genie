import { once } from "node:events";
import { app } from "../apps/backend/src/app.ts";
import { client } from "../apps/backend/src/services/supabase.ts";
import { transaction } from "../apps/backend/src/services/database.ts";

const server = app.listen(0, "127.0.0.1");
const ids = new Set();
const admin = client(undefined, true).auth.admin;
let step = "startup";
function check(ok) {
  if (!ok) throw Error("Check failed");
}
try {
  await once(server, "listening");
  const base = "http://127.0.0.1:" + server.address().port + "/api/";
  const profile = { city: "Bengaluru", diet: "veg", allergens: ["tree nut"], budget: 500 };
  async function call(token, path, method = "GET", body) {
    const response = await fetch(base + path, {
      method,
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: "Bearer " + token } : {}),
      },
      body: JSON.stringify(body),
    });
    return response.json();
  }
  async function account() {
    const { token } = await call(null, "eval/token", "POST", profile);
    check(token);
    const {
      data: { user },
    } = await client(token).auth.getUser(token);
    check(user?.email?.startsWith("eval-") && !ids.has(user.id));
    ids.add(user.id);
    return (path, method, body) => call(token, path, method, body);
  }
  step = "test users";
  const a = await account(),
    b = await account();
  step = "filters";
  const matches = await a(
    "restaurants?cuisine=South%20Indian&minSpice=4&maxPrice=343&minRating=4&maxEta=60",
  );
  check(matches.some((r) => r.id === "R001" && r.items.some((d) => d.id === "D0001")));
  step = "menu";
  const menu = await a("restaurants/R001/menu");
  check(menu.items.length && !menu.items.some((d) => ["D0002", "D0003"].includes(d.id)));
  const edit = (body) => a("cart", "PATCH", body);
  step = "guardrails";
  for (const [dishId, code] of [
    ["D0002", "DIET_CONFLICT"],
    ["D0003", "ALLERGEN_CONFLICT"],
    ["D0301", "RESTAURANT_CLOSED"],
  ]) {
    check((await edit({ action: "add", dishId })).code === code);
  }
  step = "cart";
  check((await edit({ action: "add", dishId: "D0001" })).total === 343);
  check((await b("cart")).total === 0);
  const preview = () => a("orders/preview", "POST", {});
  const place = (confirmationId, who = a) =>
    who("orders", "POST", { confirmationId, confirmed: true, acceptBudgetOverrun: true });
  step = "profile change";
  const before = await preview();
  check(before.confirmationId);
  await a("profile", "PUT", { ...profile, address: "Test" });
  check((await place(before.confirmationId)).code === "STALE_CONFIRMATION");
  step = "cart change";
  const initial = await preview();
  check((await edit({ action: "update", dishId: "D0001", quantity: 6 })).total === 2058);
  check((await place(initial.confirmationId)).code === "STALE_CONFIRMATION");
  const { confirmationId } = await preview();
  step = "second approval";
  check((await place(confirmationId, b)).code === "INVALID_CONFIRMATION");
  check((await place(confirmationId)).code === "HIGH_VALUE_CONFIRMATION_REQUIRED");
  check(
    (await a("orders/acknowledge", "POST", { confirmationId, confirmedTotal: 2058 })).acknowledged,
  );
  step = "simultaneous checkout";
  const results = await Promise.all([place(confirmationId), place(confirmationId)]);
  const order = results.find((r) => r.status === "PLACED");
  check(order?.total === 2058 && results.some((r) => r.code === "CONFIRMATION_USED"));
  step = "tracking and cancellation";
  const path = "orders/" + order.id;
  check((await b(path)).code === "ORDER_NOT_FOUND");
  check((await b(path + "/cancel", "POST")).code === "ORDER_NOT_FOUND");
  check((await a(path)).items[0].unit_price === 343);
  check((await a(path + "/cancel", "POST")).status === "CANCELLED");
  check((await a("cart")).total === 0);
  step = "expired preview";
  const [owner] = ids;
  await edit({ action: "add", dishId: "D0001" });
  const expired = await preview();
  await transaction((q) =>
    q(
      `update order_confirmations set created_at=now()-interval '6 minutes',
    expires_at=now()-interval '1 minute' where user_id=$1 and id=$2`,
      [owner, expired.confirmationId],
    ),
  );
  check((await place(expired.confirmationId)).code === "CONFIRMATION_EXPIRED");
  step = "simulator catch-up";
  const next = await place((await preview()).confirmationId);
  check(next.status === "PLACED");
  for (const [seconds, status] of [
    [65, "ACCEPTED"],
    [125, "PREPARING"],
    [185, "OUT_FOR_DELIVERY"],
    [245, "DELIVERED"],
  ]) {
    await transaction((q) =>
      q(
        `update orders set created_at=now()-make_interval(secs=>$3::float8)
      where user_id=$1 and id=$2`,
        [owner, next.id, seconds],
      ),
    );
    check((await a("orders/" + next.id)).status === status);
  }
  check((await a("orders/" + next.id + "/cancel", "POST")).code === "CANCELLATION_CLOSED");
  console.log("Expiry, all simulator stages and terminal cancellation denial passed");
  console.log(
    "HTTP discovery, safety, isolated carts, stale previews, high value, concurrent placement, tracking and cancellation passed",
  );
} catch {
  console.error("Failed at", step);
  process.exitCode = 1;
} finally {
  await server[Symbol.asyncDispose]();
  for (const id of ids) {
    try {
      const { error } = await admin.deleteUser(id);
      check(!error);
      const [result] = await transaction((q) =>
        q(
          `select
        not exists(select from orders where user_id=$1) and
        not exists(select from carts where user_id=$1) and
        not exists(select from order_confirmations where user_id=$1) and
        not exists(select from profiles where user_id=$1) as clean`,
          [id],
        ),
      );
      check(result.clean);
    } catch {
      console.error("Temporary account cleanup could not be verified");
      process.exitCode = 1;
    }
  }
}
