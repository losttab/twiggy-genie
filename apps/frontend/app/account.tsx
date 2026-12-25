"use client";

import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import Link from "next/link";
import { ApiError } from "../lib/api";
import { api, auth, useSession } from "../lib/auth";
import type { Diet, Profile } from "../lib/contracts";
import { Brand } from "./components/workspace";
import { ThemeControl } from "./components/theme-control";
import { Button, Card, ErrorState, Field, Loading } from "./components/ui";

function Account({ title, children }: { title: string; children: ReactNode }) {
  return <main className="account-shell">
    <header className="account-top"><Brand /><ThemeControl /></header>
    <Card className="account-card">
      <h1>{title}</h1>
      <div className="mt-5 grid gap-4">{children}</div>
    </Card>
  </main>;
}

export function Credentials({ signup = false }: { signup?: boolean }) {
  const [message, setMessage] = useState("");
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const account = useSession();

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const credentials = { email: String(fields.get("email")).trim(), password: String(fields.get("password")) };
    setBusy(true);
    setMessage("");
    setFailed(false);
    try {
      const result = signup
        ? await auth().signUp({ ...credentials, options: { emailRedirectTo: location.origin + "/profile" } })
        : await auth().signInWithPassword(credentials);
      if (result.error) { setFailed(true); setMessage(result.error.message); }
      else if (!result.data.session) setMessage("Check your email to confirm your account.");
      else location.replace(signup ? "/profile" : "/");
    } catch {
      setFailed(true);
      setMessage("Authentication unavailable. Check the connection and configuration.");
    } finally { setBusy(false); }
  }

  const signedIn = account.status === "ready" && account.session;
  return <Account title={signup ? "Create your account" : "Log in to Twiggy"}>
    {signedIn ? <Link className="button button-primary" href="/">Continue to Genie</Link> : <>
      {account.status === "unavailable" && <ErrorState>Authentication is not configured.</ErrorState>}
      <form className="grid gap-4" onSubmit={submit}>
        <Field label="Email"><input type="email" name="email" autoComplete="email" required /></Field>
        <Field label="Password"><input type="password" name="password"
          autoComplete={signup ? "new-password" : "current-password"} required minLength={signup ? 8 : 1} /></Field>
        <Button variant="primary" disabled={busy || account.status !== "ready"}>
          {busy ? "Please wait..." : signup ? "Sign up" : "Log in"}
        </Button>
      </form>
      {message && (failed ? <ErrorState>{message}</ErrorState> : <p role="status">{message}</p>)}
      <Link className="account-link" href={signup ? "/login" : "/signup"}>
        {signup ? "Already registered? Log in" : "Create an account"}
      </Link>
    </>}
  </Account>;
}

export function ProfileForm() {
  const account = useSession();
  const owner = account.status === "ready" ? account.session?.user.id : undefined;

  useEffect(() => {
    if (account.status === "ready" && !account.session) location.replace("/login");
  }, [account]);

  return <Account title="Your food profile">
    {owner ? <ProfileEditor key={owner} /> :
      account.status === "unavailable" ? <ErrorState>Authentication is not configured.</ErrorState> :
      <Loading>{account.status === "ready" ? "Opening login" : "Restoring session"}</Loading>}
  </Account>;
}

const diets: Record<Diet, string> = {
  veg: "Vegetarian", jain: "Jain", eggetarian: "Eggetarian", nonveg: "Non-vegetarian",
};

function ProfileEditor() {
  const [profile, setProfile] = useState<Profile | null>();
  const [attempt, setAttempt] = useState(0);
  const [loadError, setLoadError] = useState("");
  const [message, setMessage] = useState("");
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    api.profile(controller.signal).then(value => {
      if (!controller.signal.aborted) setProfile(value);
    }).catch(error => {
      if (!controller.signal.aborted) setLoadError(error instanceof ApiError ? error.message : "Could not load profile.");
    });
    return () => controller.abort();
  }, [attempt]);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const address = String(fields.get("address")).trim();
    const city = String(fields.get("city")).trim();
    const unchangedLocation = address === profile?.address && city === profile?.city;
    setBusy(true);
    setFailed(false);
    setMessage("");
    try {
      setProfile(await api.updateProfile({
        address, city, diet: fields.get("diet") as Diet, budget: Number(fields.get("budget")),
        allergens: String(fields.get("allergens")).split(",").map(value => value.trim()).filter(Boolean),
        lat: unchangedLocation ? profile?.lat : null, lng: unchangedLocation ? profile?.lng : null,
      }));
      setMessage("Profile saved.");
    } catch (error) {
      setFailed(true);
      setMessage(error instanceof ApiError ? error.message : "Could not save. Try again.");
    } finally { setBusy(false); }
  }

  async function logout() {
    setBusy(true);
    try {
      const { error } = await auth().signOut({ scope: "local" });
      if (error) throw error;
      location.replace("/login");
    } catch { setFailed(true); setMessage("Could not log out. Try again."); setBusy(false); }
  }

  return <>
    {loadError ? <ErrorState retry={() => { setLoadError(""); setAttempt(value => value + 1); }}>{loadError}</ErrorState> :
      profile === undefined ? <Loading>Loading profile</Loading> : <form className="grid gap-4" onSubmit={save}>
        <Field label="Delivery address"><input name="address" required maxLength={500} defaultValue={profile?.address ?? ""} autoComplete="street-address" /></Field>
        <Field label="City"><input name="city" required maxLength={100} defaultValue={profile?.city} autoComplete="address-level2" /></Field>
        <Field label="Diet"><select name="diet" required defaultValue={profile?.diet ?? ""}>
          <option value="" disabled>Select diet</option>
          {Object.entries(diets).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select></Field>
        <Field label="Allergens, separated by commas"><input name="allergens" placeholder="Peanut, dairy" defaultValue={profile?.allergens.join(", ")} /></Field>
        <Field label="Default budget (INR)"><input name="budget" type="number" min="1" max="2147483647" required defaultValue={profile?.budget} /></Field>
        <Button variant="primary" disabled={busy}>{busy ? "Please wait..." : "Save profile"}</Button>
      </form>}
    {message && (failed ? <ErrorState>{message}</ErrorState> : <p role="status">{message}</p>)}
    <div className="flex flex-wrap gap-2">
      <Link className="button button-secondary" href="/">Back to Genie</Link>
      <Button onClick={logout} disabled={busy}>Log out</Button>
    </div>
  </>;
}
