import { once } from "node:events";
import { test, expect, vi, beforeAll, afterAll } from "vitest";
import { app } from "../apps/backend/src/app.ts";

const server = app.listen(0, "127.0.0.1");
const http = globalThis.fetch;
const accounts = new Map<string,string>();
const profiles = new Map<string,Record<string,unknown>>();
let base: string;

beforeAll(async () => {
  if (!server.listening) await once(server, "listening");
  const address = server.address();
  if (!address || typeof address === "string") throw Error();
  base = "http://127.0.0.1:" + address.port;
  vi.stubEnv("SUPABASE_URL","https://test.invalid");
  vi.stubEnv("SUPABASE_PUBLISHABLE_KEY","test-public");
  vi.stubEnv("SUPABASE_SECRET_KEY","test-server");
  // Exercise the real SDK against a simulated Auth and PostgREST boundary.
  vi.stubGlobal("fetch", async (input: string, init: RequestInit) => {
    const url = new URL(input);
    const headers = new Headers(init.headers);
    const body = init.body ? JSON.parse(String(init.body)) : {};
    if (url.pathname === "/auth/v1/admin/users" && headers.get("apikey") === "test-server") {
      const id = crypto.randomUUID();
      accounts.set(body.email,id);
      return Response.json({ id, email: body.email });
    }
    if (url.pathname === "/auth/v1/token") {
      const id = accounts.get(body.email);
      return Response.json({ access_token: id, refresh_token: crypto.randomUUID(),
        expires_in: 3600, token_type: "bearer", user: { id } });
    }
    const id = headers.get("authorization")?.slice(7);
    if (!id || ![...accounts.values()].includes(id)) return Response.json({message:"expired"},{status:401});
    if (url.pathname === "/auth/v1/user") return Response.json({ id });
    if (url.pathname === "/rest/v1/profiles" && headers.get("apikey") === "test-public") {
      if (init.method === "POST" && body.user_id === id) {
        profiles.set(id,body);
        return new Response(null,{ status:201 });
      }
      if (url.searchParams.get("user_id") === "eq."+id) {
        const profile = profiles.get(id);
        return Response.json(headers.get("accept")?.includes("object") ? profile : [profile]);
      }
    }
    return Response.json({}, { status:403 });
  });
});
afterAll(async () => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
  await server[Symbol.asyncDispose]();
});

const sample = { diet:"veg", city:"Delhi", allergens:["peanut"], budget:500 };
function request(path: string, token?: string, body?: object) {
  return http(base+"/api/"+path, {
    method: body ? path === "eval/token" ? "POST" : "PUT" : "GET",
    headers: { "Content-Type":"application/json", ...(token ? {Authorization:token} : {}) },
    body: JSON.stringify(body)
  });
}

test.each(["", "Basic abc", "Bearer expired", "Bearer x y"])("rejects authorization %s", async value => {
  expect((await request("profile",value)).status).toBe(401);
});

test("invalid input cannot provision users", async () => {
  const size = accounts.size;
  for (const change of [{budget:-1},{city:" "},{diet:"unknown"},{allergens:[3]},{user_id:"override"}]) {
    expect((await request("eval/token",undefined,{...sample,...change})).status).toBe(400);
  }
  expect(accounts.size).toBe(size);
});

test("fresh isolated bearer sessions, four diets and profile validation", async () => {
  const tokens = new Set<string>();
  for (const diet of ["veg","jain","eggetarian","nonveg","veg"]) {
    const res = await request("eval/token",undefined,{...sample,diet});
    expect(res.status).toBe(200);
    const json = await res.json();
    expect(Object.keys(json)).toEqual(["token"]);
    tokens.add(json.token);
    const auth = "Bearer "+json.token;
    expect(await (await request("profile",auth)).json()).toMatchObject({...sample,diet});
    const profile = {...sample,diet,address:"Home",allergens:[" Dairy ","dairy"]};
    expect((await request("profile",auth,{...profile,user_id:"other"})).status).toBe(400);
    expect((await request("profile",auth,{...profile,address:" "})).status).toBe(400);
    expect((await request("profile",auth,profile)).status).toBe(200);
    expect(profiles.get(json.token)).toMatchObject({user_id:json.token,diet,allergens:["dairy"]});
  }
  expect(tokens.size).toBe(5);
});
