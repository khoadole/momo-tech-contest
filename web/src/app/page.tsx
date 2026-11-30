"use client";

import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";

type Offer = { seller: string; name: string; price: number; url?: string; trust: number; price_is_reference?: boolean; price_flag?: string | null };
type Card = {
  final_verdict: string; final_verdict_vi: string; query: string; confidence: string; best: Offer | null;
  offers: Offer[]; excluded: { name: string; seller: string; price: number; why: string }[];
  reasons: string[]; caveats: string[]; fetched_at?: string;
  coverage: Record<string, { status: string; n?: number }>;
  reviews: { n: number; raw_avg?: number; weighted_avg?: number | null;
  labels?: Record<string, number>; complaints?: { rating: number;
  quote: string }[];
  praise?: { rating: number; quote: string }[] };
  category?: string; alternatives?: Alternative[];
};
type Check = { key: string; ok: boolean; value: string; detail: string };
type Finance = {
  verdict: string; verdict_vi: string; price: number;
  persona: string; checks: Check[]; actions: string[];
  strategy?: StrategyId; strategy_vi?: string; max_budget?: number | null;
  work_hours?: number; cooling_days?: number; is_essential?: boolean;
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
  max_budget?: number | null;
};
type Persona = { 
  name: string; income: number; payday: number;
  balance: number; goal: { name: string; target: number;
  saved: number; monthly: number }; note: string;
  default_strategy?: StrategyId; envelopes?: Record<string, EnvelopeItem>;
};
type Alternative = { query: string; name: string; seller: string; price: number; url?: string; official?: boolean; price_is_reference?: boolean };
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
const VERDICT_TONE: Record<string, { fg: string; bg: string }> = {
  MUA_NGAY: { fg: "text-good", bg: "bg-good-soft" }, MUA_DUOC: { fg: "text-good", bg: "bg-good-soft" },
  MUA_CHO_KHAC: { fg: "text-advisor", bg: "bg-advisor-soft" },
  CHO_DEN_LUONG: { fg: "text-wait", bg: "bg-wait-soft" }, CHO: { fg: "text-wait", bg: "bg-wait-soft" },
  CAN_NHAC: { fg: "text-wait", bg: "bg-wait-soft" }, NEN_CHO: { fg: "text-wait", bg: "bg-wait-soft" },
  KHONG_MUA: { fg: "text-bad", bg: "bg-bad-soft" }, CHUA_DU_DU_LIEU: { fg: "text-ink-2", bg: "bg-paper-3" },
};
const CHECK_VI: Record<string, string> = {
  safe_to_spend: "Tiền rảnh đến ngày lương", wants_budget: "Quỹ hưởng thụ tháng này", goal_delay: "Mục tiêu tiết kiệm bị lùi",
  bnpl_cost: "Chi phí trả sau / trả góp", impulse: "Dấu hiệu mua bốc đồng",
};
const ENVELOPE_LABELS: Record<string, string> = {
  tech: "Đồ công nghệ",
  lifestyle: "Thời trang & làm đẹp",
  home_essential: "Gia dụng & thiết yếu",
};
const vnd = (x: number) => x.toLocaleString("vi-VN") + "đ";

