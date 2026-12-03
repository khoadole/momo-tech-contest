"use client";

import Image from "next/image";
import { AuthButton } from "./AuthButton";
import { useEffect, useLayoutEffect, useMemo, useRef, useState, useSyncExternalStore, type ReactNode } from "react";

type Offer = { seller: string; name: string; price: number; url?: string; trust: number; price_is_reference?: boolean; price_flag?: string | null };
type Evidence = { label: string; value: string; source?: string; url?: string; as_of?: string };
type StepStatus = "pass" | "warn" | "fail" | "skip";
type Step = { key: string; title: string; status: StepStatus; summary: string; evidence: Evidence[]; rule?: string };
type Card = {
  final_verdict: string; final_verdict_vi: string; query: string; display?: string | null; confidence: string; best: Offer | null;
  offers: Offer[]; excluded: { name: string; seller: string; price: number; why: string; url?: string | null }[];
  reasons: string[]; caveats: string[]; fetched_at?: string;
  steps?: Step[]; missing?: string[]; next_checks?: string[];
  coverage: Record<string, { status: string; n?: number; stale_from?: string }>;
  reviews: { n: number; raw_avg?: number; weighted_avg?: number | null;
  labels?: Record<string, number>; complaints?: { rating: number;
  quote: string }[];
  praise?: { rating: number; quote: string }[] };
  review_list?: ReviewItem[];
  category?: string; alternatives?: Alternative[];
};
// shop.review_list: the reviews the score came from, newest first, with the listing to check them on (01/12)
type ReviewItem = { rating: number; quote: string; label: string; source?: string | null; date?: string | null; purchased?: boolean; url?: string | null };
type Check = { key: string; ok: boolean; value: string; detail: string };
type Finance = {
  verdict: string; verdict_vi: string; price: number;
  persona: string; checks: Check[]; actions: string[];
  strategy?: StrategyId; strategy_vi?: string; max_budget?: number | null;
  work_hours?: number; cooling_days?: number; is_essential?: boolean;
  item_query?: string; item_name?: string; seller?: string; url?: string | null;
  safe_to_spend?: number; pay_now?: number;
  plan?: { method: string; months: number; per_month: string; fee_total: string };  // the user asked to pay later
};
type WatchlistItem = {
  persona: string; query: string; name: string; price: number;
  seller: string; url?: string | null; reason: string;
  cooling_days: number; payday: number; created_at: string;
};
type Thread = {
  id: string; title: string; msgs: Msg[]; persona: string; strategy: StrategyId; updatedAt: number;
};
type AgentId = "advisor" | "finance";
type EnvelopeItem = { limit: number; spent: number };
type Msg = {
  agent: "user" | AgentId;
  text: string;
  headline?: string;
  points?: string[];
  private?: boolean;
  card?: Card;
  finance?: Finance;
  alternatives?: Alternative[];
  listings?: Listing[];  // the listings at a price the user asked about (engine room._handle_listing_question)
  max_budget?: number | null;
  wallet_ok?: boolean | null;  // true: passed @taichinh's wallet check; false: none did (cheaper, still not fitting)
  options?: string[];  // replies offered as buttons, e.g. "Bạn muốn rẻ hơn theo cách nào?" (engine room._note, 02/12)
  alt_title?: string;  // the list's own title ("Ly giữ nhiệt · 60.000đ – 120.000đ"): a search by kind, not "rẻ hơn"
  outside_budget?: boolean;  // nothing fitted the budget: these are the nearest, outside it
  buy?: Buy;  // "Chốt mua": the ready-to-buy card (engine room._handle_buy, 03/12)
};
type PayOption = { key: string; label: string; line: string; pay_now: number; bnpl: number; wallet: string };
type Buy = {
  query: string; name: string; seller: string; price: number; url?: string | null; price_is_reference?: boolean;
  options: PayOption[]; chosen: number; todo: string[]; category?: string | null; envelope?: string | null;
};
/** What the user marked bought ("Đã mua · trừ vào ví"): kept in this browser per profile, sent with each question. */
type Purchase = { key: string; name: string; price: number; pay_now: number; bnpl: number; category?: string | null; envelope?: string | null };
type Persona = {
  name: string; income: number; payday: number;
  balance: number; safe_to_spend?: number;
  goal: { name: string; target: number; saved: number; monthly: number };
  note: string; default_strategy?: StrategyId; envelopes?: Record<string, EnvelopeItem>;
  bills?: { name: string; amount: number; due_day: number }[]; bnpl_due?: number; wants_spent?: number;
};
/** "Ví của tôi": the user's own numbers. Lives in this browser only; sent with each chat turn while persona is "custom". */
type WalletForm = {
  name: string; income: number; payday: number; balance: number;
  bills: { name: string; amount: number; due_day: number }[]; bnpl_due: number;
  goal: { name: string; target: number; saved: number; monthly: number };
  wants_spent: number; envelopes?: Record<string, EnvelopeItem>; default_strategy: StrategyId;
};
type Listing = { name: string; label: string; price: number; seller: string; url?: string | null; kept: boolean; why: string };
// label: the listing's name made short by the engine (shop.display_name); query: what a click asks the bot for
type Alternative = { query: string; name: string; label?: string; brand?: string; seller: string; price: number; url?: string; official?: boolean; price_is_reference?: boolean };
// engine about.py: grouped so the page reads in two layers (summary on show, details folded; Khoa 02/12)
type AboutGroup = { title: string; items: string[] };
type About = {
  product: string; why_use: string[];
  data: { groups: AboutGroup[] };
  rules: { step: string; items: string[] }[];
  verdicts: { verdict: string; meaning: string }[];
  limits: string[];
  ai: { model: string; on: boolean; points: string[] };
  privacy: { sent: { to: string; what: string; why: string }[]; nothing_sent: string | null; stored: string[]; advice: string };
};
type StrategyId = "80_20" | "50_30_20" | "envelopes";

const AGENTS: Record<AgentId, { name: string; tag: string; role: string; tone: string; soft: string; Icon: () => ReactNode }> = {
  advisor: { name: "Mua sắm", tag: "@muasam", role: "Tìm giá, lọc review, chọn nơi mua", tone: "text-advisor", soft: "bg-advisor-soft", Icon: BagIcon },
  finance: { name: "Tài chính", tag: "@taichinh", role: "Kiểm món này với ví của bạn", tone: "text-finance", soft: "bg-finance-soft", Icon: WalletIcon },
};
const AGENT_IDS = Object.keys(AGENTS) as AgentId[];
const TAGS = new Set(AGENT_IDS.map((a) => AGENTS[a].tag));
const STRATEGIES: { id: StrategyId; label: string; desc: string }[] = [
  {id: "80_20", label: "Ưu tiên giữ tiết kiệm", desc: "Chỉ cần đủ tiền sống tới lương & phần để dành, còn lại tiêu thoáng.",},
  {id: "50_30_20", label: "Cân đối chi tiêu tháng", desc: "Giữ tổng chi cho sở thích, mua sắm trong ngưỡng 30% thu nhập.",},
  {id: "envelopes",label: "Khóa hạn mức từng nhóm",desc: "Mỗi nhóm chi tiêu có trần riêng, hết nhóm nào dừng nhóm đó.",},
];
// verdicts as status pills on a clean card header (03/12, Linear-like): the wait/good/bad tokens follow light and dark
// header: a faint wash of the status colour; pill: a lit dot, text one step brighter on dark (03/12)
type Tone = { pill: string; dot: string; head: string };
const PILL: Record<"wait" | "good" | "bad" | "none", Tone> = {
  wait: { pill: "border-wait/25 bg-wait/15 text-wait dark:text-amber-300", dot: "bg-wait dark:bg-amber-400",
    head: "bg-gradient-to-r from-wait/12 via-wait/5 to-transparent" },
  good: { pill: "border-good/25 bg-good/15 text-good dark:text-emerald-300", dot: "bg-good dark:bg-emerald-400",
    head: "bg-gradient-to-r from-good/12 via-good/5 to-transparent" },
  bad: { pill: "border-bad/25 bg-bad/15 text-bad dark:text-rose-300", dot: "bg-bad dark:bg-rose-400",
    head: "bg-gradient-to-r from-bad/12 via-bad/5 to-transparent" },
  none: { pill: "border-rule bg-paper-2 text-ink-2", dot: "bg-ink-3", head: "" },
};
const VERDICT_PILL: Record<string, Tone> = {
  MUA_NGAY: PILL.good, MUA_DUOC: PILL.good, MUA_CHO_KHAC: PILL.bad, KHONG_MUA: PILL.bad,
  CAN_KIEM_THEM: PILL.wait, CHO_DEN_LUONG: PILL.wait, CHO: PILL.wait, CAN_NHAC: PILL.wait, NEN_CHO: PILL.wait,
  CHUA_DU_DU_LIEU: PILL.none,
};
const CHECK_VI: Record<string, string> = {
  safe_to_spend: "Tiền rảnh đến ngày lương", wants_budget: "Quỹ hưởng thụ tháng này", goal_delay: "Mục tiêu tiết kiệm bị lùi",
  bnpl_cost: "Chi phí trả sau / trả góp", impulse: "Dấu hiệu mua bốc đồng",
};
// the same checks, named short for "cũng chưa đạt: ..." under the wallet verdict (02/12: "(và 3 điều khác)" said nothing)
const CHECK_SHORT: Record<string, string> = {
  safe_to_spend: "tiền rảnh", wants_budget: "hạn mức chi tiêu", goal_delay: "mục tiêu tiết kiệm", bnpl_cost: "phí trả sau",
  impulse: "nên chờ nguội",
};
const ENVELOPE_LABELS: Record<string, string> = {
  tech: "Đồ công nghệ",
  lifestyle: "Thời trang & làm đẹp",
  home_essential: "Gia dụng & thiết yếu",
};
const vnd = (x: number) => x.toLocaleString("vi-VN") + "đ";
// "Nhân viên mới đi làm (TP.HCM)" -> "Nhân viên mới đi làm": the city cut the name short in the rail (03/12).
// "≈", not "~": in this font "~658.000đ" read as a minus
const shortName = (name: string) => name.replace(/\s*\([^)]*\)\s*$/, "");
const star = (x?: number | null) => (x == null ? "?" : x.toFixed(1).replace(".", ",")) + "★";
const LEGACY_STORAGE_KEY = "momo_agent_chat_v1";
const THREADS_STORAGE_KEY = "momo_agent_threads_v1";
const USER_STORAGE_KEY = "momo_agent_user_v1";
const PERSONA_STORAGE_KEY = "momo_agent_persona_v1";
const WALLET_STORAGE_KEY = "momo_agent_wallet_v1";
// envelope limits set with the sliders, per profile: {persona: {group: limit}}; sent with each question (02/12)
const LIMITS_STORAGE_KEY = "momo_agent_limits_v1";
type Limits = Record<string, Record<string, number>>;

function loadLimits(): Limits {
  try {
    const v = JSON.parse(localStorage.getItem(LIMITS_STORAGE_KEY) || "{}");
    return v && typeof v === "object" ? v : {};
  } catch {
    return {};
  }
}
const PURCHASES_STORAGE_KEY = "momo_agent_purchases_v1";
const RAIL_STORAGE_KEY = "momo_agent_rail_v1";  // "closed" when the desktop rail is folded (03/12); open by default
const railListeners = new Set<() => void>();
function subscribeRail(fn: () => void) {
  railListeners.add(fn);
  window.addEventListener("storage", fn);  // another tab folded it
  return () => { railListeners.delete(fn); window.removeEventListener("storage", fn); };
}
function readRail(): boolean {
  try { return localStorage.getItem(RAIL_STORAGE_KEY) !== "closed"; } catch { return true; }
}
function toggleRail(open: boolean) {
  try { localStorage.setItem(RAIL_STORAGE_KEY, open ? "open" : "closed"); } catch { /* storage blocked: stays as it is */ }
  railListeners.forEach((fn) => fn());
}
type Purchases = Record<string, Purchase[]>;
function loadPurchases(): Purchases {
  try {
    const v = JSON.parse(localStorage.getItem(PURCHASES_STORAGE_KEY) || "{}");
    return v && typeof v === "object" ? v : {};
  } catch {
    return {};
  }
}
const buyKey = (b: Buy) => `${b.query}|${b.seller}|${b.price}`;
/** The wallet after the purchases, as engine finance.with_purchases computes it: paid today leaves the balance (and
 * the free money), a pay-later month due before payday lowers the free money, the price fills its envelope. */
function withPurchases(p: Persona, list: Purchase[] | undefined): Persona {
  if (!list?.length) return p;
  const today = list.reduce((s, b) => s + b.pay_now, 0);
  const due = list.reduce((s, b) => s + b.bnpl, 0);
  const envelopes = p.envelopes && Object.fromEntries(Object.entries(p.envelopes).map(([k, e]) =>
    [k, { ...e, spent: e.spent + list.filter((b) => b.envelope === k).reduce((s, b) => s + b.price, 0) }])) as Record<string, EnvelopeItem>;
  return { ...p, balance: p.balance - today, safe_to_spend: (p.safe_to_spend ?? 0) - today - due, envelopes };
}
const WALLET_UNSUPPORTED = "Máy chủ chưa hỗ trợ Ví của tôi, thử lại sau.";

function loadWallet(): WalletForm | null {
  try {
    const raw = localStorage.getItem(WALLET_STORAGE_KEY);
    const w = raw ? (JSON.parse(raw) as WalletForm) : null;
    return w && typeof w.income === "number" && w.goal ? w : null;
  } catch {
    return null;
  }
}

/** The chosen profile outlives the chat thread: a reload before the first message must keep it. */
function rememberPersona(key: string) {
  try { localStorage.setItem(PERSONA_STORAGE_KEY, key); } catch { /* storage blocked */ }
}

/** A thread saved on "Ví của tôi" only makes sense while the wallet exists; otherwise use a sample profile. */
function usablePersona(key: string, hasWallet: boolean): string {
  return key === "custom" && !hasWallet ? "nhanvien" : key;
}

/** The server computes the wallet view (safe-to-spend etc.); null when it is unreachable or rejects the numbers. */
async function previewWallet(w: WalletForm): Promise<{ status: number; persona?: Persona }> {
  try {
    const r = await fetch("/api/wallet/preview", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(w) });
    return r.ok ? { status: r.status, persona: (await r.json()) as Persona } : { status: r.status };
  } catch {
    return { status: 0 };
  }
}
const MAX_THREADS = 20;

function newSessionId() {
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, "0")).join("");
}

let userIdCache = "";
/** This browser's id, kept in localStorage: it separates watchlists between people trying the demo. Not a login. */
function userId(): string {
  if (userIdCache) return userIdCache;
  try {
    userIdCache = localStorage.getItem(USER_STORAGE_KEY) || "";
    if (!userIdCache) {
      userIdCache = newSessionId();
      localStorage.setItem(USER_STORAGE_KEY, userIdCache);
    }
  } catch {
    userIdCache ||= newSessionId(); // storage blocked (private mode): one id for this page load
  }
  return userIdCache;
}

function deriveThreadTitle(threadMsgs: Msg[]): string {
  const cardMsg = threadMsgs.find((m) => m.card?.query);
  if (cardMsg?.card?.query) return cardMsg.card.query;
  const userMsg = threadMsgs.find((m) => m.agent === "user");
  return userMsg?.text.trim().slice(0, 42) || "Cuộc trò chuyện mới";
}

function mergeThread(
  prev: Thread[],
  id: string,
  nextMsgs: Msg[],
  nextPersona: string,
  nextStrategy: StrategyId,
): Thread[] {
  if (!id || nextMsgs.length === 0) return prev;
  const bounded = nextMsgs.slice(-40);
  const updated: Thread = {
    id,
    title: deriveThreadTitle(bounded),
    msgs: bounded,
    persona: nextPersona,
    strategy: nextStrategy,
    updatedAt: Date.now(),
  };
  return [updated, ...prev.filter((t) => t.id !== id)].slice(0, MAX_THREADS);
}

