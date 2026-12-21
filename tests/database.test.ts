import { PGlite } from "@electric-sql/pglite";
import { readFileSync } from "node:fs";
import { test, expect } from "vitest";
import { seed } from "../database/seed/catalog.mjs";

test("migration, repeatable full seed, foreign keys and ownership policies", async () => {
  const db = new PGlite();
  const a = crypto.randomUUID(), b = crypto.randomUUID(), cart = crypto.randomUUID();
  const confirm = crypto.randomUUID(), order = crypto.randomUUID();
  try {
    await db.exec(`
      create role authenticated;
      create role anon;
      create schema auth;
      grant usage on schema auth to authenticated;
      create table auth.users(id uuid primary key);
      create function auth.uid() returns uuid language sql as
        $$ select current_setting('test.uid')::uuid $$;
      insert into auth.users values ('${a}'),('${b}');
    `);
    await db.exec(readFileSync("database/migrations/001_phase2.sql","utf8"));
    for (let n=0; n<2; n++) {
      await seed(async (sql: string, params: string[]) => (await db.query(sql,params)).rows);
    }
    const rows = async (table: string) => (await db.query("select * from " + table)).rows.length;
    expect(await rows("restaurants")).toBe(120);
    expect(await rows("dishes")).toBe(3000);
    await db.exec(`
      insert into carts(id,user_id,restaurant_id) values ('${cart}','${a}','R001');
      insert into cart_items values ('${cart}','R001','D0001',1);
      insert into order_confirmations(id,user_id,cart_id,restaurant_id,cart_version,total,expires_at)
        values ('${confirm}','${a}','${cart}','R001',1,343,now()+interval '5 minutes');
      insert into orders(id,user_id,restaurant_id,confirmation_id,total,address_snapshot,status)
        values ('${order}','${a}','R001','${confirm}',343,'Home','PLACED');
      insert into order_items values ('${order}','R001','D0001',343,1);
    `);
    await expect(db.exec(`insert into cart_items values ('${cart}','R001','D3000',1)`)).rejects.toThrow();
    await db.exec(`set role authenticated; set test.uid='${a}';
      insert into profiles values ('${a}',null,'Delhi','veg','{}',500);`);
    const tables = ["profiles","carts","cart_items","orders","order_items","order_confirmations"];
    for (const table of tables) expect(await rows(table)).toBe(1);
    await expect(db.exec("update orders set status='DELIVERED'")).rejects.toThrow();
    await db.exec(`set test.uid='${b}'`);
    for (const table of tables) expect(await rows(table)).toBe(0);
    await expect(db.exec(`insert into profiles values ('${a}',null,'Delhi','veg','{}',500)`)).rejects.toThrow(/row-level security/);
    await db.exec("reset role; set role anon");
    await expect(rows("profiles")).rejects.toThrow();
  } finally { await db.close(); }
}, 60000);
