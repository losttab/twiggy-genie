"use client";

import { createClient, type Session, type SupabaseClient } from "@supabase/supabase-js";
import { useEffect, useState } from "react";
import { createApi } from "./api";

let sdk: SupabaseClient | undefined;

export function auth() {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;
  if (!url || !key) throw Error("Missing public authentication configuration");
  sdk ??= createClient(url, key);
  return sdk.auth;
}

export const api = createApi(auth);

type AuthState = { status: "loading" | "unavailable" } | { status: "ready"; session: Session | null };

export function useSession() {
  const [state, setState] = useState<AuthState>({ status: "loading" });
  useEffect(() => {
    let active = true;
    let unsubscribe: (() => void) | undefined;
    try {
      const client = auth();
      const { data } = client.onAuthStateChange((_, session) => {
        if (active) setState({ status: "ready", session });
      });
      unsubscribe = () => data.subscription.unsubscribe();
    } catch {
      setState({ status: "unavailable" });
    }
    return () => { active = false; unsubscribe?.(); };
  }, []);
  return state;
}
