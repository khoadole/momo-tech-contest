"use client";
import { useEffect, useState } from "react";
import type { User } from "@supabase/supabase-js";
import { supabase } from "./auth";

const PILL = "rounded-full border border-rule px-2.5 py-1 text-xs text-ink-2 transition-colors duration-150 hover:bg-paper-2 hover:text-ink";

/** "Đăng nhập Google" / the account's name with "Đăng xuất". A change of account reloads the page, so the watchlist
 *  and wallet shown are the new account's. Nothing renders when sign-in is not configured. */
export function AuthButton() {
  const [user, setUser] = useState<User | null>(null);
  useEffect(() => {
    if (!supabase) return;
    let first: string | undefined;
    const { data } = supabase.auth.onAuthStateChange((event, session) => {
      const id = session?.user?.id ?? "";
      if (event === "INITIAL_SESSION") first = id;
      else if ((event === "SIGNED_IN" || event === "SIGNED_OUT") && first !== undefined && id !== first) window.location.reload();
      setUser(session?.user ?? null);
    });
    return () => data.subscription.unsubscribe();
  }, []);
  if (!supabase) return null;
  if (!user) {
    return (
      <button type="button" className={PILL}
        onClick={() => supabase!.auth.signInWithOAuth({ provider: "google", options: { redirectTo: window.location.origin } })}>
        Đăng nhập Google
      </button>
    );
  }
  const name = (user.user_metadata?.full_name as string | undefined) || user.email || "Tài khoản";
  return (
    <button type="button" className={`${PILL} max-w-[11rem] truncate`} title={`${user.email ?? name} · bấm để đăng xuất`}
      onClick={() => supabase!.auth.signOut()}>
      {name.split(" ").slice(-1)[0]} · Đăng xuất
    </button>
  );
}
