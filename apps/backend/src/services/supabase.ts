import { createClient } from "@supabase/supabase-js";

export function publicConfig() {
  const url = process.env.SUPABASE_URL;
  const key = process.env.SUPABASE_PUBLISHABLE_KEY;
  if (!url || !key || key.startsWith("sb_secret_")) throw Error("Missing Supabase config");
  return { url: url.replace(/\/rest\/v1\/?$/, ""), key };
}

export function client(token?: string, admin = false) {
  const { url, key } = publicConfig();
  const apiKey = admin ? process.env.SUPABASE_SECRET_KEY : key;
  if (!apiKey) throw Error("Missing server config");
  return createClient(url, apiKey, {
    auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false },
    global: token ? { headers: { Authorization: "Bearer " + token } } : undefined
  });
}
