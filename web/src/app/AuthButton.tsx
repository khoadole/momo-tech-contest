"use client";
import { useEffect, useState } from "react";
import type { User } from "@supabase/supabase-js";
import { loadedAccount, supabase } from "./auth";

const PILL = "rounded-full border border-rule px-2.5 py-1 text-xs text-ink-2 transition-colors duration-150 hover:bg-paper-2 hover:text-ink";

/** "Đăng nhập Google" / the account's name with "Đăng xuất". A change of account reloads the page, so the watchlist
 *  and wallet shown are the new account's. Nothing renders when sign-in is not configured. */
export function AuthButton() {
  const [user, setUser] = useState<User | null>(null);
  useEffect(() => {
    if (!supabase) return;
    const { data } = supabase.auth.onAuthStateChange((_event, session) => {
      // another account than the page was loaded with (just back from Google, signed in or out): reload, so the
      // chats, wallet and watchlist shown are that account's (auth.scoped)
      if ((session?.user?.id ? `u_${session.user.id}` : "") !== loadedAccount) window.location.reload();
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
  return <AccountMenu user={user} />;
}

/** The Google avatar; a tap opens the name, the email and "Đăng xuất" (one tap never signs out by mistake). */
function AccountMenu({ user }: { user: User }) {
  const [open, setOpen] = useState(false);
  const [broken, setBroken] = useState(false);
  const meta = user.user_metadata ?? {};
  const name = (meta.full_name as string | undefined) || (meta.name as string | undefined) || user.email || "Tài khoản";
  const avatar = (meta.avatar_url as string | undefined) || (meta.picture as string | undefined);
  useEffect(() => {
    if (!open) return;
    const close = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(false); };
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [open]);
  return (
    <div className="relative">
      <button type="button" onClick={() => setOpen((o) => !o)} aria-haspopup="menu" aria-expanded={open}
        aria-label={`Tài khoản: ${name}`} title={user.email ?? name}
        className="flex h-8 w-8 items-center justify-center overflow-hidden rounded-full border border-rule bg-paper-2 text-xs font-medium text-ink-2 transition-shadow duration-150 hover:ring-2 hover:ring-rule">
        {avatar && !broken
          // eslint-disable-next-line @next/next/no-img-element -- a Google avatar URL; the static export has no image optimizer
          ? <img src={avatar} alt="" referrerPolicy="no-referrer" className="h-full w-full object-cover" onError={() => setBroken(true)} />
          : name.trim().charAt(0).toUpperCase()}
      </button>
      {open && (
        <>
          <button type="button" aria-label="Đóng" className="fixed inset-0 z-40 cursor-default" onClick={() => setOpen(false)} />
          <div role="menu" className="absolute right-0 z-50 mt-2 w-56 rounded-[10px] border border-rule bg-paper p-3 text-xs shadow-lg">
            <p className="truncate font-medium text-ink">{name}</p>
            {user.email && <p className="truncate text-ink-3">{user.email}</p>}
            <p className="mt-1 text-ink-3">Lịch sử chat và ví được đồng bộ theo tài khoản này.</p>
            <button type="button" role="menuitem" onClick={() => supabase!.auth.signOut()}
              className="mt-3 w-full rounded-full border border-rule px-2.5 py-1.5 text-ink-2 transition-colors duration-150 hover:bg-paper-2 hover:text-ink">
              Đăng xuất
            </button>
          </div>
        </>
      )}
    </div>
  );
}
