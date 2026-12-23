import { Router } from "express";
import { randomBytes, randomUUID } from "node:crypto";
import { z } from "zod";
import { authenticate } from "../middleware/auth.ts";
import { client } from "../services/supabase.ts";

const evaluation = z.strictObject({
  city: z.string().trim().min(1).max(100),
  diet: z.enum(["veg","jain","eggetarian","nonveg"]),
  allergens: z.array(z.string().trim().min(1).max(80).toLowerCase()).max(50)
    .transform(items => [...new Set(items)]),
  budget: z.int().positive().max(2147483647)
});
const profile = evaluation.extend({
  address: z.string().trim().min(1).max(500),
  lat:z.number().min(-90).max(90).nullable().default(null),
  lng:z.number().min(-180).max(180).nullable().default(null)
}).refine(p=>(p.lat===null)===(p.lng===null));
export const routes = Router();

routes.get("/profile", authenticate, async (_req, res) => {
  const { data, error } = await res.locals.db.from("profiles")
    .select("address,city,diet,allergens,budget,lat,lng").eq("user_id", res.locals.userId).maybeSingle();
  if (error) throw error;
  res.json(data);
});

routes.put("/profile", authenticate, async (req, res) => {
  const input = profile.safeParse(req.body);
  if (!input.success) return res.status(400).json({ error: "Invalid profile" });
  const { error } = await res.locals.db.from("profiles")
    .upsert({ ...input.data, user_id: res.locals.userId });
  if (error) throw error;
  res.json(input.data);
});

routes.post("/eval/token", async (req, res) => {
  const input = evaluation.safeParse(req.body);
  if (!input.success) return res.status(400).json({ error: "Invalid evaluation profile" });
  const admin = client(undefined, true).auth.admin;
  const credentials = {
    email: "eval-" + randomUUID() + "@example.com",
    password: randomBytes(32).toString("hex")
  };
  const { data, error } = await admin.createUser({ ...credentials, email_confirm: true });
  if (error || !data.user) throw Error("Provisioning failed");
  const id = data.user.id;
  try {
    const login = await client().auth.signInWithPassword(credentials);
    const session = login.data.session;
    if (login.error || !session || session.user.id !== id) throw Error("Login failed");
    const result = await client(session.access_token).from("profiles")
      .insert({ ...input.data, user_id: id });
    if (result.error) throw result.error;
    res.json({ token: session.access_token });
  } catch (failure) {
    await admin.deleteUser(id);
    throw failure;
  }
});
