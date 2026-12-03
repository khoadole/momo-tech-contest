"use client";
// Google sign-in through Supabase Auth (03/12). Signed in, every request to /api/* carries the Supabase access token
// and the engine (engine/src/momo_agent/auth.py) checks it with Supabase, so the watchlist belongs to the account.
// Signed out, the app works as before for guests. Without NEXT_PUBLIC_SUPABASE_* at build time there is no sign-in.
import { createClient } from "@supabase/supabase-js";

const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
const key = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;
export const supabase = url && key ? createClient(url, key) : null;

let token = "";

// installed when this module loads in the browser, before the page's first fetch, which waits for the stored
// session so a signed-in reload never asks the engine as a guest
if (typeof window !== "undefined" && supabase) {
  const ready = supabase.auth.getSession().then(({ data }) => { token = data.session?.access_token ?? ""; });
  supabase.auth.onAuthStateChange((_event, session) => { token = session?.access_token ?? ""; });
  const plain = window.fetch.bind(window);
  window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
    const target = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
    if (!target.startsWith("/api/") && !target.startsWith(`${window.location.origin}/api/`)) return plain(input, init);
    await ready;
    if (!token) return plain(input, init);
    const headers = new Headers(init?.headers ?? (input instanceof Request ? input.headers : undefined));
    headers.set("Authorization", `Bearer ${token}`);
    return plain(input, { ...init, headers });
  };
}
