// Test-only Express reference. Use the disposable cluster and a simulated Auth identity.
import { app } from "../src/app.ts";
import { readFileSync } from "node:fs";
import { once } from "node:events";

const { user, cases } = JSON.parse(readFileSync(0, "utf8"));
if (process.env.TWIGGY_TEST_CLUSTER !== "1" ||
    new URL(process.env.DATABASE_URL).hostname !== "127.0.0.1") {
  throw Error("Expected isolated PostgreSQL");
}
process.env.SUPABASE_PUBLISHABLE_KEY = "test-only";
const request = globalThis.fetch;
globalThis.fetch = async () => Response.json({ id: user, role: "authenticated" });
const server = app.listen(0, "127.0.0.1");
await once(server, "listening");
const results = [];
for (const [path, body] of cases) {
  const response = await request(`http://127.0.0.1:${server.address().port}${path}`, {
    method: body === null ? "GET" : "PATCH",
    headers: { authorization: "Bearer fixture", "content-type": "application/json" },
    body: body === null ? undefined : JSON.stringify(body),
  });
  results.push([response.status, response.headers.get("cache-control"), await response.json()]);
}
server.close();
process.stdout.write(JSON.stringify(results), () => process.exit(0));
