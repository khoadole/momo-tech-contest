"use client";
// Google sign-in through Supabase Auth (03/12). Signed in, every request to /api/* carries the Supabase access token
// and the engine (engine/src/momo_agent/auth.py) checks it with Supabase, so the watchlist belongs to the account.
// Signed out, the app works as before for guests. Without NEXT_PUBLIC_SUPABASE_* at build time there is no sign-in.
import { createClient } from "@supabase/supabase-js";

const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
const key = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;
export const supabase = url && key ? createClient(url, key) : null;

let token = "";

/** The account this page was loaded as, read from the session supabase-js keeps in localStorage (no network): "" for
 *  a guest. The page's stored chats, wallet and limits are kept per account (scoped). */
export const loadedAccount: string = (() => {
  if (typeof window === "undefined" || !url) return "";
  try {
    const ref = new URL(url).hostname.split(".")[0];
    const s = JSON.parse(localStorage.getItem(`sb-${ref}-auth-token`) || "null");
    return s?.user?.id ? `u_${s.user.id}` : "";
  } catch { return ""; }
})();

/** A localStorage key for this account: a guest keeps the plain key (data saved before sign-in existed stays the
 *  guest's), an account gets its own copy, so two people on one browser never see each other's chats. */
export function scoped(key: string): string {
  return loadedAccount ? `${key}:${loadedAccount}` : key;
}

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
  if (loadedAccount) syncAccountStore(ready, plain);
}

// ---------- an account's chats, wallet and limits, the same on every device (engine /api/store, 03/12) ----------
// The page keeps them in localStorage under scoped keys ("momo_agent_threads_v1:u_<id>"). Signed in, the server copy
// is pulled first: if it differs, it is written here and the page reloads once to show it. Only then are local writes
// pushed (1 s after the last one), so a new device never overwrites the account's chats with its empty list.
const SYNCED = /^(momo_agent_(?:threads|persona|wallet|limits|purchases)_v1):(u_[\w-]+)$/;

function syncAccountStore(ready: Promise<void>, plain: typeof fetch) {
  const call = (path: string, init?: RequestInit) =>
    plain(path, { ...init, headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` } });
  const pending = new Map<string, string | null>();
  let pulled = false;
  let timer: ReturnType<typeof setTimeout> | undefined;
  const flush = () => {
    for (const [k, v] of pending) call(`/api/store/${k}`, { method: "PUT", body: JSON.stringify({ value: v }) }).catch(() => {});
    pending.clear();
  };
  const queue = (key: string, value: string | null) => {
    const m = SYNCED.exec(key);
    if (!m || m[2] !== loadedAccount) return;
    pending.set(m[1], value);
    if (pulled) { clearTimeout(timer); timer = setTimeout(flush, 1000); }
  };
  const set = Storage.prototype.setItem, remove = Storage.prototype.removeItem;
  Storage.prototype.setItem = function (k: string, v: string) { set.call(this, k, v); if (this === localStorage) queue(k, v); };
  Storage.prototype.removeItem = function (k: string) { remove.call(this, k); if (this === localStorage) queue(k, null); };
  window.addEventListener("pagehide", flush);

  ready.then(async () => {
    if (!token) return;
    const r = await call("/api/store").catch(() => null);
    if (!r?.ok) { pulled = true; return; }  // engine unreachable: keep working locally, push later writes
    const items: Record<string, string> = (await r.json()).items ?? {};
    let changed = false;
    for (const [k, v] of Object.entries(items)) {
      const local = `${k}:${loadedAccount}`;
      if (localStorage.getItem(local) !== v) { set.call(localStorage, local, v); changed = true; }
    }
    const once = `momo_synced:${loadedAccount}`;
    if (changed && sessionStorage.getItem(once) !== "1") {
      sessionStorage.setItem(once, "1");
      pending.clear();  // the page re-reads the server copy after the reload
      window.location.reload();
      return;
    }
    pulled = true;
    if (pending.size) timer = setTimeout(flush, 1000);
    // first sign-in on this device with nothing on the server yet: send what this account has here
    if (!Object.keys(items).length) {
      for (let i = 0; i < localStorage.length; i++) {
        const k = localStorage.key(i) ?? "";
        if (SYNCED.test(k)) queue(k, localStorage.getItem(k));
      }
    }
  });
}