export default function Home() {
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [personas, setPersonas] = useState<Record<string, Persona>>({});
  const [persona, setPersona] = useState("nhanvien");
  const [examples, setExamples] = useState<string[]>([]);
  const [ai, setAi] = useState<{ model: string; enabled: boolean } | null>(null);
  const [menu, setMenu] = useState<{ query: string; index: number } | null>(null);
  const [strategy, setStrategy] = useState<StrategyId>("80_20");
  const [showWalletRules, setShowWalletRules] = useState(false);
  const [isCustomRule, setIsCustomRule] = useState(false);
  const [railOpen, setRailOpen] = useState(false); // mobile only: the wallet rail folds into one row

  const session = useRef("");
  const inputRef = useRef<HTMLInputElement>(null);
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // crypto.randomUUID exists only on HTTPS/localhost; plain http over Tailscale needs this
    session.current = Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, "0")).join("");
    fetch("/api/examples").then((r) => r.json()).then(setExamples).catch(() => {});
    fetch("/api/health").then((r) => r.json()).then((h) => setAi(h.llm)).catch(() => {});
    fetch("/api/personas").then((r) => r.json()).then((data: Record<string, Persona>) => {
      setPersonas(data);
      const initialStrategy = data["nhanvien"]?.default_strategy;
      if (initialStrategy) setStrategy(initialStrategy);
    })
    .catch(() => {});
  }, []);
  useEffect(() => {
    end.current?.scrollIntoView({ behavior: "smooth", block: "end" }); // braces: newer Chrome returns a Promise, which React would call as cleanup
  }, [msgs, busy]);

  const options = useMemo(() => {
    if (!menu) return [];
    const q = menu.query.toLowerCase();
    return AGENT_IDS.filter((a) => AGENTS[a].tag.slice(1).startsWith(q) || AGENTS[a].name.toLowerCase().startsWith(q));
  }, [menu]);

  async function send(text: string) {
    if (!text.trim() || busy) return;
    setMsgs((m) => [...m, { agent: "user", text }]);
    setInput("");
    setMenu(null);
    setBusy(true);
    try {
      const payload = JSON.stringify({ session_id: session.current, message: text, persona, strategy });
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

        while (true) {
          const { value, done } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split("\n");
          buffer = lines.pop() ?? "";
          for (const line of lines) {
            const trimmed = line.trim();
            if (!trimmed) continue;
            const item: Msg = JSON.parse(trimmed);
            setMsgs((m) => [...m, item]);
          }
        }
        if (buffer.trim()) {
          const item: Msg = JSON.parse(buffer.trim());
          setMsgs((m) => [...m, item]);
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
      setMsgs((m) => [...m, ...data.messages]);
    } catch {
      setMsgs((m) => [...m, { agent: "advisor", text: "Mình chưa kết nối được, bạn gửi lại sau vài giây nhé." }]);
    } finally {
      setBusy(false);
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
    setPersona(personaKey);
    setIsCustomRule(false);
    const nextDefault = personas[personaKey]?.default_strategy;
    if (nextDefault) {
      setStrategy(nextDefault);
    }
  }
  
  function selectRule(nextStrategy: StrategyId) {
    setStrategy(nextStrategy);
    setIsCustomRule(nextStrategy !== personas[persona]?.default_strategy);
  }
  const p = personas[persona];

  return (
    // App shell is exactly one screen tall: only the message list scrolls, the rail and composer stay put.
    <div className="grid h-dvh grid-rows-[auto_minmax(0,1fr)] overflow-hidden md:grid-cols-[19rem_minmax(0,1fr)] md:grid-rows-1">
      {/* Rail: who you are + who's in the room */}
      <aside className="max-h-[65dvh] overflow-y-auto overscroll-contain border-b border-rule bg-paper-2 md:h-dvh md:max-h-none md:border-b-0 md:border-r">
        <div className="flex flex-col gap-6 p-4 md:p-5">
          <div className="flex items-center gap-2.5">
            <Mark />
            <div className="min-w-0 flex-1">
              <p className="text-[1.05rem] font-semibold tracking-tight">Tổ Mua Sắm</p>
              <p className="truncate text-xs text-ink-3">Hai trợ lý xem giúp trước khi bạn trả tiền</p>
            </div>
            <button type="button" onClick={() => setRailOpen((v) => !v)} aria-expanded={railOpen}
              className="flex shrink-0 items-center gap-1 rounded-full border border-rule bg-surface px-3 py-1.5 text-xs font-medium md:hidden">
              <span className="tnum">Ví {p ? vnd(p.balance) : ""}</span>
              <span className={`text-ink-3 transition-transform duration-150 ${railOpen ? "rotate-90" : ""}`}><ArrowIcon /></span>
            </button>
          </div>

          <section aria-labelledby="wallet" className={`${railOpen ? "flex" : "hidden"} flex-col gap-4 md:flex`}>
            <h2 id="wallet" className="text-xs font-medium text-ink-3">Ví của bạn · mô phỏng</h2>
            <div role="radiogroup" aria-label="Chọn hồ sơ tài chính" className="-mt-2 flex flex-col gap-1">
              {Object.entries(personas).map(([k, v]) => (
                <button key={k} role="radio" aria-checked={persona === k} onClick={() => selectPersona(k)}
                  className={`flex items-center justify-between gap-2 rounded-[var(--radius-input)] px-3 py-2 text-left text-sm transition-colors duration-150 ${persona === k ? "bg-surface font-medium shadow-[0_0_0_1px_var(--hm-rule)]" : "text-ink-2 hover:bg-paper-3"}`}>
                  <span className="truncate">{v.name}</span>
                  <span className="tnum shrink-0 text-xs font-normal text-ink-3">{Math.round(v.income / 1e5) / 10}tr/th</span>
                </button>
              ))}
            </div>
            {p && (
              <dl className="grid grid-cols-2 gap-x-3 gap-y-3 text-sm">
                <div><dt className="text-xs text-ink-3">Số dư ví</dt><dd className="tnum font-semibold">{vnd(p.balance)}</dd></div>
                <div><dt className="text-xs text-ink-3">Lương về</dt><dd className="font-semibold">ngày {p.payday} <span className="tnum text-xs font-normal text-ink-3">· còn {untilDay(p.payday)} ngày</span></dd></div>
                <div className="col-span-2">
                  <dt className="flex justify-between text-xs text-ink-3"><span className="truncate">{p.goal.name}</span><span className="tnum">{Math.round((p.goal.saved / p.goal.target) * 100)}%</span></dt>
                  <dd className="mt-1.5">
                    <div className="h-1.5 overflow-hidden rounded-full bg-paper-3" role="progressbar" aria-valuenow={p.goal.saved} aria-valuemin={0} aria-valuemax={p.goal.target} aria-label={p.goal.name}>
                      <div className="h-full rounded-full bg-ink" style={{ width: `${Math.min(100, (p.goal.saved / p.goal.target) * 100)}%` }} />
                    </div>
                    <p className="tnum mt-1 text-xs text-ink-3">{vnd(p.goal.saved)} / {vnd(p.goal.target)} · góp {vnd(p.goal.monthly)}/tháng</p>
                  </dd>
                </div>
              </dl>
            )}
            {p && (
              <div className="rounded-[var(--radius-input)] border border-rule bg-surface">
                {/* [01]: Compact summary row showing current automatic or custom wallet rule */}
                <button
                  type="button"
                  aria-expanded={showWalletRules}
                  onClick={() => setShowWalletRules((prev) => !prev)}
                  className="flex w-full items-center justify-between gap-2 px-3 py-2.5 text-left transition-colors duration-150 hover:bg-paper-2"
                >
                  <span className="min-w-0">
                    <span className="block text-[11px] font-medium text-ink-3">
                      Quy tắc kiểm soát · {isCustomRule ? "Tùy chỉnh" : "Tự chọn theo hồ sơ"}
                    </span>
                    <span className="block truncate text-xs font-medium text-ink">
                      {STRATEGIES.find((s) => s.id === strategy)?.label}
                    </span>
                  </span>
                  <span
                    className={`shrink-0 text-ink-3 transition-transform duration-150 ${
                      showWalletRules ? "rotate-90" : ""
                    }`}
                  >
                    <ArrowIcon />
                  </span>
                </button>

                {/* [02]: Collapsible wallet settings drawer (collapsed by default for realistic UX) */}
                {showWalletRules && (
                  <div className="flex flex-col gap-2.5 border-t border-rule p-3">
                    <div role="radiogroup" aria-label="Cài đặt quy tắc ví" className="flex flex-col gap-1.5">
                      {STRATEGIES.map((s) => (
                        <button
                          key={s.id}
                          type="button"
                          role="radio"
                          aria-checked={strategy === s.id}
                          onClick={() => selectRule(s.id)}
                          className={`rounded-[var(--radius-input)] px-2.5 py-2 text-left transition-colors duration-150 ${
                            strategy === s.id
                              ? "bg-paper-2 font-medium shadow-[0_0_0_1px_var(--hm-rule)]"
                              : "hover:bg-paper-2"
                          }`}
                        >
                          <span className="block text-xs text-ink">{s.label}</span>
                          <span className="mt-0.5 block text-[11px] font-normal leading-snug text-ink-3">
                            {s.desc}
                          </span>
                        </button>
                      ))}
                    </div>

                    {/* [03]: Show remaining category envelope caps when hard-cap mode is active */}
                    {strategy === "envelopes" && p.envelopes && (
                      <div className="rounded-[8px] bg-paper-2 px-2.5 py-2">
                        <p className="mb-1.5 text-[11px] font-medium text-ink-2">Hạn mức còn lại tháng này</p>
                        <ul className="flex flex-col gap-1 text-[11px] text-ink-3">
                          {Object.entries(p.envelopes).map(([key, env]) => {
                            const remaining = Math.max(0, env.limit - env.spent);
                            return (
                              <li key={key} className="flex items-center justify-between gap-2">
                                <span className="truncate">{ENVELOPE_LABELS[key] ?? key}</span>
                                <span className="tnum shrink-0 font-medium text-ink">{vnd(remaining)}</span>
                              </li>
                            );
                          })}
                        </ul>
                      </div>
                    )}

                    {isCustomRule && p.default_strategy && (
                      <button
                        type="button"
                        onClick={() => selectRule(p.default_strategy!)}
                        className="self-start text-[11px] text-ink-2 underline decoration-rule underline-offset-4 hover:text-ink"
                      >
                        Khôi phục mặc định của hồ sơ
                      </button>
                    )}
                  </div>
                )}
              </div>
            )}
            <p className="text-xs leading-relaxed text-ink-3">Số liệu giả lập để thử. Chỉ trợ lý Tài chính đọc, và trả lời của nó chỉ mình bạn thấy.</p>
          </section>

          <section aria-labelledby="members" className="hidden md:block">
            <h2 id="members" className="mb-2 text-xs font-medium text-ink-3">Trong nhóm · bấm để hỏi riêng</h2>
            <ul className="flex flex-col gap-1">
              {AGENT_IDS.map((a) => (
                <li key={a}>
                  <button onClick={() => mention(a)} className="flex w-full items-center gap-2.5 rounded-[var(--radius-input)] px-2 py-1.5 text-left transition-colors duration-150 hover:bg-paper-3">
                    <Avatar agent={a} size="sm" />
                    <span className="min-w-0">
                      <span className="block truncate text-sm font-medium">{AGENTS[a].name} <span className={`text-xs font-normal ${AGENTS[a].tone}`}>{AGENTS[a].tag}</span></span>
                      <span className="block truncate text-xs text-ink-3">{AGENTS[a].role}</span>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          </section>
        </div>
      </aside>

      {/* Conversation */}
      <main className="flex min-h-0 min-w-0 flex-col">
        <header className="flex items-center gap-3 border-b border-rule px-4 py-3 md:px-6">
          <div className="flex -space-x-1.5">{AGENT_IDS.map((a) => <Avatar key={a} agent={a} size="sm" ring />)}</div>
          <p className="min-w-0 truncate text-sm font-medium">Bàn mua sắm <span className="font-normal text-ink-3">· 2 trợ lý + bạn</span></p>
          <span className="ml-auto flex shrink-0 items-center gap-1.5 text-xs text-ink-3" title="Quyết định luôn do luật tính; AI chỉ hiểu câu hỏi và viết lời">
            {ai && <span className={`h-1.5 w-1.5 rounded-full ${ai.enabled ? "bg-good" : "bg-ink-3"}`} />}
            {ai ? (ai.enabled ? modelName(ai.model) : "AI tắt · trả lời theo mẫu") : ""}
          </span>
        </header>

        <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain" aria-live="polite">
          <div className="mx-auto flex max-w-3xl flex-col gap-6 px-4 py-6 md:px-6">
            {msgs.length === 0 && <Empty examples={examples} onPick={send} disabled={busy} />}
            {msgs.map((m, i) => <Message key={i} m={m} onPick={send} disabled={busy} />)}
            {busy && (
              <div className="flex items-center gap-2 text-sm text-ink-3">
                <div className="flex -space-x-1.5">{AGENT_IDS.map((a) => <Avatar key={a} agent={a} size="sm" ring />)}</div>
                <span>Cả nhóm đang xem</span><span className="dot-wave" aria-hidden><span>.</span><span>.</span><span>.</span></span>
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
    </div>
  );
}

function Empty({ examples, onPick, disabled }: { examples: string[]; onPick: (t: string) => void; disabled: boolean }) {
  return (
    <div className="msg-in flex flex-col gap-6 pt-2 md:pt-10">
      <div>
        <h1 className="text-[clamp(1.6rem,3vw+0.8rem,2.25rem)] font-semibold leading-tight tracking-[-0.025em]">Định mua gì? Đưa cả nhóm xem trước.</h1>
        <p className="mt-2 max-w-xl text-ink-2">
          Mua sắm so giá ở nhiều nơi bán, lọc review ít giá trị và chọn nơi đáng tin. Tài chính kiểm món đó với ví của bạn tháng này.
        </p>
      </div>
      <div>
        <p className="mb-2 text-xs font-medium text-ink-3">Thử hỏi</p>
        <ul className="divide-y divide-rule overflow-hidden rounded-[var(--radius-card)] border border-rule bg-surface">
          {examples.map((e) => (
            <li key={e}>
              <button disabled={disabled} onClick={() => onPick(e)}
                className="group flex w-full items-center justify-between gap-3 px-4 py-3 text-left text-sm transition-colors duration-150 hover:bg-paper-2 disabled:opacity-50">
                <span className="min-w-0 truncate"><MentionText text={e} /></span>
                <span className="shrink-0 text-ink-3 transition-transform duration-150 group-hover:translate-x-0.5"><ArrowIcon /></span>
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

function Message({ m, onPick, disabled }: { m: Msg; onPick: (t: string) => void; disabled: boolean }) {
  if (m.agent === "user") {
    return (
      <div className="msg-in ml-auto max-w-[85%] rounded-[18px] rounded-br-md bg-ink px-4 py-2.5 text-[0.95rem] text-on-ink">
        <MentionText text={m.text} onInk />
      </div>
    );
  }
  const a = AGENTS[m.agent];
  return (
    <div className="msg-in flex gap-3">
      <Avatar agent={m.agent} />
      <div className="min-w-0 flex-1">
        <p className="mb-1 flex flex-wrap items-center gap-x-2 text-xs">
          <span className="font-semibold text-ink">{a.name}</span>
          <span className="text-ink-3">{a.role}</span>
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
        {m.card && <DecisionCard c={m.card} />}
        {m.finance && <FinancePanel f={m.finance} />}
        {m.alternatives && m.alternatives.length > 0 && (
          <AlternativesBox alternatives={m.alternatives} maxBudget={m.max_budget} onPick={onPick} disabled={disabled} />
        )}
      </div>
    </div>
  );
}

function AlternativesBox({
  alternatives,
  maxBudget,
  onPick,
  disabled,
}: {
  alternatives: Alternative[];
  maxBudget?: number | null;
  onPick: (t: string) => void;
  disabled: boolean;
}) {
  return (
    <div className="mt-3 rounded-[var(--radius-card)] border border-rule bg-paper-2 px-3.5 py-3 text-xs">
      <p className="mb-2 flex items-center justify-between gap-2 font-medium text-ink">
        <span>Gợi ý thay thế vừa ngân sách{maxBudget ? ` (≤ ${vnd(maxBudget)})` : ""}</span>
        <span className="text-[11px] font-normal text-ink-3">Bấm tên món để xem chi tiết</span>
      </p>
      <ul className="flex flex-col gap-1.5">
        {alternatives.map((alt, idx) => (
          <li key={idx} className="flex items-center justify-between gap-2 text-ink-2">
            <button
              type="button"
              disabled={disabled}
              onClick={() => onPick(alt.query)}
              title={`Xem chi tiết ${alt.name}`}
              className="group flex min-w-0 flex-1 items-center gap-1.5 rounded-[6px] px-1.5 py-1 text-left transition-colors duration-150 hover:bg-paper-3 disabled:opacity-50"
            >
              <span className="min-w-0 truncate font-medium text-ink group-hover:underline group-hover:decoration-rule group-hover:underline-offset-4">
                {alt.query}
              </span>
              <span className="shrink-0 text-ink-3">· {alt.seller}</span>
            </button>
            <span className="flex shrink-0 items-center gap-2">
              <span className="tnum font-medium text-ink">{vnd(alt.price)}</span>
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
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function DecisionCard({ c }: { c: Card }) {
  const tone = VERDICT_TONE[c.final_verdict] ?? VERDICT_TONE.CHUA_DU_DU_LIEU;
  const rv = c.reviews;
  const labels = rv.labels ?? {};
  const total = (labels.TRUSTED_INFORMATIVE ?? 0) + (labels.LOW_INFO ?? 0) + (labels.SUSPICIOUS ?? 0);
  const quotes = [...(rv.complaints ?? []), ...(rv.praise ?? [])].slice(0, 3);
  return (
    <article className="mt-3 overflow-hidden rounded-[var(--radius-card)] border border-rule bg-surface">
      <header className={`flex flex-wrap items-baseline gap-x-3 gap-y-1 px-4 py-3 ${tone.bg}`}>
        <p className={`text-lg font-semibold tracking-tight ${tone.fg}`}>{c.final_verdict_vi}</p>
        <p className="text-xs text-ink-2">độ tin cậy {c.confidence}</p>
        <p className="ml-auto max-w-full truncate text-xs text-ink-3">{c.query}</p>
      </header>

      {c.best && (
        <div className="flex flex-wrap items-end justify-between gap-3 border-b border-rule px-4 py-4">
          <div className="min-w-0">
            <p className="text-xs text-ink-3">Nơi nên mua</p>
            <p className="truncate font-semibold">{c.best.seller}</p>
            {c.best.price_is_reference && <p className="text-xs text-wait">giá thấy qua trang so sánh, cần xác nhận</p>}
          </div>
          <div className="text-right">
            <p className="tnum text-2xl font-semibold tracking-tight">{vnd(c.best.price)}</p>
            {c.best.url && <a href={c.best.url} target="_blank" rel="noopener noreferrer" className="whitespace-nowrap text-xs text-ink-2 underline decoration-rule underline-offset-4 hover:decoration-ink-2">Mở trang bán</a>}
          </div>
        </div>
      )}

      <Sources coverage={c.coverage} at={c.fetched_at} />
      <ul className="flex flex-col gap-1.5 px-4 py-3 text-sm text-ink-2">
        {c.reasons.map((r) => <li key={r} className="flex gap-2"><span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-ink-3" />{r}</li>)}
      </ul>
      {c.caveats.length > 0 && (
        <div className="mx-4 mb-3 rounded-[10px] bg-paper-2 px-3 py-2 text-xs text-ink-2">
          <p className="mb-1 font-medium text-ink">Lưu ý</p>
          <ul className="flex flex-col gap-1">{c.caveats.map((r) => <li key={r}>{r}</li>)}</ul>
        </div>
      )}
      {c.alternatives && c.alternatives.length > 0 && (
        <div className="mx-4 mb-3 rounded-[10px] border border-rule bg-paper-2 px-3 py-2.5 text-xs">
          <p className="mb-1.5 font-medium text-ink">Gợi ý thay thế vừa ngân sách</p>
          <ul className="flex flex-col gap-1.5">
            {c.alternatives.map((alt, idx) => (
              <li key={idx} className="flex items-center justify-between gap-2 text-ink-2">
                <span className="min-w-0 truncate" title={alt.name}>
                  {alt.query} · <span className="text-ink-3">{alt.seller}</span>
                </span>
                <span className="tnum shrink-0 font-medium text-ink">{vnd(alt.price)}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
      <Disclosure title={`So giá ${c.offers.length} nơi bán đúng sản phẩm`}>
        <table className="tnum w-full table-fixed text-sm">
          <thead className="text-left text-xs text-ink-3">
            <tr><th className="pb-1 font-normal">Nơi bán</th><th className="w-28 pb-1 text-right font-normal">Giá</th><th className="w-14 pb-1 text-right font-normal">Độ tin</th></tr>
          </thead>
          <tbody>
            {c.offers.map((o, i) => (
              <tr key={i} className="border-t border-rule">
                <td className="truncate py-1.5" title={o.name}>{o.seller}{o.price_flag && <span className="ml-1 text-xs text-bad">· {o.price_flag}</span>}</td>
                <td className="py-1.5 text-right">{vnd(o.price)}{o.price_is_reference && <span className="text-ink-3">*</span>}</td>
                <td className="py-1.5 text-right text-ink-2">{o.trust}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-2 text-xs text-ink-3">* giá thấy qua trang so sánh, chưa xác nhận trên trang người bán.</p>
        {c.excluded.length > 0 && (
          <>
            <p className="mt-4 text-xs font-medium text-ink">Đã loại {c.excluded.length} tin</p>
            <ul className="mt-1 flex flex-col gap-1 text-xs text-ink-3">
              {c.excluded.map((x, i) => <li key={i} className="truncate" title={x.name}><span className="tnum">{vnd(x.price)}</span> · {x.seller} · {x.why}</li>)}
            </ul>
          </>
        )}
      </Disclosure>

      {rv.n > 0 && (
        <Disclosure title={`Review ${rv.raw_avg}★ còn ${rv.weighted_avg ?? "?"}★ sau khi lọc · ${rv.n} đánh giá`}>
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
          {quotes.map((q, i) => (
            <blockquote key={i} className="mt-3 rounded-[10px] bg-paper-2 px-3 py-2 text-sm text-ink-2">
              <span className="tnum mr-1 text-xs font-medium text-ink">{q.rating}★</span>“{q.quote}”
            </blockquote>
          ))}
        </Disclosure>
      )}
    </article>
  );
}

const SOURCE_VI: Record<string, string> = { tiki: "Tiki", nguyenkim: "Nguyễn Kim", websosanh: "websosanh", shopee: "Shopee", lazada: "Lazada" };

function Sources({ coverage, at }: { coverage: Card["coverage"]; at?: string }) {
  const ok = Object.entries(coverage).filter(([, v]) => v.status === "ok");
  const blocked = Object.entries(coverage).filter(([, v]) => v.status !== "ok").map(([k]) => SOURCE_VI[k] ?? k);
  return (
    <p className="tnum border-b border-rule px-4 py-2 text-xs text-ink-3">
      Đã quét {ok.map(([k, v]) => `${SOURCE_VI[k] ?? k} ${v.n ?? 0}`).join(" · ")}
      {blocked.length > 0 && <> · {blocked.join(", ")} chặn đọc</>}
      {at && <> · lúc {at.slice(11, 16)} {at.slice(8, 10)}/{at.slice(5, 7)}</>}
    </p>
  );
}

function FinancePanel({ f }: { f: Finance }) {
  const tone = VERDICT_TONE[f.verdict] ?? VERDICT_TONE.CAN_NHAC;
  return (
    <article className="mt-3 overflow-hidden rounded-[var(--radius-card)] border border-rule bg-surface">
      <header className={`flex flex-wrap items-baseline gap-x-3 gap-y-1 px-4 py-3 ${tone.bg}`}>
        <p className={`text-lg font-semibold tracking-tight ${tone.fg}`}>{f.verdict_vi}</p>
        <p className="tnum text-xs text-ink-2">món {vnd(f.price)}</p>
        <p className="ml-auto max-w-full truncate text-xs text-ink-3">
          {f.strategy_vi ? `${f.strategy_vi} · ` : ""}{f.persona}
        </p>
      </header>
      <ul className="divide-y divide-rule">
        {f.checks.map((c) => (
          <li key={c.key} className="flex gap-3 px-4 py-2.5">
            <span className={`mt-0.5 shrink-0 ${c.ok ? "text-good" : "text-wait"}`} aria-label={c.ok ? "đạt" : "cần cân nhắc"}>{c.ok ? <CheckIcon /> : <AlertIcon />}</span>
            <div className="min-w-0 flex-1">
              <p className="flex flex-wrap justify-between gap-x-3 text-sm"><span className="font-medium">{CHECK_VI[c.key] ?? c.key}</span><span className="tnum ml-auto text-right text-ink-2">{c.value}</span></p>
              <p className="mt-0.5 text-xs leading-relaxed text-ink-3">{c.detail}</p>
            </div>
          </li>
        ))}
      </ul>
      {f.actions.length > 0 && (
        <div className="border-t border-rule px-4 py-3">
          <p className="mb-1.5 text-xs font-medium text-ink">Nên làm</p>
          <ul className="flex flex-col gap-1 text-sm text-ink-2">{f.actions.map((a) => <li key={a} className="flex gap-2"><span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-finance" />{a}</li>)}</ul>
        </div>
      )}
    </article>
  );
}

function Disclosure({ title, children }: { title: string; children: ReactNode }) {
  return (
    <details className="group border-t border-rule">
      <summary className="flex cursor-pointer list-none items-center justify-between gap-3 px-4 py-3 text-sm font-medium transition-colors duration-150 hover:bg-paper-2">
        <span className="min-w-0 truncate">{title}</span>
        <span className="shrink-0 text-ink-3 transition-transform duration-150 group-open:rotate-90"><ArrowIcon /></span>
      </summary>
      <div className="px-4 pb-4">{children}</div>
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
function LockIcon() { return <svg {...svg} width={12} height={12}><rect x="5" y="11" width="14" height="9" rx="2" /><path d="M8 11V8a4 4 0 0 1 8 0v3" /></svg>; }
function CheckIcon() { return <svg {...svg}><path d="m5 12.5 4.5 4.5L19 7.5" /></svg>; }
function AlertIcon() { return <svg {...svg}><path d="M12 8v5" /><circle cx="12" cy="16.5" r="0.6" fill="currentColor" /><path d="M10.3 4.3 2.6 18a2 2 0 0 0 1.7 3h15.4a2 2 0 0 0 1.7-3L13.7 4.3a2 2 0 0 0-3.4 0Z" /></svg>; }
function ArrowIcon() { return <svg {...svg}><path d="M9 6l6 6-6 6" /></svg>; }
function SendIcon() { return <svg {...svg}><path d="M5 12h13" /><path d="m13 6 6 6-6 6" /></svg>; }
function Mark() {
  return (
    <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-[10px] bg-ink text-on-ink" aria-hidden>
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round">
        <circle cx="8" cy="9" r="2.5" /><circle cx="16" cy="9" r="2.5" /><circle cx="12" cy="16" r="2.5" stroke="var(--hm-accent)" />
      </svg>
    </span>
  );
}