export default function Home() {
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [threads, setThreads] = useState<Thread[]>([]);
  const [activeThreadId, setActiveThreadId] = useState("");
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  // until the engine names who answers (its first progress line), say only that the question is being read (01/12)
  const [busyLabel, setBusyLabel] = useState("Đang đọc câu hỏi");
  const [busyAgents, setBusyAgents] = useState<AgentId[]>(AGENT_IDS);
  const [personas, setPersonas] = useState<Record<string, Persona>>({});
  const [persona, setPersona] = useState("nhanvien");
  const [ai, setAi] = useState<{ model: string; enabled: boolean } | null>(null);
  const [menu, setMenu] = useState<{ query: string; index: number } | null>(null);
  const [strategy, setStrategy] = useState<StrategyId>("80_20");
  const [showWalletModal, setShowWalletModal] = useState(false);
  const [wallet, setWallet] = useState<WalletForm | null>(null);
  const [limits, setLimits] = useState<Limits>(loadLimits);
  const [purchases, setPurchases] = useState<Purchases>(loadPurchases);
  // desktop only: the rail folds to give the chat the width. The server renders it open; the browser's choice follows
  const railOpen = useSyncExternalStore(subscribeRail, readRail, () => true);
  const setPurchasesFor = (key: string, next: Purchase[]) => {
    setPurchases((prev) => {
      const all = { ...prev, [key]: next };
      if (next.length === 0) delete all[key];
      try { localStorage.setItem(PURCHASES_STORAGE_KEY, JSON.stringify(all)); } catch { /* storage blocked */ }
      return all;
    });
  };
  // every wallet on screen (rail, header, modal, first screen) shows what is left after the marked purchases
  const shown = useMemo(() => Object.fromEntries(Object.entries(personas).map(([k, v]) => [k, withPurchases(v, purchases[k])])), [personas, purchases]);  // read only once the wallet modal opens or a question goes out
  const setLimitsFor = (key: string, next: Record<string, number>) => {
    setLimits((prev) => {
      const all = { ...prev, [key]: next };
      if (Object.keys(next).length === 0) delete all[key];
      try { localStorage.setItem(LIMITS_STORAGE_KEY, JSON.stringify(all)); } catch { /* storage blocked */ }
      return all;
    });
  };
  const [showCustomWallet, setShowCustomWallet] = useState(false);
  const [showThreadsModal, setShowThreadsModal] = useState(false);
  const [about, setAbout] = useState<About | null>(null);
  const [showAbout, setShowAbout] = useState(false);

  function openAbout() {
    setShowAbout(true);
    fetch("/api/about").then((r) => r.json()).then(setAbout).catch(() => {});
  }
  const [isCustomRule, setIsCustomRule] = useState(false);
  const [watchlist, setWatchlist] = useState<WatchlistItem[]>([]);
  const [showWatchlist, setShowWatchlist] = useState(false);
  const [railWatchOpen, setRailWatchOpen] = useState(true);  // the rail has room: the list shows unless folded

  const session = useRef("");
  const hydrated = useRef(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const end = useRef<HTMLDivElement>(null);

  function upsertThread(id: string, nextMsgs: Msg[], nextPersona: string, nextStrategy: StrategyId) {
    if (!id || nextMsgs.length === 0) return;
    setThreads((prev) => mergeThread(prev, id, nextMsgs, nextPersona, nextStrategy));
  }

  async function refreshWatchlist(targetPersona: string) {
    try {
      const r = await fetch(`/api/watchlist?persona=${encodeURIComponent(targetPersona)}&user_id=${userId()}`);
      if (!r.ok) return;
      const data: { items: WatchlistItem[] } = await r.json();
      setWatchlist(data.items ?? []);
    } catch {
      // keep existing watchlist on transient failure
    }
  }

  useEffect(() => {
    // [01]: Hydrate multi-thread chat history (migrating legacy single-session storage if present)
    let savedPersona = "nhanvien";
    let personaFromThread = false;
    let savedStrategy: StrategyId | null = null;
    let savedMsgs: Msg[] | null = null;
    let savedThreads: Thread[] = [];
    let initialId = "";
    try {
      const threadsRaw = localStorage.getItem(THREADS_STORAGE_KEY);
      if (threadsRaw) {
        const parsed = JSON.parse(threadsRaw) as { activeId?: string; threads?: Thread[] };
        if (Array.isArray(parsed.threads)) savedThreads = parsed.threads.slice(0, MAX_THREADS);
        const match = savedThreads.find((t) => t.id === parsed.activeId);
        if (match) {
          initialId = match.id;
          savedMsgs = match.msgs.slice(-40);
          savedPersona = match.persona;
          personaFromThread = true;
          savedStrategy = match.strategy;
        } else {
          initialId = parsed.activeId || newSessionId();
        }
      } else {
        const legacyRaw = localStorage.getItem(LEGACY_STORAGE_KEY);
        if (legacyRaw) {
          const parsed = JSON.parse(legacyRaw) as {
            sessionId?: string;
            msgs?: Msg[];
            persona?: string;
            strategy?: StrategyId;
          };
          initialId = parsed.sessionId || newSessionId();
          if (parsed.persona) { savedPersona = parsed.persona; personaFromThread = true; }
          if (parsed.strategy) savedStrategy = parsed.strategy;
          if (Array.isArray(parsed.msgs) && parsed.msgs.length > 0) {
            savedMsgs = parsed.msgs.slice(-40);
            savedThreads = [
              {
                id: initialId,
                title: deriveThreadTitle(savedMsgs),
                msgs: savedMsgs,
                persona: savedPersona,
                strategy: savedStrategy ?? "80_20",
                updatedAt: Date.now(),
              },
            ];
          }
        } else {
          initialId = newSessionId();
        }
      }
    } catch {
      initialId = newSessionId();
    }
    if (!personaFromThread) {
      try { savedPersona = localStorage.getItem(PERSONA_STORAGE_KEY) || savedPersona; } catch { /* storage blocked */ }
    }
    const storedWallet = loadWallet();
    savedPersona = usablePersona(savedPersona, !!storedWallet); // before any fetch or send
    session.current = initialId;
    hydrated.current = true;

    Promise.resolve().then(() => {
      setActiveThreadId(initialId);
      if (savedThreads.length > 0) setThreads(savedThreads);
      if (savedMsgs) setMsgs(savedMsgs);
      if (savedPersona !== "nhanvien") setPersona(savedPersona);
      if (savedStrategy) setStrategy(savedStrategy);
    });

    fetch("/api/health").then((r) => r.json()).then((h) => setAi(h.llm)).catch(() => {});
    fetch("/api/personas").then((r) => r.json()).then(async (data: Record<string, Persona>) => {
      setPersonas(data);
      let custom: Persona | undefined;
      if (storedWallet) {
        custom = (await previewWallet(storedWallet)).persona;
        if (custom) {
          setWallet(storedWallet);
          data = { ...data, custom };
          setPersonas(data);
        }
      }
      if (savedPersona === "custom" && !custom) {
        // saved on "Ví của tôi" but the wallet is gone (cleared storage) or the server is not ready: back to a sample profile
        savedPersona = "nhanvien";
        setPersona("nhanvien");
      }
      const profileDefault = data[savedPersona]?.default_strategy;
      if (savedStrategy && profileDefault) {
        setIsCustomRule(savedStrategy !== profileDefault);
      } else if (profileDefault) {
        setStrategy(profileDefault);
      }
    }).catch(() => {});
    fetch(`/api/watchlist?persona=${encodeURIComponent(savedPersona)}&user_id=${userId()}`)
      .then((r) => (r.ok ? r.json() : { items: [] }))
      .then((data: { items?: WatchlistItem[] }) => setWatchlist(data.items ?? []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!hydrated.current || !activeThreadId) return;
    try {
      localStorage.setItem(
        THREADS_STORAGE_KEY,
        JSON.stringify({ activeId: activeThreadId, threads: threads.slice(0, MAX_THREADS) }),
      );
    } catch {
      // ignore storage quota failures
    }
  }, [threads, activeThreadId]);

  useEffect(() => {
    end.current?.scrollIntoView({ behavior: "smooth", block: "end" }); // braces: newer Chrome returns a Promise, which React would call as cleanup
  }, [msgs, busy]);

  const options = useMemo(() => {
    if (!menu) return [];
    const q = menu.query.toLowerCase();
    return AGENT_IDS.filter((a) => AGENTS[a].tag.slice(1).startsWith(q) || AGENTS[a].name.toLowerCase().startsWith(q));
  }, [menu]);

  const quickChips = useMemo(() => {
    const products = new Set<string>();
    const priced = new Set<string>();  // products with a price: the only ones "So sánh" can compare
    for (const m of msgs) {
      if (m.card?.query) products.add(m.card.query);
      if (m.card?.query && m.card.best) priced.add(m.card.query);
    }
    if (products.size === 0) return [];
    const chips: string[] = [];
    // pay-later is offered only when @taichinh did not just say "Nên chờ": nudging a stretched wallet towards
    // borrowing is the opposite of its job
    const lastFinance = [...msgs].reverse().find((m) => m.finance)?.finance;
    if (lastFinance && lastFinance.verdict !== "NEN_CHO") chips.push("Trả sau 3 tháng");
    // no "cheaper" chip when this turn already listed cheaper models (a wallet check may come after the list), or when
    // the latest wallet panel carries its own "Tìm mẫu vừa ví hơn" button (02/12)
    const turn = msgs.slice(msgs.map((m) => m.agent).lastIndexOf("user") + 1);
    const listed = turn.some((m) => (m.alternatives?.length ?? 0) > 0);
    if (!listed && !(lastFinance && lastFinance.verdict !== "MUA_DUOC")) chips.push("Tìm mẫu rẻ hơn");
    if (priced.size >= 2) chips.push("So sánh các món vừa xem");
    // "Bỏ qua <hãng>" lives on each row of the alternatives box now: down here it named only the first row's brand,
    // far from the list ("Bỏ qua Xiaomi" under an iPhone question read as a bug, 02/12)
    return chips;
  }, [msgs]);

  async function send(text: string) {
    if (!text.trim() || busy) return;
    const threadId = session.current || newSessionId();
    session.current = threadId;
    if (!activeThreadId) setActiveThreadId(threadId);
    let snapshot: Msg[] = [...msgs, { agent: "user", text }];
    setMsgs(snapshot);
    upsertThread(threadId, snapshot, persona, strategy);
    setInput("");
    setMenu(null);
    setBusy(true);
    setBusyLabel("Đang đọc câu hỏi");
    setBusyAgents(AGENT_IDS);
    try {
      const sendWallet = wallet ?? loadWallet(); // state is set only after the preview resolves; storage is the source of truth
      const own = limits[persona];
      const bought = purchases[persona] ?? [];
      const payload = JSON.stringify({ session_id: threadId, message: text, persona, strategy, user_id: userId(), ...(persona === "custom" && sendWallet ? { wallet: sendWallet } : {}), ...(own && Object.keys(own).length > 0 ? { limits: own } : {}), ...(bought.length ? { purchases: bought.map(({ price, pay_now, bnpl, category }) => ({ price, pay_now, bnpl, category })) } : {}) });
      // [01]: Try NDJSON streaming endpoint first so multi-turn agent replies appear as they complete
      const streamRes = await fetch("/api/chat/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: payload,
      });

      if (streamRes.ok && streamRes.body) {
        const reader = streamRes.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        let received = 0;

        while (true) {
          const { value, done } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split("\n");
          buffer = lines.pop() ?? "";
          for (const line of lines) {
            const trimmed = line.trim();
            if (!trimmed) continue;
            let item: Msg & { progress?: string; agents?: AgentId[] };
            try {
              item = JSON.parse(trimmed);
            } catch {
              continue; // skip one corrupt line; keep the messages before and after it
            }
            if (item.progress) {  // a status line, not a chat message; the first one names the bots that answer
              setBusyLabel(item.progress);
              if (item.agents?.length) setBusyAgents(item.agents);
              continue;
            }
            received += 1;
            snapshot = [...snapshot, item];
            setMsgs(snapshot);
            upsertThread(threadId, snapshot, persona, strategy);
            if (received >= 2) setBusyLabel("Đang đối chiếu lựa chọn vừa ví hơn");
          }
        }
        if (buffer.trim()) {
          try {
            const item: Msg & { progress?: string } = JSON.parse(buffer.trim());
            if (!item.progress) {
              snapshot = [...snapshot, item];
              setMsgs(snapshot);
              upsertThread(threadId, snapshot, persona, strategy);
            }
          } catch {
            // trailing partial line: drop it, keep what already arrived
          }
        }
        return;
      }

      // [02]: Fall back to standard JSON /api/chat if streaming endpoint is not available
      const r = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: payload,
      });
      if (!r.ok) throw new Error(String(r.status));
      const data: { messages: Msg[] } = await r.json();
      snapshot = [...snapshot, ...data.messages];
      setMsgs(snapshot);
      upsertThread(threadId, snapshot, persona, strategy);
    } catch {
      snapshot = [...snapshot, { agent: "advisor", text: "Mình chưa kết nối được, bạn gửi lại sau vài giây nhé." }];
      setMsgs(snapshot);
      upsertThread(threadId, snapshot, persona, strategy);
    } finally {
      setBusy(false);
      refreshWatchlist(persona);
    }
  }

  async function saveToWatchlist(f: Finance) {
    if (!f.item_query) return;
    try {
      const r = await fetch("/api/watchlist", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          persona,
          user_id: userId(),
          payday: persona === "custom" ? wallet?.payday : undefined, // else the engine uses another profile's payday
          query: f.item_query,
          name: f.item_name ?? f.item_query,
          price: f.price,
          seller: f.seller ?? "",
          url: f.url ?? null,
          reason: f.actions?.[0] ?? f.verdict_vi,
          cooling_days: f.cooling_days ?? 0,
        }),
      });
      if (r.ok) {
        const data: { items: WatchlistItem[] } = await r.json();
        setWatchlist(data.items ?? []);
        setShowWatchlist(true);
      }
    } catch {
      // ignore transient error
    }
  }

  async function removeFromWatchlist(query: string) {
    try {
      const r = await fetch(
        `/api/watchlist?persona=${encodeURIComponent(persona)}&query=${encodeURIComponent(query)}&user_id=${userId()}`,
        { method: "DELETE" },
      );
      if (r.ok) {
        const data: { items: WatchlistItem[] } = await r.json();
        setWatchlist(data.items ?? []);
      }
    } catch {
      // ignore transient error
    }
  }

  // "Đặt lại" for demos (03/12): back to the first-visit wallet. Two taps, as for any delete
  const [resetArmed, setResetArmed] = useState(false);
  function armReset() {
    setResetArmed(true);
    setTimeout(() => setResetArmed(false), 4000);
  }
  async function resetDemo() {
    setResetArmed(false);
    // this browser first, so the wallet is back at once; then the server-side watchlist, profile by profile
    for (const key of [WALLET_STORAGE_KEY, LIMITS_STORAGE_KEY, PURCHASES_STORAGE_KEY]) {
      try { localStorage.removeItem(key); } catch { /* storage blocked: nothing kept anyway */ }
    }
    setWallet(null);
    setLimits({});
    setPurchases({});
    setPersonas((prev) => { const rest = { ...prev }; delete rest.custom; return rest; });
    selectPersona("nhanvien");
    setWatchlist([]);
    for (const k of Object.keys(personas)) {
      try {
        const r = await fetch(`/api/watchlist?persona=${encodeURIComponent(k)}&user_id=${userId()}`);
        const items: WatchlistItem[] = r.ok ? ((await r.json()).items ?? []) : [];
        await Promise.all(items.map((it) => fetch(
          `/api/watchlist?persona=${encodeURIComponent(k)}&query=${encodeURIComponent(it.query)}&user_id=${userId()}`, { method: "DELETE" })));
      } catch { /* the next tap tries again */ }
    }
    refreshWatchlist("nhanvien");  // selectPersona read the list before the deletes landed
  }

  function startNewChat() {
    if (busy) return;
    if (msgs.length === 0) {
      inputRef.current?.focus();
      setShowThreadsModal(false);
      return;
    }
    const nextId = newSessionId();
    session.current = nextId;
    setActiveThreadId(nextId);
    setMsgs([]);
    setShowThreadsModal(false);
    inputRef.current?.focus();
  }

  function selectThread(t: Thread) {
    if (busy) return;
    session.current = t.id;
    setActiveThreadId(t.id);
    setMsgs(t.msgs);
    const pk = usablePersona(t.persona, !!personas.custom && !!wallet);
    setPersona(pk);
    setStrategy(t.strategy);
    setIsCustomRule(t.strategy !== personas[pk]?.default_strategy);
    refreshWatchlist(pk);
    setShowThreadsModal(false);
  }

  function deleteThread(threadId: string) {
    if (busy) return;
    const remaining = threads.filter((t) => t.id !== threadId);
    setThreads(remaining);
    fetch("/api/session/reset", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: threadId }),
    }).catch(() => {});

    if (threadId === activeThreadId) {
      if (remaining.length > 0) {
        const next = remaining[0];
        session.current = next.id;
        setActiveThreadId(next.id);
        setMsgs(next.msgs);
        const pk = usablePersona(next.persona, !!personas.custom && !!wallet);
        setPersona(pk);
        setStrategy(next.strategy);
        setIsCustomRule(next.strategy !== personas[pk]?.default_strategy);
        refreshWatchlist(pk);
      } else {
        const nextId = newSessionId();
        session.current = nextId;
        setActiveThreadId(nextId);
        setMsgs([]);
      }
    }
  }

  function onType(value: string, caret: number) {
    setInput(value);
    const m = /(^|\s)@([\p{L}\w]*)$/u.exec(value.slice(0, caret));
    setMenu(m ? { query: m[2], index: 0 } : null);
  }

  function pick(agent: AgentId) {
    const el = inputRef.current;
    const caret = el?.selectionStart ?? input.length;
    const before = input.slice(0, caret).replace(/@[\p{L}\w]*$/u, "");
    const after = input.slice(caret);
    setInput(`${before}${AGENTS[agent].tag} ${after}`);
    setMenu(null);
    el?.focus();
    if (after) {
      // only move the caret when text follows it; at the end the browser already puts it right, and a late
      // setSelectionRange would yank it back while the user keeps typing
      const pos = (before + AGENTS[agent].tag + " ").length;
      requestAnimationFrame(() => el?.setSelectionRange(pos, pos));
    }
  }

  function mention(agent: AgentId) {
    const tag = AGENTS[agent].tag;
    setInput((v) => (v.includes(tag) ? v : `${tag} ${v}`));
    inputRef.current?.focus();
  }

  function selectPersona(personaKey: string) {
    rememberPersona(personaKey);
    setPersona(personaKey);
    setIsCustomRule(false);
    const nextDefault = personas[personaKey]?.default_strategy;
    const nextStrategy = nextDefault ?? strategy;
    if (nextDefault) {
      setStrategy(nextDefault);
    }
    upsertThread(session.current, msgs, personaKey, nextStrategy);
    refreshWatchlist(personaKey);
  }
  
  /** "Ví của tôi" becomes the active profile: from the full form or the quick chips on the first screen. */
  function applyWallet(w: WalletForm, view: Persona) {
    try { localStorage.setItem(WALLET_STORAGE_KEY, JSON.stringify(w)); } catch { /* storage blocked: kept for this page load only */ }
    setWallet(w);
    setLimitsFor("custom", {}); // the form's own limits win over older slider values
    // selectPersona reads `personas` from this render, so give it the new view directly
    setPersonas((prev) => ({ ...prev, custom: view }));
    setPersona("custom");
    rememberPersona("custom");
    setIsCustomRule(false);
    setStrategy(w.default_strategy);
    upsertThread(session.current, msgs, "custom", w.default_strategy);
    refreshWatchlist("custom");
  }

  function selectRule(nextStrategy: StrategyId) {
    setStrategy(nextStrategy);
    setIsCustomRule(nextStrategy !== personas[persona]?.default_strategy);
    upsertThread(session.current, msgs, persona, nextStrategy);
  }
  const p = shown[persona];

  return (
    // App shell is exactly one screen tall: only the message list scrolls, the rail and composer stay put.
    <div className={`grid h-dvh grid-rows-[auto_minmax(0,1fr)] overflow-hidden transition-all duration-200 md:grid-rows-1 ${railOpen ? "md:grid-cols-[19rem_minmax(0,1fr)]" : "md:grid-cols-[0rem_minmax(0,1fr)]"}`}>
      {/* Rail: who you are + who's in the room. Phones keep it on top as before; desktop can fold it (03/12) */}
      <aside className={`max-h-[65dvh] overflow-y-auto overscroll-contain border-b border-rule bg-paper-2 md:flex md:h-dvh md:max-h-none md:flex-col md:overflow-hidden md:border-b-0 md:border-r ${railOpen ? "" : "md:invisible md:border-r-0"}`}>
        <div className="flex flex-col gap-6 p-4 md:min-h-0 md:flex-1 md:overflow-y-auto md:overscroll-contain md:p-5">
          <div className="flex items-center gap-2.5">
            <Mark />
            <div className="min-w-0 flex-1">
              <p className="text-[1.05rem] font-semibold tracking-tight">Veribuy</p>
              <p className="truncate text-xs text-ink-3">Kiểm kỹ trước khi mua</p>
            </div>
            <button type="button" onClick={() => toggleRail(false)} aria-label="Thu gọn thanh bên" title="Thu gọn thanh bên"
              className="hidden h-8 w-8 shrink-0 items-center justify-center rounded-[8px] text-ink-3 transition-colors duration-150 hover:bg-paper-3 hover:text-ink md:flex">
              <PanelCloseIcon />
            </button>
            <div className="flex shrink-0 items-center gap-1.5 md:hidden">
              {threads.length > 0 && (
                <button
                  type="button"
                  onClick={() => setShowThreadsModal(true)}
                  className="rounded-full border border-rule bg-surface px-2.5 py-1.5 text-xs font-medium text-ink-2"
                >
                  Lịch sử ({threads.length})
                </button>
              )}
              <button
                type="button"
                onClick={() => setShowWalletModal(true)}
                aria-label="Mở ví mô phỏng"
                className="flex items-center gap-1.5 rounded-full border border-rule bg-surface px-3 py-1.5 text-xs font-medium"
              >
                <span className="text-finance"><WalletIcon /></span>
                <span className="tnum">{p ? vnd(p.balance) : "Ví"}</span>
              </button>
            </div>
          </div>

          <section aria-labelledby="wallet" className="hidden flex-col gap-2.5 md:flex">
            <h2 id="wallet" className="text-xs font-medium text-ink-3">Ví của bạn · bấm để đổi</h2>
            {p && (
              <button
                type="button"
                onClick={() => setShowWalletModal(true)}
                className="group relative block w-full pt-1 text-left focus-visible:rounded-[18px]"
              >
                {/* [01]: Bank card peeking out of the wallet pocket; lifts slightly on hover */}
                <span className="relative z-0 mx-3.5 -mb-2 flex items-center justify-between rounded-t-[10px] border border-[#b8926a]/70 bg-gradient-to-r from-[#d6b991] to-[#bf9b70] px-3 py-1 text-[11px] font-semibold tracking-wide text-[#3a2416] shadow-sm transition-transform duration-200 group-hover:-translate-y-0.5">
                  <span className="flex items-center gap-1.5">
                    <span className="inline-block h-2.5 w-3.5 rounded-[2px] bg-gradient-to-br from-[#e2b462] to-[#b88635]" aria-hidden />
                    THẺ VÍ
                  </span>
                  <span className="opacity-75">ĐỔI HỒ SƠ</span>
                </span>

                {/* [02]: Stitched bifold leather wallet body with right-side snap clasp */}
                <span className="relative z-10 block rounded-[18px] rounded-tl-[12px] border border-[#7c5338] bg-gradient-to-br from-[#613f2b] via-[#4b2f1f] to-[#372014] p-1.5 shadow-[0_10px_24px_-10px_rgba(0,0,0,0.55)] transition-transform duration-150 group-hover:brightness-105">
                  <span className="block rounded-[13px] border border-dashed border-[#e2be98]/35 px-3 py-2.5 pr-9">
                    <span className="block truncate text-sm font-semibold text-[#fbf5ee]">{shortName(p.name)}</span>
                    <span className="tnum mt-1 block text-xs text-[#e8d5c2]">
                      <span className="font-semibold text-white">{vnd(p.balance)}</span>
                      {p.safe_to_spend !== undefined && (
                        <span className={p.safe_to_spend > 0 ? " font-medium text-[#86efac]" : " font-medium text-[#fcd34d]"}>
                          {" · "}rảnh ≈ {vnd(Math.max(0, p.safe_to_spend))}
                        </span>
                      )}
                    </span>
                    <span className="mt-1 block truncate text-[11px] text-[#dec4aa]/80">
                      {STRATEGIES.find((s) => s.id === strategy)?.label}
                      {isCustomRule ? " · Tùy chỉnh" : ""}
                    </span>
                  </span>

                  {/* [03]: Wallet snap clasp strap with brass button */}
                  <span
                    aria-hidden
                    className="absolute right-0 top-1/2 flex -translate-y-1/2 items-center rounded-l-full border border-r-0 border-[#8f6245] bg-gradient-to-b from-[#553624] to-[#3c2417] py-2 pl-2.5 pr-2 shadow-md"
                  >
                    <span className="h-3 w-3 rounded-full bg-gradient-to-br from-[#f6d9a2] to-[#b27f37] shadow-inner ring-1 ring-[#2a170e]/70" />
                  </span>
                </span>
              </button>
            )}
          </section>

          <section aria-labelledby="threads-heading" className="hidden flex-col gap-2 md:flex">
            <div className="flex items-center justify-between gap-2">
              <h2 id="threads-heading" className="text-xs font-medium text-ink-3">
                Cuộc trò chuyện{threads.length > 0 ? ` (${threads.length})` : ""}
              </h2>
              <button
                type="button"
                disabled={busy}
                onClick={startNewChat}
                className="rounded-full border border-rule bg-surface px-2.5 py-0.5 text-[11px] font-medium text-ink transition-colors duration-150 hover:bg-paper disabled:opacity-40"
              >
                + Mới
              </button>
            </div>
            <ThreadList
              threads={threads}
              activeId={activeThreadId}
              busy={busy}
              onSelect={selectThread}
              onDelete={deleteThread}
            />
          </section>

          {/* always shown, even empty: the rail's lower half was blank and nobody found the feature (02/12) */}
          <section aria-labelledby="watch-heading" className="hidden flex-col gap-2 md:flex">
            <h2 id="watch-heading" className="text-xs font-medium text-ink-3">Chờ nguội · món để quyết sau</h2>
            <WatchlistPanel
              items={watchlist}
              open={railWatchOpen}
              onToggle={() => setRailWatchOpen((prev) => !prev)}
              busy={busy}
              onPick={send}
              onRemove={removeFromWatchlist}
              emptyHint
            />
          </section>
        </div>

        {/* pinned under the scrolling middle (03/12): Minh bạch left the chat header; a demo reset sits under it */}
        <footer className="mt-auto hidden shrink-0 flex-col gap-1.5 border-t border-rule px-5 py-3 md:flex">
          <button type="button" onClick={openAbout}
            className="-mx-2 flex items-center gap-2 rounded-[8px] px-2 py-1.5 text-left text-sm font-medium text-ink-2 transition-colors duration-150 hover:bg-paper-3 hover:text-ink">
            <span className="text-ink-3" aria-hidden><ShieldCheckIcon /></span>Minh bạch & Dữ liệu
          </button>
          <p className="flex items-center gap-1.5 text-[11px] text-ink-3">
            Dữ liệu mô phỏng ·
            <button type="button" disabled={busy} onClick={() => (resetArmed ? resetDemo() : armReset())}
              className={`underline decoration-rule underline-offset-4 transition-colors duration-150 hover:text-ink disabled:opacity-40 ${resetArmed ? "font-medium text-bad" : ""}`}>
              {resetArmed ? "Bấm lần nữa để đặt lại" : "Đặt lại"}
            </button>
          </p>
        </footer>
      </aside>

      {/* Conversation */}
      <main className="flex min-h-0 min-w-0 flex-col">
        <header className="flex items-center gap-3 border-b border-rule px-4 py-3 md:px-6">
          {!railOpen && (
            <button type="button" onClick={() => toggleRail(true)} aria-label="Mở thanh bên" title="Mở thanh bên"
              className="-ml-2 hidden h-8 w-8 shrink-0 items-center justify-center rounded-[8px] text-ink-3 transition-colors duration-150 hover:bg-paper-2 hover:text-ink md:flex">
              <PanelOpenIcon />
            </button>
          )}
          <div className="flex -space-x-1.5">{AGENT_IDS.map((a) => <Avatar key={a} agent={a} size="sm" ring />)}</div>
          <p className="min-w-0 truncate text-sm font-medium">Bàn mua sắm <span className="font-normal text-ink-3">· 2 trợ lý + bạn</span></p>
          <div className="ml-auto flex shrink-0 items-center gap-3">
            <AuthButton />
            {/* the rail's wallet, while the rail is folded: free money at a glance, a tap opens the wallet */}
            {!railOpen && p && (
              <button type="button" onClick={() => setShowWalletModal(true)} aria-label="Mở ví của bạn"
                className="hidden items-center gap-1.5 rounded-full border border-rule px-2.5 py-1 text-xs text-ink-2 transition-colors duration-150 hover:bg-paper-2 hover:text-ink md:flex">
                <span className="text-finance" aria-hidden><WalletIcon /></span>
                <span className="tnum">{(p.safe_to_spend ?? 0) > 0 ? `Ví: rảnh ≈ ${shortVnd(p.safe_to_spend ?? 0)}` : "Ví: hết tiền rảnh"}</span>
              </button>
            )}
            <button
              type="button"
              onClick={openAbout}
              className={`rounded-full border border-rule px-2.5 py-1 text-xs text-ink-2 transition-colors duration-150 hover:bg-paper-2 hover:text-ink ${railOpen ? "md:hidden" : ""}`}
            >
              Minh bạch
            </button>
            {msgs.length > 0 && (
              <button
                type="button"
                disabled={busy}
                onClick={startNewChat}
                className="rounded-full border border-rule px-2.5 py-1 text-xs text-ink-2 transition-colors duration-150 hover:bg-paper-2 hover:text-ink disabled:opacity-40"
              >
                + Cuộc mới
              </button>
            )}
            <span className="flex items-center gap-1.5 text-xs text-ink-3" title="Quyết định luôn do luật tính; AI chỉ hiểu câu hỏi và viết lời">
              {ai && <span className={`h-1.5 w-1.5 rounded-full ${ai.enabled ? "bg-good" : "bg-ink-3"}`} />}
              <span className="hidden sm:inline">{ai ? (ai.enabled ? modelName(ai.model) : "AI tắt · trả lời theo mẫu") : ""}</span>
            </span>
          </div>
        </header>

        <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain" aria-live="polite">
          <div className="mx-auto flex max-w-3xl flex-col gap-7 px-4 py-6 md:gap-8 md:px-6">
            {msgs.length === 0 && (
              <Empty personas={shown} persona={persona} onPersona={selectPersona} onWallet={applyWallet}
                onMoreWallet={() => setShowCustomWallet(true)} onPick={send} disabled={busy} />
            )}
            {msgs.map((m, i) => (
              <Message
                key={i}
                m={m}
                onPick={send}
                onSaveWatchlist={saveToWatchlist}
                watchlistQueries={watchlist.map((w) => w.query)}
                disabled={busy}
                bought={purchases[persona] ?? []}
                onBought={(b, opt) => {
                  setPurchasesFor(persona, [...(purchases[persona] ?? []).filter((x) => x.key !== buyKey(b)),
                    { key: buyKey(b), name: b.name, price: b.price, pay_now: opt.pay_now, bnpl: opt.bnpl, category: b.category, envelope: b.envelope }]);
                  if (watchlist.some((w) => w.query === b.query)) removeFromWatchlist(b.query);  // bought: no longer waiting
                }}
                onUndoBought={(b) => setPurchasesFor(persona, (purchases[persona] ?? []).filter((x) => x.key !== buyKey(b)))}
              />
            ))}
            {busy && (
              <div className="flex items-center gap-2 text-sm text-ink-3">
                <div className="flex -space-x-1.5">{busyAgents.map((a) => <Avatar key={a} agent={a} size="sm" ring />)}</div>
                <span>{busyLabel}</span><span className="dot-wave" aria-hidden><span>.</span><span>.</span><span>.</span></span>
              </div>
            )}
            <div ref={end} />
          </div>
        </div>

        <form onSubmit={(e) => { e.preventDefault(); if (!menu || options.length === 0) send(input); }} className="border-t border-rule bg-paper px-4 pb-4 pt-3 md:px-6">
          <div className="mx-auto max-w-3xl">
            <div className="mb-2 flex items-center gap-1.5 overflow-x-auto text-xs text-ink-3">
              <span className="shrink-0">Hỏi riêng</span>
              {AGENT_IDS.map((a) => (
                <button type="button" key={a} onClick={() => mention(a)}
                  className={`shrink-0 whitespace-nowrap rounded-full px-2.5 py-1 font-medium transition-[filter] duration-150 hover:brightness-95 ${AGENTS[a].soft} ${AGENTS[a].tone}`}>
                  {AGENTS[a].tag}
                </button>
              ))}
              {quickChips.length > 0 && (
                <span className="ml-1 flex items-center gap-1.5 border-l border-rule pl-2">
                  {quickChips.map((chip) => (
                    <button
                      type="button"
                      key={chip}
                      disabled={busy}
                      onClick={() => send(chip)}
                      className="shrink-0 whitespace-nowrap rounded-full border border-rule bg-surface px-2.5 py-1 text-ink-2 transition-colors duration-150 hover:bg-paper-2 hover:text-ink disabled:opacity-40"
                    >
                      {chip}
                    </button>
                  ))}
                </span>
              )}
            </div>
            <div className="relative">
              {menu && options.length > 0 && (
                <ul role="listbox" aria-label="Chọn trợ lý" className="absolute bottom-full left-0 z-10 mb-2 w-80 max-w-full rounded-[var(--radius-card)] border border-rule bg-surface p-1 shadow-[0_12px_32px_-16px_oklch(20%_0.01_50/0.35)]">
                  {options.map((a, i) => (
                    <li key={a} role="option" aria-selected={i === menu.index}>
                      <button type="button" onMouseDown={(e) => { e.preventDefault(); pick(a); }}
                        className={`flex w-full items-center gap-2.5 rounded-[10px] px-2 py-2 text-left ${i === menu.index ? "bg-paper-3" : "hover:bg-paper-2"}`}>
                        <Avatar agent={a} size="sm" />
                        <span className="min-w-0 truncate text-sm"><span className="font-medium">{AGENTS[a].tag}</span> <span className="text-ink-3">{AGENTS[a].role}</span></span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
              <div className="flex items-center gap-2 rounded-full border border-rule bg-surface py-1.5 pl-4 pr-1.5 transition-colors duration-150 focus-within:border-ink-3">
                <input ref={inputRef} value={input} disabled={busy} aria-label="Tin nhắn"
                  onChange={(e) => onType(e.target.value, e.target.selectionStart ?? e.target.value.length)}
                  onKeyDown={(e) => {
                    if (!menu || options.length === 0) return;
                    if (e.key === "ArrowDown") { e.preventDefault(); setMenu({ ...menu, index: (menu.index + 1) % options.length }); }
                    else if (e.key === "ArrowUp") { e.preventDefault(); setMenu({ ...menu, index: (menu.index - 1 + options.length) % options.length }); }
                    else if (e.key === "Enter" || e.key === "Tab") { e.preventDefault(); pick(options[menu.index]); }
                    else if (e.key === "Escape") setMenu(null);
                  }}
                  placeholder="Gõ tên món, dán link, hoặc @ để gọi một trợ lý"
                  className="min-w-0 flex-1 bg-transparent py-1.5 text-[0.95rem] outline-none placeholder:text-ink-3 disabled:opacity-60" />
                <button disabled={busy || !input.trim()} aria-label="Gửi"
                  className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-ink text-on-ink transition-opacity duration-150 active:translate-y-px disabled:opacity-30">
                  <SendIcon />
                </button>
              </div>
            </div>
          </div>
        </form>
      </main>

      {showAbout && <AboutModal about={about} onClose={() => setShowAbout(false)} />}

      {showWalletModal && (
        <WalletModal
          personas={shown}
          persona={persona}
          strategy={strategy}
          isCustomRule={isCustomRule}
          onSelectPersona={selectPersona}
          onSelectRule={selectRule}
          hasWallet={!!wallet}
          onEditWallet={() => { setShowWalletModal(false); setShowCustomWallet(true); }}
          onClose={() => setShowWalletModal(false)}
          limits={limits[persona] ?? {}}
          onLimits={(next) => setLimitsFor(persona, next)}
          watchlist={
            // the rail (and its watchlist) is folded on phones, so the wallet modal carries it there
            <div className="md:hidden">
              <WatchlistPanel
                items={watchlist}
                open={showWatchlist}
                onToggle={() => setShowWatchlist((prev) => !prev)}
                busy={busy}
                onPick={(q) => { setShowWalletModal(false); send(q); }}
                onRemove={removeFromWatchlist}
              />
            </div>
          }
        />
      )}

      {showCustomWallet && (
        <CustomWalletModal
          personas={personas}
          wallet={wallet}
          strategy={strategy}
          onSaved={(w, view) => { applyWallet(w, view); setShowCustomWallet(false); }}
          onDeleted={() => {
            try { localStorage.removeItem(WALLET_STORAGE_KEY); } catch { /* storage blocked: nothing kept anyway */ }
            setWallet(null);
            setPersonas((prev) => { const rest = { ...prev }; delete rest.custom; return rest; });
            if (persona === "custom") selectPersona("nhanvien");
            setShowCustomWallet(false);
          }}
          onClose={() => setShowCustomWallet(false)}
        />
      )}

      {showThreadsModal && (
        <Modal labelledBy="threads-modal-title" onClose={() => setShowThreadsModal(false)} className="max-h-[82dvh] max-w-md">
          <div className="flex max-h-[82dvh] flex-col">
            <header className="flex items-center justify-between gap-2 border-b border-rule px-4 py-3">
              <h2 id="threads-modal-title" className="text-sm font-semibold text-ink">
                Cuộc trò chuyện ({threads.length})
              </h2>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={busy}
                  onClick={startNewChat}
                  className="rounded-full bg-ink px-3 py-1 text-xs font-medium text-on-ink disabled:opacity-40"
                >
                  + Cuộc mới
                </button>
                <button
                  type="button"
                  onClick={() => setShowThreadsModal(false)}
                  aria-label="Đóng"
                  className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xl leading-none text-ink-3 transition-colors duration-150 hover:bg-paper-3 hover:text-ink"
                >
                  ×
                </button>
              </div>
            </header>
            <div className="overflow-y-auto p-3">
              <ThreadList
                threads={threads}
                activeId={activeThreadId}
                busy={busy}
                onSelect={selectThread}
                onDelete={deleteThread}
              />
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}

function WatchlistPanel({
  items,
  open,
  onToggle,
  busy,
  onPick,
  onRemove,
  emptyHint = false,
}: {
  items: WatchlistItem[];
  open: boolean;
  onToggle: () => void;
  busy: boolean;
  onPick: (query: string) => void;
  onRemove: (query: string) => void;
  emptyHint?: boolean;
}) {
  if (items.length === 0) {
    return emptyHint ? (
      <p className="text-xs leading-relaxed text-ink-3">Chưa có món nào — bấm Lưu chờ nguội dưới thẻ Tài chính</p>
    ) : null;
  }
  return (
    <div className="rounded-[var(--radius-input)] border border-rule bg-surface">
      <button
        type="button"
        aria-expanded={open}
        onClick={onToggle}
        className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-xs font-medium text-ink transition-colors duration-150 hover:bg-paper-2"
      >
        <span>Đang chờ nguội ({items.length})</span>
        <span className={`shrink-0 text-ink-3 transition-transform duration-150 ${open ? "rotate-90" : ""}`}>
          <ArrowIcon />
        </span>
      </button>
      {open && (
        <ul className="flex flex-col gap-1.5 border-t border-rule p-2.5 text-xs">
          {items.map((item) => (
            <li key={item.query} className="flex items-start justify-between gap-2 rounded-[6px] px-1.5 py-1 hover:bg-paper-2">
              <button
                type="button"
                disabled={busy}
                onClick={() => onPick(item.query)}
                className="min-w-0 flex-1 text-left disabled:opacity-50"
              >
                <span className="block truncate font-medium text-ink">{item.query}</span>
                <span className="tnum block text-[11px] text-ink-3">
                  {vnd(item.price)}{item.cooling_days > 0 ? ` · chờ ${item.cooling_days} ngày` : ` · lương ngày ${item.payday}`}
                </span>
              </button>
              <ConfirmX label={`Bỏ ${item.query}`} onConfirm={() => onRemove(item.query)} />
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/** A delete that asks once: the first click turns × into a red "Xoá?", the second deletes. It turns back after 3 s or
 * when focus leaves (02/12: one click on a 10px × removed a chat or a saved item for good). */
function ConfirmX({ label, onConfirm, disabled = false, className = "" }: { label: string; onConfirm: () => void; disabled?: boolean; className?: string }) {
  const [armed, setArmed] = useState(false);
  useEffect(() => {
    if (!armed) return;
    const t = setTimeout(() => setArmed(false), 3000);
    return () => clearTimeout(t);
  }, [armed]);
  return armed ? (
    <button
      type="button"
      autoFocus
      disabled={disabled}
      onClick={() => { setArmed(false); onConfirm(); }}
      onBlur={() => setArmed(false)}
      aria-label={`Bấm lần nữa để ${label.toLowerCase()}`}
      className="shrink-0 rounded-full bg-bad px-2.5 py-1 text-[11px] font-semibold text-on-ink"
    >
      Xoá?
    </button>
  ) : (
    <button
      type="button"
      disabled={disabled}
      onClick={() => setArmed(true)}
      aria-label={label}
      title={label}
      className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xl leading-none text-ink-3 transition-colors duration-150 hover:bg-paper-3 hover:text-bad disabled:opacity-30 ${className}`}
    >
      ×
    </button>
  );
}

/** Native modal <dialog>: focus moves in and stays trapped, Esc closes, focus returns to the opener on close. */
function Modal({
  labelledBy,
  onClose,
  className,
  children,
}: {
  labelledBy: string;
  onClose: () => void;
  className: string;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useLayoutEffect(() => {
    const d = ref.current;
    if (d && !d.open) d.showModal();
    // closing via ×/Xong unmounts us; close() first (node still attached) so the browser restores focus to the opener
    return () => { if (d?.open) d.close(); };
  }, []);
  return (
    <dialog
      ref={ref}
      aria-labelledby={labelledBy}
      // the close event is async: a stale one (StrictMode's cleanup close() + reopen) must not shut a reopened dialog
      onClose={() => { if (!ref.current?.open) onClose(); }}
      onClick={(e) => { if (e.target === ref.current) onClose(); }} // a click on the backdrop lands on the dialog itself
      className={`msg-in m-auto w-[calc(100%-2rem)] overflow-hidden rounded-[var(--radius-card)] border border-rule bg-surface p-0 text-ink shadow-2xl backdrop:bg-ink/50 ${className}`}
    >
      {children}
    </dialog>
  );
}

function ThreadList({
  threads,
  activeId,
  busy,
  onSelect,
  onDelete,
}: {
  threads: Thread[];
  activeId: string;
  busy: boolean;
  onSelect: (t: Thread) => void;
  onDelete: (id: string) => void;
}) {
  if (threads.length === 0) {
    return (
      <p className="text-xs text-ink-3">
        Chưa có cuộc trò chuyện nào được lưu.
      </p>
    );
  }
  return (
    <ul className="flex max-h-52 flex-col gap-1 overflow-y-auto pr-0.5">
      {threads.map((t) => {
        const active = t.id === activeId;
        return (
          <li
            key={t.id}
            className={`group flex items-center gap-1.5 rounded-[var(--radius-input)] transition-colors duration-150 ${
              active ? "bg-surface shadow-[0_0_0_1px_var(--hm-rule)]" : "hover:bg-paper-3"
            }`}
          >
            <button
              type="button"
              disabled={busy}
              onClick={() => onSelect(t)}
              className="min-w-0 flex-1 px-2.5 py-2 text-left disabled:opacity-50"
            >
              <span className={`block truncate text-xs ${active ? "font-semibold text-ink" : "font-medium text-ink-2"}`}>
                {t.title}
              </span>
              <span className="mt-0.5 block truncate text-[10px] text-ink-3">
                {t.msgs.length} tin · {STRATEGY_SHORT[t.strategy] ?? t.strategy}
              </span>
            </button>
            <ConfirmX label={`Xóa ${t.title}`} onConfirm={() => onDelete(t.id)} disabled={busy} className="mr-1 opacity-70 hover:opacity-100 group-hover:opacity-100" />
          </li>
        );
      })}
    </ul>
  );
}

const STRATEGY_SHORT: Record<StrategyId, string> = {
  "80_20": "Giữ tiết kiệm",
  "50_30_20": "Cân đối",
  envelopes: "Hạn mức nhóm",
};

const MAX_MONEY = 10_000_000_000;
type Row = { name: string; amount: string; due_day: string };
type FormState = {
  income: string; payday: string; balance: string; bills: Row[]; bnpl_due: string;
  goalName: string; target: string; saved: string; monthly: string; wants_spent: string;
  limits: Record<string, string>;
};
const digits = (v: string) => v.replace(/\D/g, "").slice(0, 11);

function formFrom(src: { income: number; payday: number; balance: number; bills?: Row2[]; bnpl_due?: number; goal: Persona["goal"]; wants_spent?: number; envelopes?: Record<string, EnvelopeItem> }): FormState {
  const env = src.envelopes ?? {};
  return {
    income: String(src.income), payday: String(src.payday), balance: String(src.balance),
    bills: (src.bills ?? []).map((b) => ({ name: b.name, amount: String(b.amount), due_day: String(b.due_day) })),
    bnpl_due: String(src.bnpl_due ?? 0),
    goalName: src.goal.name, target: String(src.goal.target), saved: String(src.goal.saved), monthly: String(src.goal.monthly),
    wants_spent: String(src.wants_spent ?? 0),
    limits: Object.fromEntries(Object.entries(env).map(([k, e]) => [k, String(e.limit)])),
  };
}
type Row2 = { name: string; amount: number; due_day: number };

function formErrors(f: FormState): Record<string, string> {
  const e: Record<string, string> = {};
  const range = (key: string, v: string, lo: number, hi: number, what: string) => {
    const n = Number(v);
    if (v === "" || n < lo || n > hi) e[key] = `${what} từ ${lo.toLocaleString("vi-VN")} đến ${hi.toLocaleString("vi-VN")}`;
  };
  range("income", f.income, 1, MAX_MONEY, "Nhập số");
  range("payday", f.payday, 1, 31, "Ngày");
  range("balance", f.balance, 0, MAX_MONEY, "Nhập số");
  range("bnpl_due", f.bnpl_due, 0, MAX_MONEY, "Nhập số");
  range("target", f.target, 1, MAX_MONEY, "Nhập số");
  range("saved", f.saved, 0, MAX_MONEY, "Nhập số");
  range("monthly", f.monthly, 1, MAX_MONEY, "Nhập số");
  range("wants_spent", f.wants_spent, 0, MAX_MONEY, "Nhập số");
  f.bills.forEach((b, i) => {
    range(`bill${i}amount`, b.amount, 0, MAX_MONEY, "Nhập số");
    range(`bill${i}day`, b.due_day, 1, 31, "Ngày");
    if (!b.name.trim()) e[`bill${i}name`] = "Nhập tên hóa đơn";
  });
  if (!f.goalName.trim()) e.goalName = "Nhập tên mục tiêu";
  for (const [k, v] of Object.entries(f.limits)) range(`limit${k}`, v, 0, MAX_MONEY, "Nhập số");
  return e;
}

function walletFrom(f: FormState, strategy: StrategyId): WalletForm {
  const n = Number;
  return {
    name: "Ví của tôi", income: n(f.income), payday: n(f.payday), balance: n(f.balance),
    bills: f.bills.map((b) => ({ name: b.name.trim(), amount: n(b.amount), due_day: n(b.due_day) })),
    bnpl_due: n(f.bnpl_due),
    goal: { name: f.goalName.trim(), target: n(f.target), saved: n(f.saved), monthly: n(f.monthly) },
    wants_spent: n(f.wants_spent),
    // always the limits the form shows; the user has no "spent" per envelope, so it is 0; the rule stays the one selected in the app
    ...(Object.keys(f.limits).length ? { envelopes: Object.fromEntries(Object.entries(f.limits).map(([k, v]) => [k, { limit: n(v), spent: 0 }])) } : {}),
    default_strategy: strategy,
  };
}

const MAIN_KEYS = ["income", "payday", "balance"];
/** What the wallet assumes when the user gives only the 3 numbers: an emergency fund fed with 10% of income. */
function defaultGoal(income: string) {
  const n = Number(income) || 0;
  return {
    goalName: "Quỹ dự phòng", saved: "0",
    monthly: String(Math.min(MAX_MONEY, Math.max(1, Math.round((n * 0.1) / 1000) * 1000))),
    target: String(Math.min(MAX_MONEY, Math.max(1, 3 * n))),
  };
}

function CustomWalletModal({
  personas,
  wallet,
  strategy,
  onSaved,
  onDeleted,
  onClose,
}: {
  personas: Record<string, Persona>;
  wallet: WalletForm | null;
  strategy: StrategyId;
  onSaved: (w: WalletForm, view: Persona) => void;
  onDeleted: () => void;
  onClose: () => void;
}) {
  const templates = Object.entries(personas).filter(([k]) => k !== "custom");
  const [f, setF] = useState<FormState>(() =>
    wallet
      ? formFrom({ ...wallet, envelopes: wallet.envelopes ?? personas.custom?.envelopes }) // the engine's computed limits when none were stored
      : { income: "", payday: "", balance: "", bills: [], bnpl_due: "0", ...defaultGoal(""), wants_spent: "0", limits: {} },
  );
  // the goal follows income until the user edits a goal field (or fills from a template); a stored wallet keeps its own goal
  const [auto, setAuto] = useState(() => {
    if (!wallet) return true;
    const d = defaultGoal(String(wallet.income));
    return wallet.goal.name === d.goalName && String(wallet.goal.monthly) === d.monthly && String(wallet.goal.target) === d.target && wallet.goal.saved === 0;
  });
  const [open, setOpen] = useState(() => !!wallet && (wallet.bills.length > 0 || wallet.bnpl_due > 0 || (wallet.wants_spent ?? 0) > 0 || !auto));
  const [template, setTemplate] = useState("");
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");
  const [confirmDelete, setConfirmDelete] = useState(false); // two clicks: a slip of the finger must not wipe the wallet
  const ef: FormState = auto ? { ...f, ...defaultGoal(f.income) } : f; // what the form shows and sends
  const errors = formErrors(ef);
  const bad = Object.keys(errors).length > 0;
  // an error inside the collapsed details opens them: "Lưu" must never be disabled by something the user cannot see
  const visible = open || Object.keys(errors).some((k) => !MAIN_KEYS.includes(k));
  const isDefault = auto && ef.bills.length === 0 && ef.bnpl_due === "0" && ef.wants_spent === "0";
  const set = (patch: Partial<FormState>) => { setF((p) => ({ ...p, ...patch })); setMsg(""); };
  const setGoal = (patch: Partial<FormState>) => { setF({ ...ef, ...patch }); setAuto(false); setMsg(""); };

  async function save() {
    if (bad || saving) return;
    setSaving(true);
    const w = walletFrom(ef, strategy);
    const { status, persona: view } = await previewWallet(w);
    setSaving(false);
    if (view) onSaved(w, view);
    else setMsg(status === 422 ? "Số liệu chưa hợp lệ, bạn kiểm lại các ô đỏ." : WALLET_UNSUPPORTED); // 404/network: the form stays as typed
  }

  const field = (key: string, label: string, value: string, onChange: (v: string) => void, opts: { money?: boolean; maxLength?: number; text?: boolean } = {}) => {
    const err = value === "" && MAIN_KEYS.includes(key) ? "" : errors[key]; // an empty main field is not red before the user typed
    return (
    <div className="min-w-0">
      <label className="block text-xs font-medium text-ink-2">
        {label}
        <input
          type="text"
          inputMode={opts.text ? "text" : "numeric"}
          value={value}
          maxLength={opts.maxLength}
          aria-invalid={!!err}
          onChange={(e) => onChange(opts.text ? e.target.value : digits(e.target.value))}
          className={`mt-1 w-full rounded-[var(--radius-input)] border bg-surface px-2.5 py-1.5 text-sm text-ink ${err ? "border-bad" : "border-rule"}`}
        />
      </label>
      {opts.money && !err && <p className="tnum mt-0.5 text-[11px] text-ink-3">{vnd(Number(value || 0))}</p>}
      {err && <p role="alert" className="mt-0.5 text-[11px] text-bad">{err}</p>}
    </div>
    );
  };

  return (
    <Modal labelledBy="custom-wallet-title" onClose={onClose} className="max-h-[92dvh] max-w-xl">
      <div className="flex max-h-[92dvh] flex-col">
        <header className="border-b border-rule px-5 py-3.5">
          <h2 id="custom-wallet-title" className="text-base font-semibold text-ink">Ví của tôi</h2>
          <p className="mt-0.5 text-xs text-ink-3">
            Số liệu chỉ nằm trên trình duyệt này. Mỗi câu hỏi gửi kèm để tính và để Claude viết lời; máy chủ không lưu. Riêng món bạn lưu vào “chờ nguội”: máy chủ giữ món, ngày lương và lý do (có thể có số của ví) tới khi bạn xoá món.
          </p>
        </header>
        <div className="flex-1 space-y-4 overflow-y-auto px-5 py-4">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {field("income", "Thu nhập mỗi tháng", f.income, (v) => set({ income: v }), { money: true })}
            {field("balance", "Số dư hiện có", f.balance, (v) => set({ balance: v }), { money: true })}
            {field("payday", "Ngày nhận lương", f.payday, (v) => set({ payday: v }))}
          </div>

          {!visible && (
            <p className="text-xs text-ink-3">
              {isDefault
                ? `Đang giả định: chưa có khoản nào phải trả trước ngày lương, để dành ${vnd(Number(ef.monthly))}/tháng (10% thu nhập). Mở Thêm chi tiết để sửa.`
                : "Đang dùng các chi tiết bạn đã nhập. Mở Thêm chi tiết để xem hoặc sửa."}
            </p>
          )}

          <button
            type="button"
            aria-expanded={visible}
            onClick={() => setOpen(!visible)}
            className="rounded-[var(--radius-input)] border border-rule px-3 py-1.5 text-xs font-medium text-ink-2 hover:bg-paper-2"
          >
            {visible ? "▾" : "▸"} Thêm chi tiết (không bắt buộc)
          </button>

          {visible && (
            <div className="space-y-4 rounded-[var(--radius-input)] border border-rule px-3 py-3">
              <label className="block text-xs font-medium text-ink-2">
                Điền nhanh theo hồ sơ mẫu
                <select
                  value={template}
                  onChange={(e) => {
                    setTemplate(e.target.value);
                    const t = personas[e.target.value];
                    if (t) { setF(formFrom(t)); setAuto(false); setMsg(""); }
                  }}
                  className="mt-1 w-full rounded-[var(--radius-input)] border border-rule bg-surface px-2.5 py-1.5 text-sm text-ink"
                >
                  <option value="">Không dùng mẫu</option>
                  {templates.map(([k, v]) => <option key={k} value={k}>{v.name}</option>)}
                </select>
              </label>

              <fieldset className="space-y-2">
                <legend className="text-xs font-medium text-ink-2">Hóa đơn cố định (tối đa 6)</legend>
                {ef.bills.map((b, i) => {
                  const upd = (patch: Partial<Row>) => set({ bills: f.bills.map((x, j) => (j === i ? { ...x, ...patch } : x)) });
                  return (
                    <div key={i} className="grid grid-cols-[minmax(0,1fr)_minmax(0,1fr)_4.5rem_auto] items-start gap-2">
                      {field(`bill${i}name`, `Tên hóa đơn ${i + 1}`, b.name, (v) => upd({ name: v }), { text: true, maxLength: 40 })}
                      {field(`bill${i}amount`, `Số tiền hóa đơn ${i + 1}`, b.amount, (v) => upd({ amount: v }), { money: true })}
                      {field(`bill${i}day`, `Ngày đến hạn ${i + 1}`, b.due_day, (v) => upd({ due_day: v }))}
                      <button
                        type="button"
                        aria-label={`Xóa hóa đơn ${i + 1}`}
                        onClick={() => set({ bills: f.bills.filter((_, j) => j !== i) })}
                        className="mt-5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xl leading-none text-ink-3 transition-colors duration-150 hover:bg-paper-3 hover:text-bad"
                      >
                        ×
                      </button>
                    </div>
                  );
                })}
                {f.bills.length < 6 && (
                  <button
                    type="button"
                    onClick={() => set({ bills: [...f.bills, { name: "", amount: "0", due_day: "1" }] })}
                    className="rounded-[var(--radius-input)] border border-dashed border-rule px-3 py-1.5 text-xs text-ink-2 hover:bg-paper-2"
                  >
                    + Thêm hóa đơn
                  </button>
                )}
              </fieldset>

              {field("bnpl_due", "Trả sau đến hạn trước kỳ lương", f.bnpl_due, (v) => set({ bnpl_due: v }), { money: true })}

              <fieldset className="space-y-2">
                <legend className="text-xs font-medium text-ink-2">Mục tiêu</legend>
                {field("goalName", "Mục tiêu tiết kiệm", ef.goalName, (v) => setGoal({ goalName: v }), { text: true, maxLength: 40 })}
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                  {field("target", "Cần bao nhiêu", ef.target, (v) => setGoal({ target: v }), { money: true })}
                  {field("saved", "Đã có", ef.saved, (v) => setGoal({ saved: v }), { money: true })}
                  {field("monthly", "Góp mỗi tháng", ef.monthly, (v) => setGoal({ monthly: v }), { money: true })}
                </div>
              </fieldset>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                {field("wants_spent", "Đã chi cho sở thích tháng này", f.wants_spent, (v) => set({ wants_spent: v }), { money: true })}
                {Object.keys(f.limits).length === 0 && <p className="text-xs text-ink-3 sm:col-span-2">Hạn mức từng nhóm: tự chia theo thu nhập khi lưu.</p>}
                {Object.keys(f.limits).map((k) =>
                  field(`limit${k}`, `Hạn mức ${ENVELOPE_LABELS[k] ?? k}`, f.limits[k], (v) => set({ limits: { ...f.limits, [k]: v } }), { money: true }),
                )}
              </div>
            </div>
          )}
        </div>
        <footer className="border-t border-rule px-5 py-3">
          {msg && <p role="alert" className="mb-2 text-xs text-bad">{msg}</p>}
          {confirmDelete && (
            <p role="alert" className="mb-2 text-xs text-ink-2">
              Xoá số liệu ví khỏi trình duyệt này. Món đã lưu chờ nguội vẫn còn tới khi bạn bỏ từng món.
            </p>
          )}
          <div className="flex items-center justify-end gap-2">
            {wallet && (
              <button
                type="button"
                onClick={() => (confirmDelete ? onDeleted() : setConfirmDelete(true))}
                className={`mr-auto rounded-[var(--radius-input)] px-3 py-1.5 text-sm ${confirmDelete ? "bg-bad font-medium text-paper" : "text-bad hover:bg-bad-soft"}`}
              >
                {confirmDelete ? "Bấm lần nữa để xoá" : "Xoá ví"}
              </button>
            )}
            <button type="button" onClick={onClose} className="rounded-[var(--radius-input)] border border-rule px-4 py-1.5 text-sm text-ink-2 hover:bg-paper-2">
              Huỷ
            </button>
            <button
              type="button"
              disabled={bad || saving}
              onClick={save}
              className="rounded-[var(--radius-input)] bg-ink px-4 py-1.5 text-sm font-medium text-paper disabled:opacity-40"
            >
              Lưu
            </button>
          </div>
        </footer>
      </div>
    </Modal>
  );
}

// the wallet modal names the rules shorter than the rest of the page (03/12: "giảm 50% lượng chữ"); one line each
const RULE_FACE: Record<StrategyId, { Icon: () => ReactNode; label: string; desc: string }> = {
  "80_20": { Icon: ShieldIcon, label: "Ưu tiên giữ tiết kiệm", desc: "Đủ tiền sống & tiết kiệm, còn lại tiêu thoáng." },
  "50_30_20": { Icon: ScaleIcon, label: "Cân đối chi tiêu", desc: "Mua sắm tối đa 30% thu nhập tháng." },
  envelopes: { Icon: SlidersIcon, label: "Khóa hạn mức nhóm", desc: "Hết trần nhóm nào, dừng chi nhóm đó." },
};

function WalletModal({
  personas,
  persona,
  strategy,
  isCustomRule,
  onSelectPersona,
  onSelectRule,
  hasWallet,
  onEditWallet,
  onClose,
  limits,
  onLimits,
  watchlist,
}: {
  personas: Record<string, Persona>;
  persona: string;
  strategy: StrategyId;
  isCustomRule: boolean;
  onSelectPersona: (k: string) => void;
  onSelectRule: (s: StrategyId) => void;
  hasWallet: boolean;
  onEditWallet: () => void;
  onClose: () => void;
  limits: Record<string, number>;
  onLimits: (next: Record<string, number>) => void;
  watchlist?: ReactNode;
}) {
  const p = personas[persona];
  const [tab, setTab] = useState<"samples" | "own">(persona === "custom" ? "own" : "samples");
  const samples = Object.keys(PERSONA_FACE).filter((k) => personas[k]);
  const own = hasWallet ? personas.custom : undefined;
  const goalPct = p ? Math.round((p.goal.saved / Math.max(1, p.goal.target)) * 100) : 0;
  const tabCls = (on: boolean) =>
    `flex-1 rounded-full border px-3 py-1.5 text-xs font-medium transition-colors duration-150 ${on ? "border-rule bg-raised text-ink shadow-[0_1px_3px_rgba(0,0,0,0.12)]" : "border-transparent text-ink-3 hover:text-ink"}`;
  const pick = (on: boolean) =>
    `relative min-w-0 rounded-[var(--radius-input)] px-3 py-2.5 text-left transition-[background-color,box-shadow] duration-150 ${on ? "bg-raised ring-1 ring-wait/50" : "bg-paper-2 text-ink-2 hover:bg-paper-3"}`;
  return (
    <Modal labelledBy="wallet-modal-title" onClose={onClose} className="max-h-[90dvh] max-w-2xl">
      <div className="flex max-h-[90dvh] flex-col">
        <header className="px-5 pb-3 pt-4">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 id="wallet-modal-title" className="text-base font-semibold text-ink">Ví của bạn & Quy tắc</h2>
              <p className="mt-0.5 flex items-center gap-1 text-xs text-ink-3"><LockIcon /> Dữ liệu riêng tư · chỉ @taichinh đọc</p>
            </div>
            <button type="button" onClick={onClose} aria-label="Đóng"
              className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-2xl leading-none text-ink-3 transition-colors duration-150 hover:bg-paper-3 hover:text-ink">
              ×
            </button>
          </div>
          <div role="tablist" aria-label="Loại ví" className="mt-3 flex rounded-full bg-paper-3 p-1">
            <button type="button" role="tab" aria-selected={tab === "samples"} onClick={() => setTab("samples")} className={tabCls(tab === "samples")}>
              Ví mẫu
            </button>
            <button type="button" role="tab" aria-selected={tab === "own"} onClick={() => setTab("own")} className={tabCls(tab === "own")}>
              Tự nhập ví của tôi
            </button>
          </div>
        </header>

        <div className="flex-1 space-y-4 overflow-y-auto px-5 pb-4">
          {tab === "samples" ? (
            <div role="radiogroup" aria-label="Chọn hồ sơ tài chính" className="grid grid-cols-3 gap-2">
              {samples.map((k) => {
                const v = personas[k];
                const on = persona === k;
                return (
                  <button key={k} type="button" role="radio" aria-checked={on} aria-label={`${v.name}, thu nhập ${shortVnd(v.income)} mỗi tháng`}
                    onClick={() => onSelectPersona(k)} className={pick(on)}>
                    <span className={`flex items-center gap-1.5 truncate text-[13px] ${on ? "font-semibold text-ink" : "font-medium"}`}>
                      <span aria-hidden className="hidden shrink-0 sm:inline-flex">{PERSONA_FACE[k].icon()}</span>{PERSONA_FACE[k].short}
                    </span>
                    <span className="tnum mt-0.5 block text-[11px] text-ink-3">{shortVnd(v.income)}/th</span>
                  </button>
                );
              })}
            </div>
          ) : own ? (
            <div className="grid grid-cols-[1fr_auto] items-stretch gap-2">
              <button type="button" role="radio" aria-checked={persona === "custom"} aria-label="Ví của tôi"
                onClick={() => onSelectPersona("custom")} className={pick(persona === "custom")}>
                <span className="flex items-center gap-1.5 text-[13px] font-semibold text-ink"><span aria-hidden className="inline-flex"><WalletIcon /></span>Ví của tôi</span>
                <span className="tnum mt-0.5 block text-[11px] text-ink-3">{shortVnd(own.income)}/th · lương ngày {own.payday}</span>
              </button>
              <button type="button" onClick={onEditWallet}
                className="rounded-[var(--radius-input)] bg-paper-2 px-4 text-xs font-medium text-ink hover:bg-paper-3">
                Sửa số
              </button>
            </div>
          ) : (
            <div className="flex items-center justify-between gap-3 rounded-[var(--radius-input)] bg-paper-2 px-4 py-3">
              <p className="text-xs text-ink-2">Nhập 3 số: thu nhập, ngày lương, số dư. Chỉ lưu trên trình duyệt này.</p>
              <button type="button" onClick={onEditWallet}
                className="shrink-0 rounded-full bg-ink px-4 py-1.5 text-xs font-semibold text-on-ink hover:opacity-90">
                Bắt đầu nhập
              </button>
            </div>
          )}

          {watchlist}

          {p && (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {/* the wallet itself: the same warm leather as the rail card */}
              <section title={p.note || undefined}
                className="self-start rounded-[18px] border border-[#7c5338] bg-gradient-to-br from-[#613f2b] via-[#4b2f1f] to-[#372014] p-1.5 shadow-[0_12px_28px_-14px_rgba(0,0,0,0.6)]">
                <div className="rounded-[13px] border border-dashed border-[#e2be98]/35 p-4 text-[#e8d5c2]">
                  <p className="text-[11px] text-[#dec4aa]/80">Tiền rảnh đến ngày lương</p>
                  <p className={`tnum mt-0.5 text-2xl font-semibold tracking-tight ${(p.safe_to_spend ?? 0) > 0 ? "text-[#86efac]" : "text-[#fcd34d]"}`}>
                    ≈ {vnd(Math.max(0, p.safe_to_spend ?? 0))}
                  </p>
                  <dl className="tnum mt-3 grid grid-cols-2 gap-3 text-xs">
                    <div>
                      <dt className="text-[#dec4aa]/80">Số dư ví</dt>
                      <dd className="mt-0.5 text-sm font-semibold text-white">{vnd(p.balance)}</dd>
                    </div>
                    <div>
                      <dt className="text-[#dec4aa]/80">Lương về</dt>
                      <dd className="mt-0.5 text-sm font-semibold text-white">
                        ngày {p.payday} <span className="text-xs font-normal text-[#dec4aa]/80">({untilDay(p.payday)}d)</span>
                      </dd>
                    </div>
                  </dl>
                  <div className="mt-4" title={`Góp ${vnd(p.goal.monthly)}/tháng`}>
                    <p className="tnum text-[11px] text-[#e8d5c2]">
                      {p.goal.name}: {shortVnd(p.goal.saved)} / {shortVnd(p.goal.target)} ({goalPct}%)
                    </p>
                    <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-black/30" role="progressbar" aria-valuenow={p.goal.saved}
                      aria-valuemin={0} aria-valuemax={p.goal.target} aria-label={p.goal.name}>
                      <div className="h-full rounded-full bg-gradient-to-r from-[#f6d9a2] to-[#b27f37]" style={{ width: `${Math.min(100, goalPct)}%` }} />
                    </div>
                  </div>
                </div>
              </section>

              <section className="flex flex-col">
                <div className="mb-1.5 flex items-center justify-between gap-2">
                  <p className="text-xs font-medium text-ink-3">Quy tắc{isCustomRule ? " · tùy chỉnh" : ""}</p>
                  {isCustomRule && p.default_strategy && (
                    <button type="button" onClick={() => onSelectRule(p.default_strategy!)}
                      className="text-[11px] text-ink-2 underline decoration-rule underline-offset-4 hover:text-ink">
                      Khôi phục
                    </button>
                  )}
                </div>
                <div role="radiogroup" aria-label="Cài đặt quy tắc ví" className="flex flex-col gap-1">
                  {STRATEGIES.map(({ id }) => {
                    const on = strategy === id;
                    const r = RULE_FACE[id];
                    return (
                      <button key={id} type="button" role="radio" aria-checked={on} aria-label={r.label} onClick={() => onSelectRule(id)}
                        className={`rounded-[var(--radius-input)] px-3 py-2 text-left transition-[background-color,box-shadow] duration-150 ${on ? "bg-raised ring-1 ring-wait/50" : "hover:bg-paper-2"}`}>
                        <span className={`flex items-center gap-2 text-xs ${on ? "font-semibold text-ink" : "font-medium text-ink-2"}`}>
                          <span aria-hidden className={`inline-flex ${on ? "text-ink" : "text-ink-3"}`}><r.Icon /></span>{r.label}
                        </span>
                        {on && <span className="mt-0.5 block text-[11px] leading-snug text-ink-3">{r.desc}</span>}
                      </button>
                    );
                  })}
                </div>

                {strategy === "envelopes" && p.envelopes && (
                  <div className="mt-3 border-t border-rule pt-3">
                    <div className="mb-2 flex items-center justify-between gap-2">
                      <p className="text-[11px] font-medium text-ink-2">Hạn mức từng nhóm</p>
                      {Object.keys(limits).length > 0 && (
                        <button type="button" onClick={() => onLimits({})} className="text-[11px] text-ink-2 underline decoration-rule underline-offset-4 hover:text-ink">
                          Về mặc định
                        </button>
                      )}
                    </div>
                    <ul className="flex flex-col gap-4">
                      {Object.entries(p.envelopes).map(([key, env]) => {
                        // the user's own limit (slider or typed) replaces the profile's; what was spent stays
                        const limit = limits[key] ?? env.limit;
                        const remaining = Math.max(0, limit - env.spent);
                        const pct = limit > 0 ? Math.min(100, Math.round((remaining / limit) * 100)) : 0;
                        const max = Math.max(Math.ceil((env.limit * 3) / 100_000) * 100_000, 1_000_000, limit);
                        const label = ENVELOPE_LABELS[key] ?? key;
                        const set = (v: number) => onLimits({ ...limits, [key]: Math.max(0, Math.min(MAX_MONEY, v)) });
                        const at = (v: number) => `${Math.min(100, (v / max) * 100)}%`;
                        return (
                          <li key={key}>
                            <div className="flex items-center justify-between gap-3">
                              <span className="min-w-0 truncate text-xs font-medium text-ink">{label}</span>
                              <label className="flex shrink-0 items-center rounded-[8px] border border-rule bg-surface pr-2 focus-within:border-ink focus-within:shadow-[0_0_0_2px_var(--hm-focus)]">
                                <span className="sr-only">Nhập hạn mức {label}</span>
                                <input
                                  type="text"
                                  inputMode="numeric"
                                  value={limit.toLocaleString("vi-VN")}
                                  onChange={(e) => set(Number(digits(e.target.value) || 0))}
                                  aria-label={`Nhập hạn mức ${label}`}
                                  className="tnum w-[5.5rem] bg-transparent py-1 pl-2 text-right text-xs font-medium text-ink"
                                  style={{ outline: "none" }}  // the global :focus-visible ring (unlayered) beat Tailwind; the box shows focus
                                />
                                <span className="pl-0.5 text-xs text-ink-3">đ</span>
                              </label>
                            </div>
                            <input
                              type="range"
                              min={0}
                              max={max}
                              step={50_000}
                              value={limit}
                              onChange={(e) => set(Number(e.target.value))}
                              aria-label={`Hạn mức ${label}`}
                              className="limit-range mt-2.5"
                              style={{ "--spent": at(Math.min(env.spent, limit)), "--limit": at(limit) } as React.CSSProperties}
                            />
                            <p className="tnum mt-1.5 flex justify-between text-[11px] text-ink-3">
                              <span>Đã chi {vnd(env.spent)}</span>
                              <span className={pct > 35 ? "text-good" : "text-wait"}>Còn {vnd(remaining)}</span>
                            </p>
                          </li>
                        );
                      })}
                    </ul>
                  </div>
                )}
              </section>
            </div>
          )}
        </div>

        <footer className="flex justify-end border-t border-rule px-5 py-3">
          <button type="button" onClick={onClose}
            className="rounded-full bg-ink px-6 py-2 text-sm font-semibold text-on-ink transition-opacity duration-150 hover:opacity-90">
            Xong
          </button>
        </footer>
      </div>
    </Modal>
  );
}

// ---------- the first screen (02/12): ① a sample wallet or quick "my numbers", ② one tap on a scenario; neither required ----------

const PERSONA_FACE: Record<string, { icon: () => ReactNode; short: string }> = {
  sinhvien: { icon: CapIcon, short: "Sinh viên" },
  nhanvien: { icon: BriefcaseIcon, short: "Mới đi làm" },
  giadinh: { icon: HomeIcon, short: "Gia đình trẻ" },
};
// each names a product the catalogue knows, so the bot answers at once instead of asking back; the link is never shown
const SCENARIOS: { title: string; what: string; tag?: AgentId; send: string }[] = [
  { title: "Kiểm tra giá & review iPhone 15 128GB", what: "So giá nhiều nơi, lọc review ảo, chọn nơi mua đáng tin",
    tag: "advisor", send: "iphone 15 128gb có nên mua không?" },
  { title: "Soi link shop này có uy tín không?", what: "Dán link một tin bán: bot kiểm người bán, giá thật và dấu hiệu lừa",
    tag: "advisor", send: "https://tiki.vn/tai-nghe-bluetooth-true-wireless-sony-wf-1000xm5-hang-chinh-hang-p271312499.html" },
  { title: "Mua trả góp Sony WH-1000XM5 lúc này có ổn không?", what: "Tính trả góp với ví bạn đang chọn ở bước ①",
    tag: "finance", send: "sony wh-1000xm5 trả góp 6 tháng lúc này có ổn không?" },
];
const FREE_CHIPS = [
  { label: "Dưới 1tr", value: 800_000 }, { label: "1–3tr", value: 2_000_000 },
  { label: "3–5tr", value: 4_000_000 }, { label: "5–10tr", value: 7_500_000 },
];
const PAYDAY_CHIPS = [1, 5, 10, 25];
// the 3 rules @taichinh already knows (STRATEGIES), named as a wish
const PRIORITY_CHIPS: { label: string; id: StrategyId }[] = [
  { label: "Ưu tiên giữ tiết kiệm", id: "80_20" }, { label: "Cân bằng", id: "50_30_20" },
  { label: "Đang thắt chặt chi tiêu", id: "envelopes" },
];

const shortVnd = (x: number) =>
  x >= 1_000_000 ? `${(x / 1_000_000).toLocaleString("vi-VN", { maximumFractionDigits: 1 })}tr` : `${Math.round(x / 1000)}k`;

/** A whole wallet from 3 taps: the engine's own preview says what "tiền rảnh" the numbers give (balance minus this
 * month's saving and the buffer to payday), so one more preview lands it on the amount the user picked. */
async function quickWallet(free: number, payday: number, strategy: StrategyId, baseIncome: number) {
  // ponytail: income is not asked; a sample salary (at least 1.5x the free money) only scales the envelopes and pay-later room
  const income = Math.max(baseIncome, Math.round((free * 1.5) / 100_000) * 100_000);
  const g = defaultGoal(String(income));
  const make = (balance: number): WalletForm => ({
    name: "Ví của tôi", income, payday, balance: Math.min(MAX_MONEY, Math.max(0, Math.round(balance))), bills: [], bnpl_due: 0,
    goal: { name: g.goalName, target: Number(g.target), saved: 0, monthly: Number(g.monthly) },
    wants_spent: 0, default_strategy: strategy,
  });
  const first = await previewWallet(make(free));
  if (!first.persona) return { status: first.status };
  const w = make(2 * free - (first.persona.safe_to_spend ?? free));
  const second = await previewWallet(w);
  return second.persona ? { w, view: second.persona, status: second.status } : { status: second.status };
}

function Chip({ on, onClick, children }: { on: boolean; onClick: () => void; children: ReactNode }) {
  return (
    <button type="button" aria-pressed={on} onClick={onClick}
      className={`rounded-full border px-3 py-1.5 text-xs font-medium transition-colors duration-150 ${on ? "border-accent bg-accent-soft text-ink" : "border-rule bg-surface text-ink-2 hover:bg-paper-2 hover:text-ink"}`}>
      {children}
    </button>
  );
}

function QuickWallet({ baseIncome, onApply, onMore }: {
  baseIncome: number; onApply: (w: WalletForm, view: Persona) => void; onMore: () => void;
}) {
  const [free, setFree] = useState<number | null>(null);
  const [exact, setExact] = useState("");
  const [payday, setPayday] = useState(10);
  const [rule, setRule] = useState<StrategyId>("80_20");
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");
  const typed = exact.replace(/\D/g, "");
  const amount = typed ? Number(typed) : free;
  const ready = amount !== null && amount > 0 && amount <= MAX_MONEY;

  async function apply() {
    if (!ready || saving) return;
    setSaving(true);
    const r = await quickWallet(amount, payday, rule, baseIncome);
    setSaving(false);
    if ("w" in r && r.w && r.view) onApply(r.w, r.view);
    else setMsg(r.status === 422 ? "Số này chưa hợp lệ, bạn chọn lại nhé." : WALLET_UNSUPPORTED);
  }

  return (
    <div className="msg-in mt-3 flex flex-col gap-3 rounded-[var(--radius-card)] border border-rule bg-surface p-3 md:p-4">
      <div>
        <p className="mb-1.5 text-xs font-medium text-ink-2">Tiền rảnh đến ngày lương</p>
        <div className="flex flex-wrap items-center gap-1.5">
          {FREE_CHIPS.map((c) => (
            <Chip key={c.label} on={!typed && free === c.value} onClick={() => { setFree(c.value); setExact(""); setMsg(""); }}>{c.label}</Chip>
          ))}
          <input inputMode="numeric" aria-label="Số tiền rảnh chính xác" placeholder="hoặc gõ số, vd 2500000"
            value={exact} onChange={(e) => { setExact(e.target.value); setMsg(""); }}
            className="tnum w-40 rounded-full border border-rule bg-paper px-3 py-1.5 text-xs text-ink placeholder:text-ink-3 focus:border-accent focus:outline-none" />
        </div>
        {typed && <p className="tnum mt-1 text-[11px] text-ink-3">= {vnd(Number(typed))}</p>}
      </div>
      <div>
        <p className="mb-1.5 text-xs font-medium text-ink-2">Ngày nhận lương</p>
        <div className="flex flex-wrap gap-1.5">
          {PAYDAY_CHIPS.map((d) => <Chip key={d} on={payday === d} onClick={() => setPayday(d)}>Ngày {d}</Chip>)}
        </div>
      </div>
      <div>
        <p className="mb-1.5 text-xs font-medium text-ink-2">Ưu tiên ví lúc này</p>
        <div className="flex flex-wrap gap-1.5">
          {PRIORITY_CHIPS.map((c) => <Chip key={c.id} on={rule === c.id} onClick={() => setRule(c.id)}>{c.label}</Chip>)}
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <button type="button" onClick={apply} disabled={!ready || saving}
          className="rounded-full bg-ink px-4 py-2 text-xs font-semibold text-paper transition-opacity duration-150 disabled:opacity-40">
          {saving ? "Đang tính…" : "Áp dụng ví này"}
        </button>
        <button type="button" onClick={onMore} className="text-xs text-ink-3 underline-offset-2 hover:text-ink hover:underline">
          Nhập chi tiết hơn (lương, hóa đơn, mục tiêu)
        </button>
      </div>
      {msg && <p role="alert" className="text-xs text-bad">{msg}</p>}
      <p className="text-[11px] text-ink-3">Chỉ lưu trong trình duyệt này, gửi kèm từng câu hỏi để tính, máy chủ không giữ.</p>
    </div>
  );
}

function Empty({ personas, persona, onPersona, onWallet, onMoreWallet, onPick, disabled }: {
  personas: Record<string, Persona>; persona: string; onPersona: (k: string) => void;
  onWallet: (w: WalletForm, view: Persona) => void; onMoreWallet: () => void; onPick: (t: string) => void; disabled: boolean;
}) {
  const samples = Object.keys(PERSONA_FACE).filter((k) => personas[k]);
  const own = personas.custom; // "Ví của tôi" once saved: a 4th wallet next to the samples
  const keys = own ? [...samples, "custom"] : samples;
  const [open, setOpen] = useState(false);
  return (
    <div className="msg-in flex flex-col gap-5 pt-1 md:gap-7 md:pt-8">
      <div>
        <h1 className="text-[clamp(1.45rem,3vw+0.7rem,2.25rem)] font-semibold leading-tight tracking-[-0.025em]">Bạn đang định mua gì? Cứ đưa cả nhóm xem trước đã.</h1>
        <p className="mt-2 max-w-xl text-sm text-ink-2 md:text-base">
          Trợ lý Mua sắm so giá, lọc review ảo và chọn shop uy tín. Trợ lý Tài chính kiểm món đó với ví bạn chọn ngay dưới đây.
        </p>
      </div>

      <section aria-labelledby="step-wallet">
        <div className="mb-2 flex items-baseline justify-between gap-3">
          <p id="step-wallet" className="text-xs font-medium text-ink-2">
            ① Chọn ví <span className="font-normal text-ink-3">(ví mẫu, không cần nhập gì · đổi lúc nào cũng được)</span>
          </p>
          <button type="button" onClick={() => setOpen((v) => !v)} aria-expanded={open}
            className="shrink-0 text-xs font-medium text-accent hover:underline">
            {own ? "Đổi số của tôi" : "Dùng số của tôi"} →
          </button>
        </div>
        {/* phones: the wallets scroll sideways (snap), so step ② stays near the top */}
        <div className={`-mx-4 flex snap-x scroll-px-4 gap-3 overflow-x-auto px-4 pb-3 pt-2 sm:mx-0 sm:grid sm:overflow-visible sm:px-0 ${own ? "sm:grid-cols-4" : "sm:grid-cols-3"}`}>
          {keys.map((k) => {
            const p = personas[k];
            const on = persona === k;
            const face = PERSONA_FACE[k] ?? { icon: WalletIcon, short: "Ví của tôi" };
            return (
              <button key={k} type="button" aria-pressed={on} disabled={disabled} onClick={() => onPersona(k)} title={p.name}
                className={`group relative w-[46%] shrink-0 snap-start text-left transition-[transform,opacity] duration-200 disabled:opacity-50 sm:w-auto ${on ? "-translate-y-1" : "opacity-75 hover:-translate-y-0.5 hover:opacity-100"}`}>
                {/* the same stitched leather wallet as the rail, smaller */}
                <span className={`relative block rounded-[16px] rounded-tl-[10px] border bg-gradient-to-br from-[#613f2b] via-[#4b2f1f] to-[#372014] p-1 transition-shadow duration-200 ${on ? "border-[#e2be98] shadow-[0_14px_28px_-12px_rgba(0,0,0,0.7)] ring-2 ring-accent/70" : "border-[#7c5338] shadow-[0_8px_18px_-12px_rgba(0,0,0,0.55)]"}`}>
                  <span className="block rounded-[12px] border border-dashed border-[#e2be98]/35 px-2.5 py-2 pr-6 md:px-3 md:py-2.5">
                    <span className="flex items-center gap-1.5 truncate text-[13px] font-semibold text-[#fbf5ee] md:text-sm">
                      <span aria-hidden className="inline-flex shrink-0">{face.icon()}</span>{face.short}
                    </span>
                    <span className="tnum mt-1 block truncate text-[13px] font-semibold text-white md:text-sm">{vnd(p.balance)}</span>
                    <span className={`tnum block truncate text-[11px] font-medium md:text-xs ${(p.safe_to_spend ?? 0) > 0 ? "text-[#86efac]" : "text-[#fcd34d]"}`}>
                      {(p.safe_to_spend ?? 0) > 0 ? `rảnh ≈ ${shortVnd(p.safe_to_spend ?? 0)}` : "hết tiền rảnh"}
                    </span>
                    <span className="tnum block truncate text-[11px] text-[#dec4aa]/80">lương ngày {p.payday}</span>
                  </span>
                  {/* brass snap; a tick on the one in use */}
                  <span aria-hidden className={`absolute right-1.5 top-1/2 flex h-4 w-4 -translate-y-1/2 items-center justify-center rounded-full text-[10px] font-bold ring-1 ring-[#2a170e]/70 ${on ? "bg-accent text-white" : "bg-gradient-to-br from-[#f6d9a2] to-[#b27f37]"}`}>
                    {on ? "✓" : ""}
                  </span>
                </span>
              </button>
            );
          })}
        </div>
        {open && (
          <QuickWallet baseIncome={personas.nhanvien?.income ?? 10_000_000} onMore={onMoreWallet}
            onApply={(w, view) => { onWallet(w, view); setOpen(false); }} />
        )}
      </section>

      <section aria-labelledby="step-try">
        <p id="step-try" className="mb-2 text-xs font-medium text-ink-2">
          ② Thử một tình huống <span className="font-normal text-ink-3">(1 chạm là chạy, hoặc tự gõ ở ô bên dưới)</span>
        </p>
        <ul className="grid grid-cols-1 gap-2 sm:grid-cols-3 sm:gap-3">
          {SCENARIOS.map((sc) => {
            const agent = AGENTS[sc.tag ?? "advisor"];
            return (
              <li key={sc.title} className="flex">
                <button type="button" disabled={disabled} onClick={() => onPick(sc.send)}
                  className="group flex w-full items-center gap-3 rounded-[var(--radius-card)] border border-rule bg-surface p-3 text-left transition-colors duration-150 hover:border-ink-3 hover:bg-paper-2 disabled:opacity-50 sm:flex-col sm:items-start sm:p-4">
                  <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${agent.soft} ${agent.tone}`}><agent.Icon /></span>
                  <span className="min-w-0 flex-1">
                    <span className="block text-sm font-semibold leading-snug text-ink">{sc.title}</span>
                    <span className="mt-1 block text-xs text-ink-3">
                      <span className={`${agent.tone} font-medium`}>{agent.tag} </span>{sc.what}
                    </span>
                  </span>
                  <span className="shrink-0 text-ink-3 transition-transform duration-150 group-hover:translate-x-0.5 sm:mt-auto"><ArrowIcon /></span>
                </button>
              </li>
            );
          })}
        </ul>
      </section>
    </div>
  );
}

function Message({
  m,
  onPick,
  onSaveWatchlist,
  watchlistQueries,
  disabled,
  bought,
  onBought,
  onUndoBought,
}: {
  m: Msg;
  onPick: (t: string) => void;
  onSaveWatchlist: (f: Finance) => void;
  watchlistQueries: string[];
  disabled: boolean;
  bought: Purchase[];
  onBought: (b: Buy, opt: PayOption) => void;
  onUndoBought: (b: Buy) => void;
}) {
  if (m.agent === "user") {
    return (
      <div className="msg-in ml-auto max-w-[85%] rounded-[18px] rounded-br-md bg-ink px-4 py-2.5 text-[0.95rem] text-on-ink [overflow-wrap:anywhere]">
        <MentionText text={m.text} onInk />
      </div>
    );
  }
  const a = AGENTS[m.agent];
  return (
    // no frame around a bot turn (03/12: boxes in boxes); only the result cards below keep one
    <div className="msg-in flex gap-3">
      <Avatar agent={m.agent} />
      <div className="min-w-0 flex-1">
        <p className="mb-1 flex flex-wrap items-center gap-x-2 text-xs">
          <span className="font-semibold text-ink">{a.name}</span>
          {m.private && <span className="flex items-center gap-1 text-finance"><LockIcon /> chỉ mình bạn thấy</span>}
        </p>
        {m.headline ? (
          <>
            <p className="text-[0.95rem] font-medium leading-relaxed text-ink"><MentionText text={m.headline} /></p>
            {m.points && m.points.length > 0 && (
              <ul className="mt-1.5 flex flex-col gap-1 text-[0.95rem] leading-relaxed text-ink-2">
                {m.points.map((pt) => <li key={pt} className="flex gap-2"><span className="mt-[0.6rem] h-1 w-1 shrink-0 rounded-full bg-ink-3" /><span><MentionText text={pt} /></span></li>)}
              </ul>
            )}
          </>
        ) : (
          <p className="whitespace-pre-line text-[0.95rem] leading-relaxed text-ink">{m.text}</p>
        )}
        {m.options && m.options.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-2">
            {m.options.map((o) => (
              <button
                key={o}
                type="button"
                disabled={disabled}
                onClick={() => onPick(o)}
                className="rounded-full border border-ink-3/60 px-3.5 py-1.5 text-sm font-medium text-ink transition-colors duration-150 hover:border-ink hover:bg-paper-2 disabled:opacity-50"
              >
                {o}
              </button>
            ))}
          </div>
        )}
        {m.card && <DecisionCard c={m.card} onBuy={() => onPick("Chốt mua")} disabled={disabled} />}
        {m.buy && (
          <BuyCard b={m.buy} purchase={bought.find((x) => x.key === buyKey(m.buy!))} disabled={disabled}
            onBought={(opt) => onBought(m.buy!, opt)} onUndo={() => onUndoBought(m.buy!)} onWait={() => onPick("Lưu chờ nguội")} />
        )}
        {m.finance && (
          <FinancePanel
            f={m.finance}
            isSaved={Boolean(m.finance.item_query && watchlistQueries.includes(m.finance.item_query))}
            onSaveWatchlist={onSaveWatchlist}
            onPick={onPick}
            disabled={disabled}
          />
        )}
        {m.alternatives && m.alternatives.length > 0 && (
          <AlternativesBox alternatives={m.alternatives} maxBudget={m.max_budget} walletOk={m.wallet_ok} onPick={onPick}
            title={m.alt_title ? (m.outside_budget ? `${m.alt_title} · gần nhất, ngoài tầm giá` : m.alt_title) : undefined}
            disabled={disabled} />
        )}
        {m.listings && m.listings.length > 0 && <ListingsBox listings={m.listings} />}
      </div>
    </div>
  );
}

/** "Chốt mua" (03/12): where and how to buy, at most 2 checks before paying, one wallet line. Nothing is ordered here;
 * "Đã mua · trừ vào ví" is the user's own confirmation, with an undo. */
function BuyCard({ b, purchase, disabled, onBought, onUndo, onWait }: {
  b: Buy; purchase?: Purchase; disabled: boolean; onBought: (opt: PayOption) => void; onUndo: () => void; onWait: () => void;
}) {
  const [chosen, setChosen] = useState(b.chosen);
  const opt = b.options[chosen] ?? b.options[0];
  return (
    <article className="mt-3 overflow-hidden rounded-[var(--radius-card)] border border-rule bg-surface">
      <header className={`flex flex-wrap items-center gap-x-3 gap-y-1 border-b border-rule px-5 py-3 ${PILL.good.head}`}>
        <p className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-sm font-semibold ${PILL.good.pill}`}>
          <span aria-hidden className={`h-1.5 w-1.5 rounded-full ${PILL.good.dot}`} />Sẵn sàng mua
        </p>
        <p className="ml-auto max-w-full truncate text-xs text-ink-3">{b.name}</p>
      </header>
      <div className="flex flex-wrap items-end justify-between gap-3 px-5 py-4">
        <div className="min-w-0">
          <p className="text-xs text-ink-3">Mua ở</p>
          <p className="truncate font-semibold">{b.seller}</p>
          {b.price_is_reference && <p className="text-xs text-wait">giá thấy qua trang so sánh, cần xác nhận</p>}
        </div>
        <div className="text-right">
          <p className="tnum text-2xl font-semibold tracking-tight">{vnd(b.price)}</p>
          {b.url && <a href={b.url} target="_blank" rel="noopener noreferrer" className="mt-1 inline-flex items-center gap-1 whitespace-nowrap rounded-full border border-ink-3/60 px-2.5 py-1 text-xs font-medium text-ink transition-colors duration-150 hover:border-ink hover:bg-paper-2">{b.price_is_reference ? `Tìm trên ${b.seller}` : "Mở trang bán"} <span aria-hidden>↗</span></a>}
        </div>
      </div>
      <div className="px-5 pb-4">
        <p className="mb-1.5 text-xs font-medium text-ink-3">Cách trả</p>
        <div role="radiogroup" aria-label="Cách trả" className="grid grid-cols-2 gap-2">
          {b.options.map((o, i) => (
            <button key={o.key} type="button" role="radio" aria-checked={i === chosen} disabled={!!purchase} onClick={() => setChosen(i)}
              className={`rounded-[var(--radius-input)] px-3 py-2 text-left transition-[background-color,box-shadow] duration-150 disabled:cursor-default ${i === chosen ? "bg-raised ring-1 ring-wait/50" : "bg-paper-2 hover:bg-paper-3"}`}>
              <span className="block text-xs font-semibold text-ink">{o.label}</span>
              <span className="tnum mt-0.5 block text-[11px] text-ink-3">{o.line}</span>
            </button>
          ))}
        </div>
        {b.todo.length > 0 && (
          <>
            <p className="mb-1.5 mt-4 text-xs font-medium text-ink-3">Trước khi trả tiền</p>
            <ul className="flex flex-col gap-1.5 text-sm text-ink-2">
              {b.todo.map((t) => <li key={t} className="flex gap-2"><span className="mt-0.5 shrink-0 text-ink-3" aria-hidden><CheckIcon /></span>{t}</li>)}
            </ul>
          </>
        )}
        {opt.wallet && (
          <p className="mt-4 flex gap-2 text-sm text-ink-2">
            <span className="mt-0.5 shrink-0 text-finance" aria-hidden><LockIcon /></span><span>{opt.wallet}</span>
          </p>
        )}
      </div>
      <div className="flex flex-wrap items-center gap-2 border-t border-rule px-5 py-3">
        {purchase ? (
          <>
            <p className="tnum text-sm font-medium text-good">Đã trừ vào ví ✓ · {purchase.pay_now ? `${vnd(purchase.pay_now)} hôm nay` : `${vnd(purchase.bnpl)} đến hạn trước ngày lương`}</p>
            <button type="button" onClick={onUndo} className="text-xs text-ink-3 underline decoration-rule underline-offset-4 hover:text-ink">Hoàn tác</button>
          </>
        ) : (
          <>
            <button type="button" disabled={disabled} onClick={() => onBought(opt)}
              className="rounded-full bg-ink px-3.5 py-1.5 text-sm font-medium text-on-ink transition-opacity duration-150 hover:opacity-90 disabled:opacity-50">
              Đã mua · trừ vào ví
            </button>
            {opt.wallet && (
              <button type="button" disabled={disabled} onClick={onWait}
                className="rounded-full border border-ink-3/60 px-3.5 py-1.5 text-sm font-medium text-ink transition-colors duration-150 hover:border-ink hover:bg-paper-2 disabled:opacity-50">
                Lưu chờ nguội thay vì mua
              </button>
            )}
          </>
        )}
      </div>
    </article>
  );
}

/** The listings at a price the user asked about, by name, with the bot's reading and a link to check them. */
function ListingsBox({ listings }: { listings: Listing[] }) {
  return (
    <div className="mt-3 rounded-[var(--radius-card)] border border-rule bg-paper-2 px-3.5 py-3 text-xs">
      <ul className="flex flex-col gap-2">
        {listings.map((x, i) => (
          <li key={i} className="flex items-start justify-between gap-2 text-ink-2">
            <span className="min-w-0">
              <span className="block truncate font-medium text-ink" title={x.name}>{x.label || x.name}</span>
              <span className="block text-ink-3">
                <span className="tnum">{vnd(x.price)}</span> · {x.seller} ·{" "}
                <span className={x.kept ? "text-good" : "text-bad"}>{x.why}</span>
              </span>
            </span>
            {x.url && (
              <a href={x.url} target="_blank" rel="noopener noreferrer"
                className="shrink-0 text-ink-2 underline decoration-rule underline-offset-4 hover:decoration-ink-2">Xem</a>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}

// the engine's brand guess (shop.brand_of) as a name: jbl -> JBL, xiaomi -> Xiaomi; "" when it has none
const brandName = (b?: string) => (!b ? "" : b.length <= 3 ? b.toUpperCase() : b[0].toUpperCase() + b.slice(1));

function AlternativesBox({
  alternatives,
  maxBudget,
  walletOk,
  onPick,
  disabled,
  title: given,
}: {
  alternatives: Alternative[];
  maxBudget?: number | null;
  walletOk?: boolean | null;
  onPick: (t: string) => void;
  disabled: boolean;
  title?: string;
}) {
  // "vừa ngân sách" only when they fit: the lighter fallback list did not pass the wallet check (real retest 01/12)
  const title = given ?? (walletOk === false
    ? "Mẫu cùng loại rẻ hơn (vẫn chưa vừa tiền rảnh hiện tại)"
    : maxBudget ? `Gợi ý thay thế vừa ngân sách (≤ ${vnd(maxBudget)})` : "Gợi ý thay thế rẻ hơn");
  return (
    <div className="mt-3 rounded-[var(--radius-card)] border border-rule bg-paper-2 px-3.5 py-3 text-xs">
      <p className="mb-2 flex items-center justify-between gap-2 font-medium text-ink">
        <span>{title}</span>
        <span className="text-[11px] font-normal text-ink-3">Bấm tên món để xem chi tiết</span>
      </p>
      <ul className="flex flex-col gap-1.5">
        {alternatives.map((alt, idx) => (
          // two lines on a phone (name and seller, then price and actions): one line truncated the name to nothing
          <li key={idx} className="flex flex-wrap items-center justify-between gap-x-2 gap-y-0.5 text-ink-2 sm:flex-nowrap">
            <button
              type="button"
              disabled={disabled}
              onClick={() => onPick(alt.query)}
              title={`Xem chi tiết ${alt.name}`}
              className="group flex min-w-0 basis-full items-center gap-1.5 rounded-[6px] px-1.5 py-1 text-left transition-colors duration-150 hover:bg-paper-3 disabled:opacity-50 sm:flex-1 sm:basis-0"
            >
              <span className="min-w-0 truncate font-medium text-ink group-hover:underline group-hover:decoration-rule group-hover:underline-offset-4">
                {alt.label || alt.query}
              </span>
              <span className="min-w-0 max-w-[45%] shrink-0 truncate text-ink-3">· {alt.seller}</span>
            </button>
            <span className="ml-auto flex shrink-0 items-center gap-2 px-1.5 sm:px-0">
              <span className="tnum font-medium text-ink">
                {vnd(alt.price)}
                {alt.price_is_reference && <span className="text-ink-3" title="giá thấy qua trang so sánh, chưa xác nhận trên trang người bán">*</span>}
              </span>
              {alt.url && (
                <a
                  href={alt.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-ink-2 underline decoration-rule underline-offset-4 hover:decoration-ink-2"
                >
                  Xem
                </a>
              )}
              {/* "bỏ qua" is a rejection cue the engine's rules know; a bare "bỏ" is not (it would match "bổ sung") */}
              {brandName(alt.brand) && (
                <button
                  type="button"
                  disabled={disabled}
                  onClick={() => onPick(`Bỏ qua ${brandName(alt.brand)}, xem mẫu khác`)}
                  aria-label={`Bỏ qua ${brandName(alt.brand)}, xem mẫu khác`}
                  title={`Bỏ qua ${brandName(alt.brand)}, xem mẫu khác`}
                  className="rounded-full border border-rule px-2 py-0.5 text-[11px] text-ink-2 transition-colors duration-150 hover:border-ink-3 hover:bg-paper-3 disabled:opacity-50"
                >
                  Bỏ qua
                </button>
              )}
            </span>
          </li>
        ))}
      </ul>
      {alternatives.some((a) => a.price_is_reference) && (
        <p className="mt-2 text-[11px] text-ink-3">* giá thấy qua trang so sánh, chưa xác nhận trên trang người bán; bấm tên món để bot kiểm đủ các bước.</p>
      )}
    </div>
  );
}

function DecisionCard({ c, onBuy, disabled }: { c: Card; onBuy: () => void; disabled: boolean }) {
  const tone = VERDICT_PILL[c.final_verdict] ?? PILL.none;
  const rv = c.reviews;
  const labels = rv.labels ?? {};
  const total = (labels.TRUSTED_INFORMATIVE ?? 0) + (labels.LOW_INFO ?? 0) + (labels.SUSPICIOUS ?? 0);
  const quotes = [...(rv.complaints ?? []), ...(rv.praise ?? [])].slice(0, 3);
  // "Cần kiểm thêm: ..." is the yellow box; "Giá tốt nhất ...: <price> tại <seller>" is the price row above (02/12)
  const reasons = c.reasons.filter((r) => !r.startsWith("Cần kiểm thêm") && !r.startsWith("Giá tốt nhất"));
  // one reason on show; the rest, the sources and the steps are a tap away (Khoa 01/12: nobody reads it all)
  const topReasons = reasons.slice(0, 1);
  const extraReasons = reasons.slice(1);
  const missing = c.missing ?? [];
  const noData = c.final_verdict === "CHUA_DU_DU_LIEU";
  // the numbers of what is folded, so "Chi tiết" says what it holds (Khoa 02/12: "5/7 bước · 8 nơi bán · 4,5★")
  const ran = (c.steps ?? []).filter((s) => s.status !== "skip");
  const passed = ran.filter((s) => s.status === "pass").length;
  const stats = [
    ran.length > 0 && `${passed}/${ran.length} bước`,
    c.offers.length > 0 && `${c.offers.length} nơi bán`,
    rv.n > 0 && star(rv.weighted_avg ?? rv.raw_avg),
    c.caveats.length > 0 && `${c.caveats.length} lưu ý`,
  ].filter(Boolean).join(" · ");
  return (
    <article className="mt-3 overflow-hidden rounded-[var(--radius-card)] border border-rule bg-surface">
      <header className={`flex flex-wrap items-center gap-x-3 gap-y-1 border-b border-rule px-5 py-3 ${tone.head}`}>
        <p className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-sm font-semibold ${tone.pill}`}>
          <span aria-hidden className={`h-1.5 w-1.5 rounded-full ${tone.dot}`} />{c.final_verdict_vi}
        </p>
        <p className="text-xs text-ink-2">{noData ? "không đủ dữ liệu để chấm độ tin cậy" : `độ tin cậy ${c.confidence}`}</p>
        <p className="ml-auto max-w-full truncate text-xs text-ink-3">{c.display ?? c.query}</p>
      </header>

      {/* one line of why: the first missing piece, else the first reason; the full list is under "Chi tiết" */}
      {missing.length > 0 ? (
        <p className="flex gap-2 px-5 pt-3 text-sm text-ink-2">
          <span className="text-wait" aria-hidden><AlertIcon /></span>
          <span>Còn thiếu: {missing[0]}{missing.length > 1 && <span className="text-ink-3"> (và {missing.length - 1} điều khác)</span>}</span>
        </p>
      ) : null}

      {c.best && (
        <div className="flex flex-wrap items-end justify-between gap-3 px-5 py-4">
          <div className="min-w-0">
            <p className="text-xs text-ink-3">{c.final_verdict === "MUA_NGAY" ? "Nơi nên mua" : "Nơi bot chọn · đáng tin nhất"}</p>
            <p className="truncate font-semibold">{c.best.seller}</p>
            {c.best.price_is_reference && <p className="text-xs text-wait">giá thấy qua trang so sánh, cần xác nhận</p>}
          </div>
          <div className="text-right">
            <p className="tnum text-2xl font-semibold tracking-tight">{vnd(c.best.price)}</p>
            <div className="mt-1 flex flex-wrap justify-end gap-1.5">
              {c.best.url && <a href={c.best.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 whitespace-nowrap rounded-full border border-ink-3/60 px-2.5 py-1 text-xs font-medium text-ink transition-colors duration-150 hover:border-ink hover:bg-paper-2">{c.best.price_is_reference ? `Tìm trên ${c.best.seller}` : "Mở trang bán"} <span aria-hidden>↗</span></a>}
              {/* the user decides (03/12): no more advice after this, a ready-to-buy card */}
              <button type="button" onClick={onBuy} disabled={disabled}
                className="whitespace-nowrap rounded-full bg-ink px-3 py-1 text-xs font-semibold text-on-ink transition-opacity duration-150 hover:opacity-90 disabled:opacity-50">
                Chốt mua
              </button>
            </div>
          </div>
        </div>
      )}

      {missing.length === 0 && topReasons.length > 0 && (
        <p className="border-t border-rule px-5 py-2.5 text-sm text-ink-2">{topReasons[0]}</p>
      )}
      <Disclosure title={`Chi tiết${stats ? ` · ${stats}` : ""}`}>
      <div className="-mx-5 -mb-5">
      {missing.length > 0 && (
        <div className="border-t border-rule px-5 py-3 text-sm text-ink-2">
          <p className="text-xs font-medium text-ink">Bot chưa kết luận chắc vì còn thiếu:</p>
          <ul className="mt-1 flex flex-col gap-0.5">
            {missing.map((m) => <li key={m} className="flex gap-2"><span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-wait" />{m}</li>)}
          </ul>
          {(c.next_checks ?? []).length > 0 && (
            <>
              <p className="mt-2 text-xs font-medium text-ink">Bạn có thể tự kiểm trước khi trả tiền:</p>
              <ol className="mt-1 flex list-decimal flex-col gap-0.5 pl-5">
                {(c.next_checks ?? []).map((n) => <li key={n}>{n}.</li>)}
              </ol>
            </>
          )}
        </div>
      )}
      {!(c.steps && c.steps.length > 0) && <Sources coverage={c.coverage} at={c.fetched_at} />}
      {c.steps && c.steps.length > 0 && <EvidenceTrail steps={c.steps} sources={<Sources coverage={c.coverage} at={c.fetched_at} inline />} />}
      {(extraReasons.length > 0 || c.caveats.length > 0) && (
        <Disclosure
          title={c.caveats.length > 0 ? `Lưu ý quan trọng (${c.caveats.length})` : "Xem thêm chi tiết"}
          defaultOpen={c.final_verdict === "KHONG_MUA"}
        >
          {extraReasons.length > 0 && (
            <ul className="mb-2 flex flex-col gap-1 text-sm text-ink-2">
              {extraReasons.map((r) => <li key={r} className="flex gap-2"><span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-ink-3" />{r}</li>)}
            </ul>
          )}
          {c.caveats.length > 0 && (
            <div className="rounded-[10px] bg-paper-2 px-3 py-2 text-xs text-ink-2">
              <ul className="flex flex-col gap-1">{c.caveats.map((r) => <li key={r}>{r}</li>)}</ul>
            </div>
          )}
        </Disclosure>
      )}
      <Disclosure title={`So giá ${c.offers.length} nơi bán đúng sản phẩm`}>
        <table className="tnum w-full table-fixed text-sm">
          <thead className="text-left text-xs text-ink-3">
            <tr><th className="pb-1 font-normal">Nơi bán</th><th className="w-28 pb-1 text-right font-normal">Giá</th><th className="w-14 pb-1 text-right font-normal">Độ tin</th></tr>
          </thead>
          <tbody>
            {c.offers.map((o, i) => (
              <tr key={i} className="border-t border-rule">
                <td className="truncate py-1.5" title={o.name}>
                  {o.url
                    ? <a href={o.url} target="_blank" rel="noopener noreferrer" className="underline decoration-rule underline-offset-4 hover:decoration-ink-2">{o.seller}</a>
                    : o.seller}
                  {o.price_flag && <span className="ml-1 text-xs text-bad">· {o.price_flag}</span>}
                </td>
                <td className="py-1.5 text-right">{vnd(o.price)}{o.price_is_reference && <span className="text-ink-3">*</span>}</td>
                <td className="py-1.5 text-right text-ink-2">{o.trust}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {/* the footnote only when a row carries the star (it showed under every table before 01/12 evening) */}
        {c.offers.some((o) => o.price_is_reference) && (
          <p className="mt-2 text-xs text-ink-3">* giá thấy qua trang so sánh, chưa xác nhận trên trang người bán.</p>
        )}
        {c.excluded.length > 0 && (
          <>
            <p className="mt-4 text-xs font-medium text-ink">Đã loại {c.excluded.length} tin</p>
            <ul className="mt-1 flex flex-col gap-1.5 text-xs text-ink-3">
              {c.excluded.map((x, i) => (
                <li key={i} className="flex items-start justify-between gap-2">
                  <span className="min-w-0">
                    <span className="block truncate text-ink-2" title={x.name}>{x.name}</span>
                    <span className="block"><span className="tnum">{vnd(x.price)}</span> · {x.seller} · {x.why}</span>
                  </span>
                  {x.url && (
                    <a href={x.url} target="_blank" rel="noopener noreferrer"
                      className="shrink-0 underline decoration-rule underline-offset-4 hover:decoration-ink-2">Xem</a>
                  )}
                </li>
              ))}
            </ul>
          </>
        )}
      </Disclosure>

      {rv.n > 0 && (
        <Disclosure title={`Review ${star(rv.raw_avg)} còn ${star(rv.weighted_avg)} sau khi lọc · ${rv.n} đánh giá`}>
          {total > 0 && (
            <>
              <div className="flex h-2 overflow-hidden rounded-full bg-paper-3" aria-hidden>
                <div className="bg-good" style={{ width: `${((labels.TRUSTED_INFORMATIVE ?? 0) / total) * 100}%` }} />
                <div className="bg-ink-3" style={{ width: `${((labels.LOW_INFO ?? 0) / total) * 100}%` }} />
                <div className="bg-bad" style={{ width: `${((labels.SUSPICIOUS ?? 0) / total) * 100}%` }} />
              </div>
              <p className="tnum mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-2">
                <span><span className="mr-1 inline-block h-2 w-2 rounded-full bg-good" />Có thông tin {labels.TRUSTED_INFORMATIVE ?? 0}</span>
                <span><span className="mr-1 inline-block h-2 w-2 rounded-full bg-ink-3" />Ít thông tin {labels.LOW_INFO ?? 0}</span>
                <span><span className="mr-1 inline-block h-2 w-2 rounded-full bg-bad" />Khả nghi {labels.SUSPICIOUS ?? 0}</span>
              </p>
            </>
          )}
          {c.review_list && c.review_list.length > 0 ? <ReviewList items={c.review_list} total={rv.n} /> : quotes.map((q, i) => (
            <blockquote key={i} className="mt-3 rounded-[10px] bg-paper-2 px-3 py-2 text-sm text-ink-2">
              <span className="tnum mr-1 text-xs font-medium text-ink">{q.rating}★</span>“{q.quote}”
            </blockquote>
          ))}
        </Disclosure>
      )}
      </div>
      </Disclosure>
    </article>
  );
}

const REVIEW_LABEL_VI: Record<string, string> = { TRUSTED_INFORMATIVE: "Có thông tin", LOW_INFO: "Ít thông tin", SUSPICIOUS: "Khả nghi" };
const REVIEW_PAGE = 5;

function ReviewList({ items, total }: { items: ReviewItem[]; total: number }) {
  const [filter, setFilter] = useState("all");
  const [shown, setShown] = useState(REVIEW_PAGE);
  const all: [string, string, number][] = [
    ["all", "Tất cả", items.length],
    ...[1, 2, 3, 4, 5].map((s): [string, string, number] => [String(s), `${s}★`, items.filter((i) => i.rating === s).length]),
    ["SUSPICIOUS", "Khả nghi", items.filter((i) => i.label === "SUSPICIOUS").length],
  ];
  const filters = all.filter(([key, , n]) => key === "all" || n > 0);
  const list = items.filter((i) => filter === "all" || (filter === "SUSPICIOUS" ? i.label === "SUSPICIOUS" : i.rating === Number(filter)));
  return (
    <div className="mt-3">
      <div className="flex flex-wrap gap-1.5" role="group" aria-label="Lọc đánh giá">
        {filters.map(([key, label, n]) => (
          <button key={key} type="button" aria-pressed={filter === key}
            onClick={() => { setFilter(key); setShown(REVIEW_PAGE); }}
            className={`tnum rounded-full border px-2.5 py-1 text-xs transition-colors duration-150 ${filter === key ? "border-ink bg-ink text-paper" : "border-rule text-ink-2 hover:bg-paper-2"}`}>
            {label} ({n})
          </button>
        ))}
      </div>
      {items.length < total && (
        <p className="mt-2 text-xs text-ink-3">Có {items.length}/{total} đánh giá viết thành lời; số còn lại chỉ chấm sao{items.length >= 40 /* engine REVIEW_LIST_MAX */ ? " hoặc cũ hơn" : ""}.</p>
      )}
      {list.slice(0, shown).map((r, i) => (
        <blockquote key={i} className="mt-3 rounded-[10px] bg-paper-2 px-3 py-2 text-sm text-ink-2">
          <span className="tnum mr-1 text-xs font-medium text-ink">{r.rating}★</span>“{r.quote}”
          <span className="mt-1 flex flex-wrap gap-x-2 text-xs text-ink-3">
            {r.source && <span>{SOURCE_VI[r.source] ?? r.source}</span>}
            {r.date && <span className="tnum">{r.date.slice(8, 10)}/{r.date.slice(5, 7)}/{r.date.slice(0, 4)}</span>}
            {r.purchased && <span>Đã mua</span>}
            <span className={r.label === "SUSPICIOUS" ? "text-bad" : undefined}>{REVIEW_LABEL_VI[r.label] ?? r.label}</span>
            {r.url && <a href={r.url} target="_blank" rel="noopener noreferrer" className="underline underline-offset-2 hover:text-ink">Xem trên {r.source ? SOURCE_VI[r.source] ?? r.source : "trang bán"} ↗</a>}
          </span>
        </blockquote>
      ))}
      {list.length > shown && (
        <button type="button" onClick={() => setShown((n) => n + 10)}
          className="mt-3 text-sm font-medium text-ink underline underline-offset-2 hover:text-ink-2">
          Xem thêm {Math.min(10, list.length - shown)} đánh giá
        </button>
      )}
    </div>
  );
}

// same names as engine evidence.SOURCE_VI ("retail" = the retailers' own product pages, retail/pages.py, 01/12)
const SOURCE_VI: Record<string, string> = {
  tiki: "Tiki", nguyenkim: "Nguyễn Kim", websosanh: "websosanh", shopee: "Shopee", lazada: "Lazada",
  retail: "trang các chuỗi bán lẻ", cellphones: "CellphoneS", fptshop: "FPT Shop", dienmayxanh: "Điện Máy Xanh",
  thegioididong: "Thế Giới Di Động", viettelstore: "Viettel Store", hoanghamobile: "Hoàng Hà Mobile", phongvu: "Phong Vũ",
  mediamart: "MediaMart",
};
const STEP_TONE: Record<StepStatus, { fg: string; label: string }> = {
  pass: { fg: "text-good", label: "có bằng chứng" },
  warn: { fg: "text-wait", label: "bằng chứng còn yếu" },
  fail: { fg: "text-bad", label: "không có bằng chứng" },
  skip: { fg: "text-ink-3", label: "không chạy" },
};
const when = (at: string) => `${at.slice(11, 16)} ${at.slice(8, 10)}/${at.slice(5, 7)}`;

function Sources({ coverage, at, inline = false }: { coverage: Card["coverage"]; at?: string; inline?: boolean }) {
  const entries = Object.entries(coverage);
  const read = entries.filter(([, v]) => (v.status === "ok" || v.status === "stale") && (v.n ?? 0) > 0);
  const none = entries.filter(([, v]) => !((v.status === "ok" || v.status === "stale") && (v.n ?? 0) > 0)).map(([k]) => SOURCE_VI[k] ?? k);
  return (
    <p className={`tnum text-xs text-ink-3 ${inline ? "mb-3" : "border-b border-rule px-5 py-2"}`}>
      Đã quét {read.map(([k, v]) => `${SOURCE_VI[k] ?? k} ${v.n ?? 0}${v.status === "stale" && v.stale_from ? ` (bản lúc ${when(v.stale_from)})` : ""}`).join(" · ") || "chưa nguồn nào"}
      {none.length > 0 && <> · chưa có tin từ {none.join(", ")}</>}
      {at && <> · dữ liệu lúc {when(at)}</>}
    </p>
  );
}

function StepIcon({ status }: { status: StepStatus }) {
  if (status === "pass") return <CheckIcon />;
  if (status === "skip") return <svg {...svg}><path d="M7 12h10" /></svg>;
  return <AlertIcon />;
}

function EvidenceTrail({ steps, sources }: { steps: Step[]; sources?: ReactNode }) {
  const ran = steps.filter((s) => s.status !== "skip");
  const passed = ran.filter((s) => s.status === "pass").length;
  const weak = ran.length - passed;
  return (
    <Disclosure title={`Bước đã kiểm: ${passed}/${ran.length} có bằng chứng${weak ? `, ${weak} cần xem` : ""}`}>
      {sources}
      <ol className="-mx-1 flex flex-col">
        {steps.map((s, i) => (
          <li key={s.key} className="relative flex gap-3 px-1 pb-3">
            {i < steps.length - 1 && <span className="absolute left-[0.6rem] top-6 bottom-0 w-px bg-rule" aria-hidden />}
            <span className={`relative mt-0.5 shrink-0 ${STEP_TONE[s.status].fg}`} aria-label={STEP_TONE[s.status].label} title={STEP_TONE[s.status].label}>
              <StepIcon status={s.status} />
            </span>
            <div className="min-w-0 flex-1">
              <p className="text-sm"><span className="font-medium text-ink">{s.title}</span> <span className={`text-xs ${STEP_TONE[s.status].fg}`}>· {STEP_TONE[s.status].label}</span></p>
              <p className="mt-0.5 text-sm leading-relaxed text-ink-2">{s.summary}</p>
              {(s.evidence.length > 0 || s.rule) && (
                <details className="group/ev mt-1">
                  <summary className="cursor-pointer list-none text-xs text-ink-3 underline decoration-rule underline-offset-4 hover:text-ink-2">
                    Xem bằng chứng{s.evidence.length > 0 ? ` (${s.evidence.length})` : ""} và luật
                  </summary>
                  <ul className="mt-1.5 flex flex-col gap-1 rounded-[10px] bg-paper-2 px-3 py-2 text-xs text-ink-2">
                    {s.evidence.map((e, j) => (
                      <li key={j} className="flex flex-wrap gap-x-1.5">
                        <span className="text-ink-3">{e.label}:</span>
                        <span className="min-w-0 break-words text-ink">{e.value}</span>
                        {e.source && <span className="text-ink-3">· {SOURCE_VI[e.source] ?? e.source}</span>}
                        {e.as_of && <span className="tnum text-ink-3">· {when(e.as_of)}</span>}
                        {e.url && <a href={e.url} target="_blank" rel="noopener noreferrer" className="text-ink-2 underline decoration-rule underline-offset-4 hover:decoration-ink-2">mở</a>}
                      </li>
                    ))}
                    {s.rule && <li className="mt-1 border-t border-rule pt-1.5 text-ink-3">Luật: {s.rule}</li>}
                  </ul>
                </details>
              )}
            </div>
          </li>
        ))}
      </ol>
    </Disclosure>
  );
}

function FinanceCheckRow({ c }: { c: Check }) {
  return (
    <li className="flex gap-3 px-5 py-2.5">
      <span className={`mt-0.5 shrink-0 ${c.ok ? "text-good" : "text-wait"}`} aria-label={c.ok ? "đạt" : "cần cân nhắc"}>
        {c.ok ? <CheckIcon /> : <AlertIcon />}
      </span>
      <div className="min-w-0 flex-1">
        <p className="flex flex-wrap justify-between gap-x-3 text-sm">
          <span className="font-medium">{CHECK_VI[c.key] ?? c.key}</span>
          <span className="tnum ml-auto text-right text-ink-2">{c.value}</span>
        </p>
        {/* the calculation is a tap away: the name and the number are what people read (Khoa 01/12) */}
        <details className="mt-0.5">
          <summary className="cursor-pointer list-none text-xs text-ink-3 underline decoration-rule underline-offset-4 hover:text-ink-2">Cách tính</summary>
          <p className="mt-0.5 text-xs leading-relaxed text-ink-3">{c.detail}</p>
        </details>
      </div>
    </li>
  );
}

function FinancePanel({
  f,
  isSaved,
  onSaveWatchlist,
  onPick,
  disabled,
}: {
  f: Finance;
  isSaved: boolean;
  onSaveWatchlist: (f: Finance) => void;
  onPick: (t: string) => void;
  disabled: boolean;
}) {
  const tone = VERDICT_PILL[f.verdict] ?? PILL.wait;
  const canWatchlist = Boolean(f.item_query && (f.verdict !== "MUA_DUOC" || (f.cooling_days ?? 0) > 0));
  const failing = f.checks.filter((c) => !c.ok);
  // "· ảnh hưởng mục tiêu tiết kiệm" (03/12); the cooling-off check is the verdict and the save button already
  const affected = failing.slice(1).filter((c) => c.key !== "impulse");
  const safe = Math.max(0, f.safe_to_spend ?? 0);
  // one line of why (Khoa 02/12): free cash short of what leaves today, else the first check that failed
  const why = failing[0]?.key === "safe_to_spend" && (f.pay_now ?? 0) > safe
    ? `Tiền rảnh đến ngày lương ${vnd(safe)}, thiếu ${vnd((f.pay_now ?? 0) - safe)} cho khoản trả hôm nay`
    // "Hạn mức Đồ công nghệ còn 893.000đ, món 6.190.000đ", not "Quỹ hưởng thụ tháng này: Đồ công nghệ: còn ..." (02/12)
    : failing[0]?.key === "wants_budget"
      ? (failing[0].value.includes(":") ? `Hạn mức ${failing[0].value.replace(":", "")}` : `Quỹ hưởng thụ tháng này ${failing[0].value}`) + `, món ${vnd(f.price)}`
    : failing[0] ? `${CHECK_VI[failing[0].key] ?? failing[0].key}: ${failing[0].value}`
    : `Đạt cả ${f.checks.length} phép kiểm · tiền rảnh đến ngày lương ${vnd(safe)}`;
  const ordered = [...failing, ...f.checks.filter((c) => c.ok)];
  return (
    <article className="mt-3 overflow-hidden rounded-[var(--radius-card)] border border-rule bg-surface">
      <header className={`flex flex-wrap items-center gap-x-3 gap-y-1 border-b border-rule px-5 py-3 ${tone.head}`}>
        <p className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-sm font-semibold ${tone.pill}`}>
          <span aria-hidden className={`h-1.5 w-1.5 rounded-full ${tone.dot}`} />{f.verdict_vi}
        </p>
        <p className="tnum text-xs text-ink-2">món {vnd(f.price)}</p>
        <p className="ml-auto max-w-full truncate text-xs text-ink-3">
          {f.strategy_vi ? `${f.strategy_vi} · ` : ""}{shortName(f.persona)}
        </p>
      </header>
      <p className="flex gap-2 px-5 py-2.5 text-sm text-ink-2">
        <span className={failing.length ? "text-wait" : "text-good"} aria-hidden>{failing.length ? <AlertIcon /> : <CheckIcon />}</span>
        <span>
          {f.plan && <span className="block font-medium text-ink">{f.plan.method} {f.plan.months} tháng: khoảng {f.plan.per_month}/tháng · phí {f.plan.fee_total}</span>}
          {why}
          {affected.length > 0 && (
            <span className="text-ink-3"> · ảnh hưởng {affected.map((c) => CHECK_SHORT[c.key] ?? c.key).join(", ")}</span>
          )}
        </span>
      </p>
      <Disclosure title={`Xem ${f.checks.length} phép kiểm${failing.length ? ` · ${failing.length} cần cân nhắc` : ""}${f.actions.length ? " · nên làm" : ""}`}>
        <ul className="-mx-5 divide-y divide-rule border-t border-rule">
          {ordered.map((c) => <FinanceCheckRow key={c.key} c={c} />)}
        </ul>
        {f.actions.length > 0 && (
          <div className="-mx-5 -mb-5 border-t border-rule px-5 py-3">
            <p className="mb-1.5 text-xs font-medium text-ink">Nên làm</p>
            <ul className="flex flex-col gap-1 text-sm text-ink-2">{f.actions.map((a) => <li key={a} className="flex gap-2"><span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-finance" />{a}</li>)}</ul>
          </div>
        )}
      </Disclosure>
      {/* what to do next, where the eye ends up after reading the panel (02/12: the save button was an 11px pill
          next to "Nên làm" and "Tìm mẫu rẻ hơn" sat under the input) */}
      {(canWatchlist || f.verdict !== "MUA_DUOC") && (
        <div className="flex flex-wrap gap-2 border-t border-rule px-5 py-3">
          {canWatchlist && (
            <button
              type="button"
              disabled={isSaved}
              onClick={() => onSaveWatchlist(f)}
              className={`rounded-full px-3.5 py-1.5 text-sm font-medium transition-colors duration-150 ${
                isSaved ? "border border-rule text-ink-3" : "bg-finance text-on-ink hover:opacity-90"
              }`}
            >
              {isSaved ? "Đã lưu chờ nguội ✓" : "Lưu chờ nguội"}
            </button>
          )}
          {f.verdict !== "MUA_DUOC" && (
            <button
              type="button"
              disabled={disabled}
              onClick={() => onPick("Tìm mẫu khác rẻ hơn")}  // a model, not this one elsewhere: no question back
              className="rounded-full border border-ink-3/60 px-3.5 py-1.5 text-sm font-medium text-ink transition-colors duration-150 hover:border-ink hover:bg-paper-2 disabled:opacity-50"
            >
              Tìm mẫu vừa ví hơn
            </button>
          )}
        </div>
      )}
    </article>
  );
}

// key/name, not id/label: engine/tests/test_labels.py reads {id, label} pairs in this file as wallet strategies
const ABOUT_TABS = [
  { key: "overview", name: "Tổng quan" },
  { key: "ai", name: "AI & giới hạn" },
  { key: "data", name: "Nguồn dữ liệu" },
  { key: "rules", name: "Cách bot quyết định" },
  { key: "privacy", name: "Dữ liệu của bạn" },
] as const;
type AboutTab = (typeof ABOUT_TABS)[number]["key"];

/** Minh bạch in tabs (Khoa 02/12): one topic at a time instead of one long scroll. Tabs follow the WAI-ARIA pattern:
 * arrow keys move between them, Home/End jump to the ends, only the selected tab is in the Tab order. */
function AboutModal({ about, onClose }: { about: About | null; onClose: () => void }) {
  const [tab, setTab] = useState<AboutTab>("overview");
  const body = useRef<HTMLDivElement>(null);
  const tabRefs = useRef<Record<string, HTMLButtonElement | null>>({});
  const h = "mb-2 text-xs font-semibold uppercase tracking-wide text-ink-3";
  const sub = "mb-1 mt-4 text-sm font-medium text-ink first:mt-0";
  const bullets = (items: string[]) => (
    <ul className="flex flex-col gap-1.5 text-sm leading-relaxed text-ink-2">
      {items.map((t) => <li key={t} className="flex gap-2"><span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-ink-3" />{t}</li>)}
    </ul>
  );
  const groups = (gs: AboutGroup[]) => gs.map((g) => <div key={g.title}><p className={sub}>{g.title}</p>{bullets(g.items)}</div>);
  const pick = (id: AboutTab, focus = false) => {
    setTab(id);
    body.current?.scrollTo({ top: 0 });
    if (focus) tabRefs.current[id]?.focus();
  };
  const onKey = (e: React.KeyboardEvent) => {
    const i = ABOUT_TABS.findIndex((t) => t.key === tab);
    const to = e.key === "ArrowRight" ? (i + 1) % ABOUT_TABS.length
      : e.key === "ArrowLeft" ? (i - 1 + ABOUT_TABS.length) % ABOUT_TABS.length
      : e.key === "Home" ? 0 : e.key === "End" ? ABOUT_TABS.length - 1 : -1;
    if (to < 0) return;
    e.preventDefault();
    pick(ABOUT_TABS[to].key, true);
  };
  return (
    <Modal labelledBy="about-title" onClose={onClose} className="max-h-[86dvh] max-w-2xl">
      <div className="flex max-h-[86dvh] flex-col">
        <header className="flex items-start justify-between gap-3 px-5 pt-4 pb-3">
          <div className="min-w-0">
            <h2 id="about-title" className="text-base font-semibold text-ink">Minh bạch</h2>
            <p className="mt-1 text-sm leading-relaxed text-ink-2">{about?.product ?? "Đang tải..."}</p>
          </div>
          <button type="button" onClick={onClose} aria-label="Đóng" className="shrink-0 rounded-full border border-rule px-2.5 py-1 text-xs text-ink-2 hover:bg-paper-2">Đóng</button>
        </header>
        {about && (
          <>
            <div role="tablist" aria-label="Các mục Minh bạch" onKeyDown={onKey}
              className="flex shrink-0 gap-1 overflow-x-auto border-b border-rule px-4 [scrollbar-width:none]">
              {ABOUT_TABS.map((t) => (
                <button
                  key={t.key}
                  ref={(el) => { tabRefs.current[t.key] = el; }}
                  type="button"
                  role="tab"
                  id={`about-tab-${t.key}`}
                  aria-selected={tab === t.key}
                  aria-controls="about-panel"
                  tabIndex={tab === t.key ? 0 : -1}
                  onClick={() => pick(t.key)}
                  className={`-mb-px shrink-0 whitespace-nowrap border-b-2 px-2.5 py-2 text-sm transition-colors duration-150 ${
                    tab === t.key ? "border-ink font-medium text-ink" : "border-transparent text-ink-3 hover:text-ink-2"
                  }`}
                >
                  {t.name}
                </button>
              ))}
            </div>
            <div ref={body} id="about-panel" role="tabpanel" aria-labelledby={`about-tab-${tab}`} tabIndex={0}
              className="min-h-0 overflow-y-auto overscroll-contain px-5 py-4">
              {tab === "overview" && (
                <>
                  <p className={h}>Vì sao nên dùng</p>
                  {bullets(about.why_use)}
                  <p className={`${h} mt-5`}>Ý nghĩa 6 nhãn kết luận</p>
                  <table className="w-full text-sm">
                    <tbody>
                      {about.verdicts.map((v) => (
                        <tr key={v.verdict} className="border-t border-rule first:border-t-0">
                          <td className="w-36 py-1.5 pr-3 align-top font-medium text-ink">{v.verdict}</td>
                          <td className="py-1.5 text-ink-2">{v.meaning}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </>
              )}
              {tab === "ai" && (
                <>
                  <p className={h}>Vai trò của AI</p>
                  <p className="mb-1.5 text-sm font-medium text-ink">{about.ai.on ? `AI đang bật (${about.ai.model}).` : "AI đang tắt: lời trả lời là câu mẫu."}</p>
                  {bullets(about.ai.points)}
                  <p className={`${h} mt-5`}>Giới hạn</p>
                  {bullets(about.limits)}
                </>
              )}
              {tab === "data" && (<><p className={h}>Dữ liệu lấy từ đâu</p>{groups(about.data.groups)}</>)}
              {tab === "rules" && (
                <>
                  <p className={h}>Bot quyết định thế nào</p>
                  {groups(about.rules.map((r) => ({ title: r.step, items: r.items })))}
                </>
              )}
              {tab === "privacy" && (
                <>
                  <p className={h}>Dữ liệu của bạn đi đâu</p>
                  <p className={sub}>Gửi ra ngoài</p>
                  {about.privacy.sent.length > 0 ? (
                    <ul className="flex flex-col gap-1.5 text-sm leading-relaxed text-ink-2">
                      {about.privacy.sent.map((x) => <li key={x.to} className="flex gap-2"><span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-ink-3" /><span><span className="font-medium text-ink">{x.to}</span> ({x.why}): {x.what}</span></li>)}
                    </ul>
                  ) : <p className="text-sm text-ink-2">{about.privacy.nothing_sent}</p>}
                  <p className={sub}>Lưu trữ</p>
                  {bullets(about.privacy.stored)}
                  <p className="mt-4 text-sm font-medium text-ink">{about.privacy.advice}</p>
                </>
              )}
            </div>
          </>
        )}
      </div>
    </Modal>
  );
}

function Disclosure({ title, defaultOpen = false, children }: { title: string; defaultOpen?: boolean; children: ReactNode }) {
  return (
    <details className="group border-t border-rule" open={defaultOpen}>
      <summary className="flex cursor-pointer list-none items-center justify-between gap-3 px-5 py-3 text-sm font-medium transition-colors duration-150 hover:bg-paper-2">
        <span className="min-w-0 truncate">{title}</span>
        <span className="shrink-0 text-ink-3 transition-transform duration-150 group-open:rotate-90"><ArrowIcon /></span>
      </summary>
      <div className="px-5 pb-5">{children}</div>
    </details>
  );
}

function MentionText({ text, onInk = false }: { text: string; onInk?: boolean }) {
  return (
    <>
      {text.split(/(@[\p{L}\w]+)/u).map((part, i) =>
        TAGS.has(part.toLowerCase())
          ? <span key={i} className={onInk ? "font-semibold underline decoration-1 underline-offset-2" : "font-medium text-advisor"}>{part}</span>
          : part,
      )}
    </>
  );
}

function Avatar({ agent, size = "md", ring = false }: { agent: AgentId; size?: "sm" | "md"; ring?: boolean }) {
  const a = AGENTS[agent];
  return (
    <span className={`flex shrink-0 items-center justify-center rounded-full ${a.soft} ${a.tone} ${size === "sm" ? "h-7 w-7" : "h-9 w-9"} ${ring ? "ring-2 ring-paper" : ""}`} aria-hidden>
      <a.Icon />
    </span>
  );
}

function modelName(id: string) {
  // claude-haiku-5-5 -> Claude Haiku 5.5
  const words = id.split("-");
  const digits = words.filter((w) => /^\d+$/.test(w));
  return [...words.filter((w) => !/^\d+$/.test(w)).map((w) => w[0].toUpperCase() + w.slice(1)), digits.join(".")].join(" ").trim();
}

function untilDay(dom: number) {
  const t = new Date();
  if (t.getDate() <= dom) return dom - t.getDate();
  const next = new Date(t.getFullYear(), t.getMonth() + 1, Math.min(dom, 28));
  const today = new Date(t.getFullYear(), t.getMonth(), t.getDate());
  return Math.round((next.getTime() - today.getTime()) / 864e5);
}

const svg = { width: 16, height: 16, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: 1.7, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };
function BagIcon() { return <svg {...svg}><path d="M5 8h14l-1 12H6L5 8Z" /><path d="M9 8a3 3 0 0 1 6 0" /></svg>; }
function WalletIcon() { return <svg {...svg}><path d="M4 7.5A1.5 1.5 0 0 1 5.5 6H18v3" /><path d="M4 7.5V17a1.5 1.5 0 0 0 1.5 1.5H20V9H5.5A1.5 1.5 0 0 1 4 7.5Z" /><circle cx="16" cy="13.75" r="1" fill="currentColor" /></svg>; }
const thin = { ...svg, strokeWidth: 1.5 };
function CapIcon() { return <svg {...thin}><path d="M21.42 10.92a1 1 0 0 0-.02-1.84L12.83 5.18a2 2 0 0 0-1.66 0L2.6 9.08a1 1 0 0 0 0 1.83l8.57 3.91a2 2 0 0 0 1.66 0z" /><path d="M22 10v6" /><path d="M6 12.5V16a6 3 0 0 0 12 0v-3.5" /></svg>; }
function BriefcaseIcon() { return <svg {...thin}><path d="M16 20V4a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16" /><rect width="20" height="14" x="2" y="6" rx="2" /></svg>; }
function HomeIcon() { return <svg {...thin}><path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8" /><path d="M3 10a2 2 0 0 1 .71-1.53l7-6a2 2 0 0 1 2.58 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" /></svg>; }
function ShieldIcon() { return <svg {...thin}><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z" /></svg>; }
function ScaleIcon() { return <svg {...thin}><path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z" /><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z" /><path d="M7 21h10" /><path d="M12 3v18" /><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2" /></svg>; }
function SlidersIcon() { return <svg {...thin}><path d="M21 4h-7M10 4H3M21 12h-9M8 12H3M21 20h-5M12 20H3M14 2v4M8 10v4M16 18v4" /></svg>; }
function ShieldCheckIcon() { return <svg {...thin}><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z" /><path d="m9 12 2 2 4-4" /></svg>; }
function PanelCloseIcon() { return <svg {...thin}><rect width="18" height="18" x="3" y="3" rx="2" /><path d="M9 3v18" /><path d="m16 15-3-3 3-3" /></svg>; }
function PanelOpenIcon() { return <svg {...thin}><rect width="18" height="18" x="3" y="3" rx="2" /><path d="M9 3v18" /><path d="m14 9 3 3-3 3" /></svg>; }
function LockIcon() { return <svg {...svg} width={12} height={12}><rect x="5" y="11" width="14" height="9" rx="2" /><path d="M8 11V8a4 4 0 0 1 8 0v3" /></svg>; }
function CheckIcon() { return <svg {...svg}><path d="m5 12.5 4.5 4.5L19 7.5" /></svg>; }
function AlertIcon() { return <svg {...svg}><path d="M12 8v5" /><circle cx="12" cy="16.5" r="0.6" fill="currentColor" /><path d="M10.3 4.3 2.6 18a2 2 0 0 0 1.7 3h15.4a2 2 0 0 0 1.7-3L13.7 4.3a2 2 0 0 0-3.4 0Z" /></svg>; }
function ArrowIcon() { return <svg {...svg}><path d="M9 6l6 6-6 6" /></svg>; }
function SendIcon() { return <svg {...svg}><path d="M5 12h13" /><path d="m13 6 6 6-6 6" /></svg>; }
function Mark() {
  return (
    // Veribuy (Verify + Buy): a bag with a check; public/logo.png is new_logo.png at 256px
    <Image src="/logo.png" alt="" width={36} height={36} priority className="h-9 w-9 shrink-0 rounded-[10px]" aria-hidden />
  );
}
