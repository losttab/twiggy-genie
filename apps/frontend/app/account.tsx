"use client";

import { useEffect, useState, type FormEvent } from "react";
import { createClient, type SupabaseClient } from "@supabase/supabase-js";
import Link from "next/link";

let sdk: SupabaseClient;
function auth() {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;
  if (!url || !key) throw Error("Missing public configuration");
  sdk ??= createClient(url, key);
  return sdk.auth;
}

export function Credentials({ signup = false }: { signup?: boolean }) {
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const credentials = { email: String(fields.get("email")).trim(), password: String(fields.get("password")) };
    setBusy(true);
    try {
      const result = signup
        ? await auth().signUp({ ...credentials, options: { emailRedirectTo: location.origin + "/profile" } })
        : await auth().signInWithPassword(credentials);
      if (result.error) setMessage(result.error.message);
      else if (!result.data.session) setMessage("Check your email to confirm your account.");
      else location.replace("/profile");
    } catch { setMessage("Authentication unavailable. Check the connection and configuration."); }
    finally { setBusy(false); }
  }
  return <main className="account">
    <h1>{signup ? "Create your account" : "Log in to Twiggy"}</h1>
    <form onSubmit={submit}>
      <label>Email<input type="email" name="email" autoComplete="email" required /></label>
      <label>Password<input type="password" name="password" autoComplete={signup ? "new-password" : "current-password"} required minLength={signup ? 8 : 1} /></label>
      <button disabled={busy}>{signup ? "Sign up" : "Log in"}</button>
    </form>
    <p role="status">{message}</p>
    <Link href={signup ? "/login" : "/signup"}>{signup ? "Already registered? Log in" : "Create an account"}</Link>
  </main>;
}

type Profile = { city: string; address: string | null; diet: string; allergens: string[]; budget: number };

async function requestProfile(body?: Profile) {
  const { data: { session } } = await auth().getSession();
  if (!session) { location.replace("/login"); throw Error(); }
  const result = await fetch("/api/profile", {
    method: body ? "PUT" : "GET", cache: "no-store",
    headers: { Authorization: "Bearer " + session.access_token, "Content-Type": "application/json" },
    body: body && JSON.stringify(body)
  });
  if (result.status === 401) location.replace("/login");
  if (!result.ok) throw Error();
  return await result.json() as Profile | null;
}

export function ProfileForm() {
  const [profile, setProfile] = useState<Profile | null>();
  const [message, setMessage] = useState("");
  useEffect(() => {
    let active = true;
    try {
      let owner: string | undefined;
      const { data } = auth().onAuthStateChange((event, session) => {
        if (event === "SIGNED_OUT") location.replace("/login");
        if (session && owner && session.user.id !== owner) location.reload();
        if (session) owner = session.user.id;
      });
      requestProfile().then(value => { if (active) setProfile(value); })
        .catch(() => setMessage("Unable to load profile. Try reloading."));
      return () => { active = false; data.subscription.unsubscribe(); };
    } catch { setMessage("Authentication is not configured."); }
  }, []);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    setMessage("Saving…");
    try {
      await requestProfile({
        address: String(fields.get("address")), city: String(fields.get("city")),
        diet: String(fields.get("diet")), budget: Number(fields.get("budget")),
        allergens: String(fields.get("allergens")).split(",").map(v => v.trim()).filter(Boolean)
      });
      setMessage("Profile saved.");
    } catch { setMessage("Could not save. Check your details and try again."); }
  }
  async function logout() {
    try {
      const { error } = await auth().signOut({ scope: "local" });
      if (error) throw error;
      location.replace("/login");
    } catch { setMessage("Logout failed. Try again."); }
  }
  return <main className="account">
    <h1>Your food profile</h1>
    {profile !== undefined && <form onSubmit={save}>
      <label>Delivery address<input name="address" required maxLength={500} defaultValue={profile?.address ?? ""} /></label>
      <label>City<input name="city" required maxLength={100} defaultValue={profile?.city} /></label>
      <label>Diet<select name="diet" required defaultValue={profile?.diet ?? ""}>
        <option value="" disabled>Select diet</option>
        {["veg","jain","eggetarian","nonveg"].map(d => <option key={d}>{d}</option>)}
      </select></label>
      <label>Allergens, separated by commas<input name="allergens" placeholder="peanut, dairy" defaultValue={profile?.allergens.join(", ")} /></label>
      <label>Default budget (₹)<input name="budget" type="number" min="1" max="2147483647" required defaultValue={profile?.budget} /></label>
      <button>Save profile</button>
    </form>}
    <p role="status">{message || (profile === undefined ? "Loading…" : "")}</p>
    <button onClick={logout}>Log out</button>
  </main>;
}
