"use client";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  ArrowDownLeft,
  ArrowRight,
  ArrowUpRight,
  Bell,
  CheckCheck,
  ChevronDown,
  Clock,
  Code2,
  Copy,
  Database,
  ExternalLink,
  Eye,
  FlaskConical,
  LoaderCircle,
  Menu,
  Plus,
  RefreshCw,
  Search,
  ScanSearch,
  ShieldCheck,
  SlidersHorizontal,
  Star,
  Trash2,
  Wallet,
  X,
  Zap,
  TriangleAlert,
  CheckCircle2,
  LogOut,
} from "lucide-react";
import bs58 from "bs58";
import { usePathname, useRouter } from "next/navigation";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { gsap } from "gsap";
import { useGSAP } from "@gsap/react";
gsap.registerPlugin(useGSAP);
import { companyLogos, providerLogos } from "./brands";
import { strackerLogo } from "./stracker-brand";
import { Landmark } from "lucide-react";
import MiniPremiumChart from "./MiniPremiumChart";
import AlertComposer from "./AlertComposer";
import {
  demoAssets,
  fixtureHistory,
  fixtureCandles,
  pointsToCandles,
  money,
  compact,
  pct,
  reasonLabel,
  type Asset,
  type Rule,
  type Notice,
  type Point,
  type Candle,
} from "./data";

type Page = "overview" | "watchlist" | "alerts" | "sources";
type Mode = "demo" | "live";
type Provider = {
  publicKey: { toString: () => string };
  connect: () => Promise<unknown>;
  disconnect?: () => Promise<void>;
  signMessage: (
    message: Uint8Array,
    encoding?: string,
  ) => Promise<{ signature: Uint8Array } | Uint8Array>;
};
declare global {
  interface Window {
    phantom?: { solana?: Provider };
    solflare?: Provider;
  }
}
function readLocal<T>(key: string, fallback: T): T {
  try {
    return JSON.parse(localStorage.getItem(key) || "null") ?? fallback;
  } catch {
    return fallback;
  }
}
function writeLocal(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* Sandboxed previews or blocked storage keep the demo in memory. */
  }
}
// Only for synthetic rule/event identifiers; never used for authentication or cryptography.
function demoId() {
  return (
    globalThis.crypto?.randomUUID?.() ||
    `demo-${Date.now()}-${Math.random().toString(36).slice(2)}`
  );
}
function Logo({ small = false }: { small?: boolean }) {
  return (
    <div className={"logo " + (small ? "small" : "")}>
      <img className="logo-mark" src={strackerLogo} alt="" aria-hidden="true" />
      {!small && <span>Stracker</span>}
    </div>
  );
}
function AssetIcon({ asset }: { asset: Asset }) {
  const source = companyLogos[asset.reference_symbol.toUpperCase()];
  return (
    <span className="asset-icon">
      {source ? (
        <img src={source} alt={`${asset.name} logo`} loading="eager" />
      ) : (
        <Landmark size={18} aria-label="Asset" />
      )}
    </span>
  );
}
function GapBadge({ asset }: { asset?: Asset }) {
  const s = asset?.latest;
  if (!s?.eligible || s.premium_pct == null)
    return <span className="gap-badge muted">—</span>;
  const v = Number(s.premium_pct);
  return (
    <span className={"gap-badge " + (v < 0 ? "down" : "up")}>
      {(v > 0 ? "+" : "") + v.toFixed(2)}%
    </span>
  );
}
function ToggleStar({
  active,
  onClick,
}: {
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button
      className={"star-btn " + (active ? "on" : "")}
      aria-label={active ? "Remove from watchlist" : "Add to watchlist"}
      onClick={onClick}
    >
      <Star size={15} fill="none" strokeWidth={active ? 2 : 1.5} />
    </button>
  );
}
function CandleChart({
  candles,
  mode,
  range,
  lang,
  t,
}: {
  candles: Candle[];
  mode: Mode;
  range: string;
  lang: "en" | "ar";
  t: (en: string, ar: string) => string;
}) {
  const [hover, setHover] = useState<number | null>(null);
  const ref = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState({ w: 860, h: 380 });
  useEffect(() => {
    if (!ref.current) return;
    const observer = new ResizeObserver((entries) => {
      const box = entries[0].contentRect;
      setSize({ w: Math.max(280, box.width), h: Math.max(220, box.height) });
    });
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, []);
  const { w, h } = size;
  const compactView = w < 560;
  const left = compactView ? 44 : 54,
    right = 12,
    top = 26,
    bottom = 40;
  const lows = candles.map((c) => c.low),
    highs = candles.map((c) => c.high);
  const rawMin = Math.min(...lows, 0),
    rawMax = Math.max(...highs, 0);
  const pad = (rawMax - rawMin || 1) * 0.12;
  const min = rawMin - pad,
    max = rawMax + pad;
  const plotW = w - left - right;
  const step = plotW / Math.max(1, candles.length);
  const x = (i: number) => left + step * i + step / 2;
  const y = (v: number) => top + ((max - v) / (max - min)) * (h - top - bottom);
  const focus = hover ?? candles.length - 1;
  const focused = candles[focus];
  const fmt = (v: number) => (v > 0 ? "+" : "") + v.toFixed(2) + "%";
  const ticks = 6;
  const labelEvery = Math.ceil(candles.length / (compactView ? 4 : 9));
  const timeLabel = (time: number, long = false) =>
    new Date(time * 1000).toLocaleString(
      lang === "ar" ? "ar-SA-u-nu-latn-ca-gregory" : "en-US",
      long
        ? {
            day: "numeric",
            month: "short",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit",
          }
        : range === "1H" || range === "24H"
          ? { hour: "2-digit", minute: "2-digit", hour12: false }
          : { month: "short", day: "numeric" },
    );
  const pick = (clientX: number, box: DOMRect) => {
    const px = ((clientX - box.left) / box.width) * w;
    setHover(
      Math.max(0, Math.min(candles.length - 1, Math.floor((px - left) / step))),
    );
  };
  return (
    <div ref={ref} className="chart-canvas" onMouseLeave={() => setHover(null)}>
      {!candles.length ? (
        <div className="chart-empty">
          <Activity size={26} />
          <strong>
            {t("No eligible observations yet", "لا توجد مشاهدات مؤهلة بعد")}
          </strong>
          <span>
            {mode === "demo"
              ? t(
                  "This fixture is suppressed by data-quality checks, so no premium history is drawn.",
                  "هذا المثال محجوب بفحوص الجودة، لذلك لا يُرسم سجل علاوة.",
                )
              : t(
                  "Connect live sources and let the collector build real history.",
                  "فعّل المصادر الحية ليبدأ العامل بجمع السجل الحقيقي.",
                )}
          </span>
        </div>
      ) : (
        <>
          <svg
            viewBox={`0 0 ${w} ${h}`}
            width={w}
            height={h}
            role="img"
            aria-label={t(
              `Premium history candles, latest ${fmt(candles[candles.length - 1].close)}`,
              `شموع سجل العلاوة، الأحدث ${fmt(candles[candles.length - 1].close)}`,
            )}
            onMouseMove={(e) =>
              pick(e.clientX, e.currentTarget.getBoundingClientRect())
            }
            onTouchStart={(e) =>
              pick(
                e.touches[0].clientX,
                e.currentTarget.getBoundingClientRect(),
              )
            }
            onTouchMove={(e) =>
              pick(
                e.touches[0].clientX,
                e.currentTarget.getBoundingClientRect(),
              )
            }
          >
            {Array.from({ length: ticks }, (_, i) => {
              const v = max - ((max - min) * (i + 0.5)) / ticks;
              if (Math.abs(y(v) - y(focused.close)) < 13) return null;
              return (
                <g key={i} className="y-tick">
                  <text x={left - 18} y={y(v) + 3.5} textAnchor="end">
                    {v.toFixed(2)}%
                  </text>
                  <circle cx={left - 8} cy={y(v)} r="1.3" />
                </g>
              );
            })}
            {min < 0 && max > 0 && (
              <g className="parity-line">
                <line x1={left} x2={w - right} y1={y(0)} y2={y(0)} />
                <text x={w - right - 2} y={y(0) - 6} textAnchor="end">
                  {t("parity 0.00%", "خط التعادل")}
                </text>
              </g>
            )}
            {candles.map((c, i) => {
              const up = c.close >= c.open;
              const bodyTop = y(Math.max(c.open, c.close));
              const bodyH = Math.max(2, Math.abs(y(c.open) - y(c.close)));
              const bw = Math.max(3, Math.min(14, step * 0.56));
              return (
                <g
                  key={c.time + "-" + i}
                  className={
                    "candle " +
                    (up ? "up" : "down") +
                    (hover !== null && hover !== i ? " dim" : "")
                  }
                >
                  <line x1={x(i)} x2={x(i)} y1={y(c.high)} y2={y(c.low)} />
                  <rect
                    x={x(i) - bw / 2}
                    y={bodyTop}
                    width={bw}
                    height={bodyH}
                    rx={Math.min(3, bw / 3)}
                  />
                </g>
              );
            })}
            {candles.map((c, i) =>
              i % labelEvery === 0 ? (
                <g key={"x" + i} className="x-tick">
                  <circle cx={x(i)} cy={h - 30} r="1.3" />
                  <text x={x(i)} y={h - 11} textAnchor="middle">
                    {timeLabel(c.time)}
                  </text>
                </g>
              ) : null,
            )}
            <g className="price-line">
              <line
                x1={left}
                x2={w - right}
                y1={y(focused.close)}
                y2={y(focused.close)}
              />
              <rect
                x={2}
                y={y(focused.close) - 10}
                width={left - 6}
                height="20"
                rx="7"
              />
              <text
                x={(left - 4) / 2 + 1}
                y={y(focused.close) + 3.6}
                textAnchor="middle"
              >
                {focused.close.toFixed(2)}
              </text>
            </g>
            {hover !== null && (
              <g className="crosshair">
                <line
                  x1={x(hover)}
                  x2={x(hover)}
                  y1={top - 8}
                  y2={h - bottom + 4}
                />
                <circle cx={x(hover)} cy={y(focused.close)} r="5" />
              </g>
            )}
          </svg>
          {hover !== null && (
            <div
              className="chart-tooltip"
              style={{
                left: Math.min(w - 76, Math.max(76, x(hover))),
                top: Math.max(4, y(focused.close) - 62),
              }}
            >
              <span>{timeLabel(focused.time, true)}</span>
              <strong>{fmt(focused.close)}</strong>
              <small>
                H {focused.high.toFixed(2)} · L {focused.low.toFixed(2)}
              </small>
            </div>
          )}
        </>
      )}
      <div className="chart-footnote">
        <span>
          <i className="legend-up" />
          {t("Gap widened", "اتساع الفرق")}
        </span>
        <span>
          <i className="legend-down" />
          {t("Gap narrowed", "تضيّق الفرق")}
        </span>
        <em>
          {mode === "demo"
            ? t(
                "Synthetic history · not market data",
                "سجل اصطناعي · ليس بيانات سوق",
              )
            : t(
                "Eligible collected observations only",
                "مشاهدات مجمّعة مؤهلة فقط",
              )}
        </em>
      </div>
    </div>
  );
}

export default function App() {
  const [lang, setLang] = useState<"en" | "ar">(() =>
    readLocal("pl.lang", "en"),
  );
  const t = useCallback(
    (en: string, ar: string) => (lang === "ar" ? ar : en),
    [lang],
  );
  const pathname = usePathname();
  const router = useRouter();
  const page: Page =
    pathname === "/watchlist"
      ? "watchlist"
      : pathname === "/alerts"
        ? "alerts"
        : pathname === "/sources"
          ? "sources"
          : "overview";
  const setPage = (next: Page) =>
    router.push(next === "overview" ? "/" : `/${next}`);
  const reducedMotion = useReducedMotion();
  const motionScope = useRef<HTMLDivElement>(null);
  const fade = {
    initial: { opacity: 0 },
    animate: { opacity: 1, pointerEvents: "auto" as const },
    exit: { opacity: 0, pointerEvents: "none" as const },
    transition: { duration: reducedMotion ? 0 : 0.16 },
  };
  const modalMotion = {
    initial: { opacity: 0, y: reducedMotion ? 0 : 12 },
    animate: { opacity: 1, y: 0 },
    exit: { opacity: 0, y: reducedMotion ? 0 : 6 },
    transition: { duration: reducedMotion ? 0 : 0.2 },
  };
  const drawerMotion = {
    initial: { x: reducedMotion ? 0 : lang === "ar" ? -28 : 28 },
    animate: { x: 0 },
    exit: { x: reducedMotion ? 0 : lang === "ar" ? -20 : 20 },
    transition: { duration: reducedMotion ? 0 : 0.2 },
  };
  const [mode, setMode] = useState<Mode>("demo");
  const [liveAssets, setLiveAssets] = useState<Asset[]>([]);
  const [status, setStatus] = useState<any>(null);
  const [backend, setBackend] = useState<"checking" | "online" | "offline">(
    "checking",
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [updated, setUpdated] = useState<Date | null>(null);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("all");
  const [sort, setSort] = useState("premium");
  const [stars, setStars] = useState<string[]>(() =>
    readLocal("pl.stars", ["demo-nvda", "demo-aapl", "demo-tsla"]),
  );
  const [selectedId, setSelectedId] = useState("demo-nvda");
  const [range, setRange] = useState("24H");
  const [liveHistory, setLiveHistory] = useState<Point[]>([]);
  const [historyKey, setHistoryKey] = useState<string | null>(null);
  const [detail, setDetail] = useState<Asset | null>(null);
  const [detailTab, setDetailTab] = useState("overview");
  const [evidence, setEvidence] = useState<any>(null);
  const [evidenceBusy, setEvidenceBusy] = useState(false);
  const [walletModal, setWalletModal] = useState(false);
  const [walletBusy, setWalletBusy] = useState(false);
  const [token, setToken] = useState<string | null>(null);
  const [wallet, setWallet] = useState("");
  const [ruleModal, setRuleModal] = useState(false);
  const [ruleAsset, setRuleAsset] = useState("demo-nvda");
  const [direction, setDirection] = useState<Rule["direction"]>("absolute");
  const [threshold, setThreshold] = useState("1.0");
  const [builderDirection, setBuilderDirection] =
    useState<Rule["direction"]>("absolute");
  const [builderThreshold, setBuilderThreshold] = useState("1.00");
  const [builderCooldown, setBuilderCooldown] = useState(300);
  const [builderBand, setBuilderBand] = useState("0.10");
  const [builderError, setBuilderError] = useState("");
  const [formError, setFormError] = useState("");
  const [demoRules, setDemoRules] = useState<Rule[]>(() =>
    readLocal("pl.demo.rules", []),
  );
  const [liveRules, setLiveRules] = useState<Rule[]>([]);
  const [demoEvents, setDemoEvents] = useState<Notice[]>(() =>
    readLocal("pl.demo.events", []),
  );
  const [liveEvents, setLiveEvents] = useState<Notice[]>([]);
  const [notifications, setNotifications] = useState(false);
  const [sidebar, setSidebar] = useState(false);
  const [toast, setToast] = useState("");
  const [expanded, setExpanded] = useState("coingecko");
  const searchRef = useRef<HTMLInputElement>(null);
  const toastRef = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  const notify = useCallback((message: string) => {
    setToast(message);
    clearTimeout(toastRef.current);
    toastRef.current = setTimeout(() => setToast(""), 5000);
  }, []);
  const api = useCallback(
    async (path: string, options: RequestInit = {}) => {
      const r = await fetch(path, {
        ...options,
        headers: {
          ...(options.body ? { "Content-Type": "application/json" } : {}),
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
          ...options.headers,
        },
      });
      if (!r.ok) {
        let d;
        try {
          d = await r.json();
        } catch {
          d = { detail: `HTTP ${r.status}` };
        }
        if (r.status === 401) {
          setToken(null);
          setWallet("");
        }
        throw Error(
          typeof d.detail === "string" ? d.detail : JSON.stringify(d.detail),
        );
      }
      return r.status === 204 ? null : r.json();
    },
    [token],
  );
  const refresh = useCallback(async () => {
    setBusy(true);
    setError("");
    try {
      const [s, a] = await Promise.all([api("/v1/status"), api("/v1/assets")]);
      setStatus(s);
      setLiveAssets(a.items);
      setBackend("online");
      setUpdated(new Date());
    } catch (e) {
      setBackend("offline");
      setError(e instanceof Error ? e.message : "Connection failed");
    } finally {
      setBusy(false);
    }
  }, [api]);
  useEffect(() => {
    void refresh();
    const interval = setInterval(() => void refresh(), 30000);
    return () => clearInterval(interval);
  }, [refresh]);
  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    writeLocal("pl.lang", lang);
  }, [lang]);
  useEffect(() => {
    writeLocal("pl.stars", stars);
  }, [stars]);
  useEffect(() => {
    writeLocal("pl.demo.rules", demoRules);
  }, [demoRules]);
  useEffect(() => {
    writeLocal("pl.demo.events", demoEvents);
  }, [demoEvents]);
  useEffect(() => {
    const handle = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        searchRef.current?.focus();
      }
      if (e.key === "Escape") {
        setDetail(null);
        setRuleModal(false);
        setWalletModal(false);
        setNotifications(false);
        setSidebar(false);
      }
    };
    window.addEventListener("keydown", handle);
    return () => window.removeEventListener("keydown", handle);
  }, []);
  useEffect(() => {
    if (!detail && !ruleModal && !walletModal && !notifications) return;
    const previous = document.activeElement as HTMLElement | null;
    const old = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const handle = (event: KeyboardEvent) => {
      if (event.key !== "Tab") return;
      const dialog = document.querySelectorAll<HTMLElement>('[role="dialog"]');
      const active = dialog[dialog.length - 1];
      if (!active) return;
      const elements = Array.from(
        active.querySelectorAll<HTMLElement>(
          'button:not(:disabled),a[href],input,select,[tabindex="0"]',
        ),
      );
      if (!elements.length) return;
      const first = elements[0],
        last = elements[elements.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", handle);
    const timer = setTimeout(
      () =>
        document.querySelector<HTMLElement>('[role="dialog"] button')?.focus(),
      20,
    );
    return () => {
      clearTimeout(timer);
      document.body.style.overflow = old;
      document.removeEventListener("keydown", handle);
      if (previous?.isConnected) previous.focus();
    };
  }, [detail, ruleModal, walletModal, notifications]);
  const assets = mode === "demo" ? demoAssets : liveAssets;
  const rules = mode === "demo" ? demoRules : liveRules;
  const events = mode === "demo" ? demoEvents : liveEvents;
  const selected = assets.find((a) => a.id === selectedId) || assets[0];
  useEffect(() => {
    if (!selected || mode === "demo") {
      setLiveHistory([]);
      return;
    }
    let valid = true;
    setHistoryKey(null);
    const seconds =
      range === "1H"
        ? 3600
        : range === "24H"
          ? 86400
          : range === "7D"
            ? 604800
            : 2592000;
    api(`/v1/assets/${selected.id}/history?limit=500`)
      .then((data) => {
        if (valid) {
          setHistoryKey(`${selected.id}:${range}`);
          setLiveHistory(
            data.items
              .filter(
                (x: any) =>
                  x.eligible &&
                  x.premium_pct !== null &&
                  x.observed_at > Date.now() / 1000 - seconds,
              )
              .reverse()
              .map((x: any) => ({
                time: x.observed_at,
                value: Number(x.premium_pct),
              })),
          );
        }
      })
      .catch(() => {
        if (valid) setLiveHistory([]);
      });
    return () => {
      valid = false;
    };
  }, [selected?.id, mode, range, updated, api]);
  const refreshPrivate = useCallback(async () => {
    if (!token) return;
    try {
      const [a, e] = await Promise.all([api("/v1/alerts"), api("/v1/events")]);
      setLiveRules(a.items);
      setLiveEvents(e.items);
    } catch (e) {
      notify(e instanceof Error ? e.message : "Request failed");
    }
  }, [api, token, notify]);
  useEffect(() => {
    void refreshPrivate();
    if (!token) return;
    const id = setInterval(() => void refreshPrivate(), 30000);
    return () => clearInterval(id);
  }, [refreshPrivate]);
  const filtered = useMemo(() => {
    let data = assets.filter(
      (a) =>
        (page !== "watchlist" || stars.includes(a.id)) &&
        `${a.symbol} ${a.name} ${a.reference_symbol}`
          .toLowerCase()
          .includes(query.toLowerCase()),
    );
    data = data.filter(
      (a) =>
        filter === "all" ||
        (filter === "valid" && a.latest?.eligible) ||
        (filter === "premium" &&
          a.latest?.eligible &&
          Number(a.latest.premium_pct) > 0) ||
        (filter === "discount" &&
          a.latest?.eligible &&
          Number(a.latest.premium_pct) < 0) ||
        (filter === "review" && !a.latest?.eligible),
    );
    return [...data].sort((a, b) =>
      sort === "name"
        ? a.symbol.localeCompare(b.symbol)
        : sort === "liquidity"
          ? Number(b.latest?.liquidity_usd || 0) -
            Number(a.latest?.liquidity_usd || 0)
          : Math.abs(Number(b.latest?.premium_pct || 0)) -
            Math.abs(Number(a.latest?.premium_pct || 0)),
    );
  }, [assets, page, stars, query, filter, sort]);
  const valid = assets.filter((a) => a.latest?.eligible);
  const liquidity = assets.reduce(
    (s, a) => s + Number(a.latest?.liquidity_usd || 0),
    0,
  );
  const toggleStar = (id: string) =>
    setStars((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));
  const changeMode = (value: Mode) => {
    setMode(value);
    setDetail(null);
    setSelectedId(value === "demo" ? "demo-nvda" : liveAssets[0]?.id || "");
    setQuery("");
    setFilter("all");
  };
  const openRule = (id?: string) => {
    if (!assets.length) {
      notify(
        t(
          "Add a verified asset to the backend first.",
          "أضف أصلًا متحققًا منه إلى الباك إند أولًا.",
        ),
      );
      return;
    }
    if (mode === "live" && !token) {
      setWalletModal(true);
      return;
    }
    setRuleAsset(id || selected?.id || assets[0].id);
    setThreshold("1.0");
    setDirection("absolute");
    setFormError("");
    setRuleModal(true);
  };
  const persistRule = async (body: {
    asset_id: string;
    direction: Rule["direction"];
    threshold_pct: string;
    hysteresis_pct: string;
    cooldown_seconds: number;
  }) => {
    setBusy(true);
    try {
      if (mode === "demo")
        setDemoRules((s) => [
          { ...body, id: demoId(), enabled: true, armed: true },
          ...s,
        ]);
      else {
        await api("/v1/alerts", { method: "POST", body: JSON.stringify(body) });
        await refreshPrivate();
      }
      notify(
        mode === "demo"
          ? t(
              "Demo alert saved locally. No external notification will be sent.",
              "تم حفظ تنبيه تجريبي محليًا؛ لن يُرسل إشعار خارجي.",
            )
          : t("Alert created successfully.", "تم إنشاء التنبيه بنجاح."),
      );
      return "";
    } catch (e) {
      return e instanceof Error ? e.message : "Request failed";
    } finally {
      setBusy(false);
    }
  };
  const saveRule = async (e: React.FormEvent) => {
    e.preventDefault();
    const value = Number(threshold);
    if (!Number.isFinite(value) || value <= 0.1 || value > 100) {
      setFormError(
        t(
          "Choose a threshold above 0.1% and at most 100%.",
          "اختر عتبة أعلى من 0.1% ولا تتجاوز 100%.",
        ),
      );
      return;
    }
    const failure = await persistRule({
      asset_id: ruleAsset,
      direction,
      threshold_pct: threshold,
      hysteresis_pct: "0.1",
      cooldown_seconds: 300,
    });
    if (failure) setFormError(failure);
    else setRuleModal(false);
  };
  const saveBuilder = async () => {
    setBuilderError("");
    if (!selected) {
      openRule();
      return;
    }
    const value = Number(builderThreshold);
    const band = Number(builderBand);
    if (
      !builderThreshold.trim() ||
      !Number.isFinite(value) ||
      value <= 0.1 ||
      value > 100
    ) {
      setBuilderError(
        t(
          "Enter a threshold above 0.1% and no more than 100%.",
          "أدخل عتبة أكبر من 0.1% ولا تتجاوز 100%.",
        ),
      );
      return;
    }
    if (
      !builderBand.trim() ||
      !Number.isFinite(band) ||
      band < 0 ||
      band >= value
    ) {
      setBuilderError(
        t(
          "The rearm margin must be non-negative and smaller than the threshold.",
          "يجب أن يكون هامش إعادة التفعيل غير سالب وأصغر من العتبة.",
        ),
      );
      return;
    }
    if (
      [builderThreshold, builderBand].some(
        (v) => !/^(?:\d+(?:\.\d{0,6})?|\.\d{1,6})$/.test(v.trim()),
      )
    ) {
      setBuilderError(
        t(
          "Use decimal values with no more than six decimal places.",
          "استخدم قيمًا عشرية لا تتجاوز ست منازل.",
        ),
      );
      return;
    }
    if (mode === "live" && !token) {
      setWalletModal(true);
      return;
    }
    const failure = await persistRule({
      asset_id: selected.id,
      direction: builderDirection,
      threshold_pct: builderThreshold.trim(),
      hysteresis_pct: builderBand,
      cooldown_seconds: builderCooldown,
    });
    if (failure) setBuilderError(failure);
  };
  const deleteRule = async (id: string) => {
    try {
      if (mode === "demo") setDemoRules((s) => s.filter((x) => x.id !== id));
      else {
        await api(`/v1/alerts/${id}`, { method: "DELETE" });
        await refreshPrivate();
      }
      notify(t("Alert removed", "تم حذف التنبيه"));
    } catch (e) {
      notify(e instanceof Error ? e.message : "Request failed");
    }
  };
  const simulate = () => {
    if (!demoRules.length) {
      notify(t("Create a demo alert first.", "أنشئ تنبيهًا تجريبيًا أولًا."));
      return;
    }
    const at = Math.floor(Date.now() / 1000);
    const next: Notice[] = [];
    const changed = demoRules.map((rule) => {
      const a = demoAssets.find((a) => a.id === rule.asset_id);
      if (!a?.latest?.eligible) return rule;
      const p = Number(a.latest.premium_pct);
      const metric =
        rule.direction === "discount"
          ? -p
          : rule.direction === "absolute"
            ? Math.abs(p)
            : p;
      const threshold = Number(rule.threshold_pct);
      if (metric <= threshold - Number(rule.hysteresis_pct))
        return { ...rule, armed: true };
      if (
        rule.armed !== false &&
        metric >= threshold &&
        at - (rule.last_fired_at || 0) >= rule.cooldown_seconds
      ) {
        next.push({
          id: demoId(),
          alert_id: rule.id,
          premium_pct: String(p),
          created_at: at,
        });
        return { ...rule, armed: false, last_fired_at: at };
      }
      return rule;
    });
    setDemoRules(changed);
    setDemoEvents((s) => [...next, ...s].slice(0, 50));
    notify(
      next.length
        ? t(
            `Simulation produced ${next.length} test event(s).`,
            "تم توليد " + next.length + " حدث تجريبي.",
          )
        : t(
            "No new event: threshold, data quality, cooldown or rearm checks prevented it. Try a new 0.5% NVDAx rule.",
            "لا حدث جديد: لم تتحقق العتبة أو الجودة أو التهدئة أو إعادة التفعيل. جرّب تنبيه NVDAx جديدًا بعتبة 0.5%.",
          ),
    );
  };
  const connect = async (which: "phantom" | "solflare") => {
    const provider =
      which === "phantom" ? window.phantom?.solana : window.solflare;
    if (!provider) {
      notify(
        t(
          `Install ${which === "phantom" ? "Phantom" : "Solflare"} and open this preview in a full browser tab.`,
          `ثبّت ${which === "phantom" ? "Phantom" : "Solflare"} وافتح المعاينة في تبويب مستقل.`,
        ),
      );
      return;
    }
    setWalletBusy(true);
    try {
      await provider.connect();
      const address = provider.publicKey.toString();
      const challenge = await api("/v1/auth/challenge", {
        method: "POST",
        body: JSON.stringify({ wallet: address }),
      });
      if (
        !window.confirm(
          t(
            "Review the sign-in message. No transaction or spending approval.\n\n",
            "راجع رسالة الدخول؛ لا توجد معاملة أو موافقة صرف.\n\n",
          ) + challenge.message,
        )
      )
        return;
      const signed = await provider.signMessage(
        new TextEncoder().encode(challenge.message),
        "utf8",
      );
      const signature = bs58.encode(
        signed instanceof Uint8Array ? signed : signed.signature,
      );
      const auth = await api("/v1/auth/verify", {
        method: "POST",
        body: JSON.stringify({
          challenge_id: challenge.challenge_id,
          signature,
        }),
      });
      setToken(auth.access_token);
      setWallet(auth.wallet);
      setWalletModal(false);
      notify(
        t(
          "Wallet verified. Session stored in memory only.",
          "تم التحقق من المحفظة. الجلسة محفوظة في الذاكرة فقط.",
        ),
      );
    } catch (e) {
      notify(e instanceof Error ? e.message : "Wallet connection failed");
    } finally {
      setWalletBusy(false);
    }
  };
  const inspect = async (a: Asset) => {
    setDetail(a);
    setDetailTab("overview");
    setEvidence(null);
    if (mode === "live" && a.latest) {
      setEvidenceBusy(true);
      try {
        setEvidence(await api(`/v1/snapshots/${a.latest.id}/evidence`));
      } catch (e) {
        setEvidence({
          error: e instanceof Error ? e.message : "Evidence unavailable",
        });
      } finally {
        setEvidenceBusy(false);
      }
    }
  };
  const download = () => {
    if (!filtered.length) {
      notify(t("No rows to export", "لا توجد بيانات للتصدير"));
      return;
    }
    const rows = [
      [
        "mode",
        "symbol",
        "token_usd",
        "reference_usd",
        "premium_pct",
        "eligible",
        "reasons",
      ],
      ...filtered.map((a) => [
        mode === "demo" ? "SYNTHETIC_FIXTURE" : "LIVE_OBSERVATION",
        a.symbol,
        a.latest?.token_price_usd,
        a.latest?.reference_price_usd,
        a.latest?.premium_pct,
        a.latest?.eligible,
        a.latest?.reasons.join(";"),
      ]),
    ];
    const blob = new Blob(
      [
        rows
          .map((r) =>
            r
              .map((v) => '"' + String(v ?? "").replaceAll('"', '""') + '"')
              .join(","),
          )
          .join("\n"),
      ],
      { type: "text/csv;charset=utf-8" },
    );
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `stracker-${mode}-${new Date().toISOString().slice(0, 10)}.csv`;
    link.click();
    URL.revokeObjectURL(url);
    notify(
      t(
        "CSV exported with data-mode labels.",
        "تم تصدير CSV مع توضيح وضع البيانات.",
      ),
    );
  };
  const copy = async (value: string) => {
    try {
      await navigator.clipboard.writeText(value);
      notify(t("Copied to clipboard", "تم النسخ"));
    } catch {
      notify(
        t(
          "Clipboard unavailable in this browser context.",
          "الحافظة غير متاحة في هذا المتصفح.",
        ),
      );
    }
  };
  const title =
    page === "overview"
      ? t("Tokenized stocks on Solana", "الأسهم المرمّزة على Solana")
      : page === "watchlist"
        ? t("Your watchlist", "قائمة المتابعة")
        : page === "alerts"
          ? t("Price alerts", "تنبيهات الأسعار")
          : t("Data & infrastructure", "البيانات والبنية التحتية");
  const unread = events.filter((e) => !e.read_at).length;
  const navLabel = (p: Page) =>
    p === "overview"
      ? t("Overview", "نظرة عامة")
      : p === "watchlist"
        ? t("Watchlist", "المتابعة")
        : p === "alerts"
          ? t("Alerts", "التنبيهات")
          : t("Sources", "المصادر");
  const chartCandles: Candle[] = !selected
    ? []
    : mode === "demo"
      ? selected.latest?.eligible
        ? fixtureCandles(selected, range)
        : []
      : historyKey === `${selected.id}:${range}`
        ? pointsToCandles(liveHistory)
        : [];
  const qualityLabel = (a: Asset) =>
    a.latest?.eligible
      ? t("Eligible", "مؤهلة")
      : a.latest?.reasons.includes("insufficient_liquidity")
        ? t("Low liquidity", "سيولة ضعيفة")
        : a.latest?.reasons.includes("reference_stale")
          ? t("Stale reference", "مرجع قديم")
          : t("Needs review", "تحتاج مراجعة");
  useGSAP(
    () => {
      if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
      const targets = gsap.utils.toArray<HTMLElement>(
        "main > .page-heading, main > .trade-grid, main > .market-panel, main > .alerts-layout, main > .alert-hero, main > .sources-summary, main > .sources-grid",
      );
      gsap.fromTo(
        targets,
        { y: 10, opacity: 0 },
        {
          y: 0,
          opacity: 1,
          duration: 0.36,
          stagger: 0.045,
          ease: "power2.out",
          clearProps: "transform,opacity",
        },
      );
    },
    {
      scope: motionScope,
      dependencies: [page, reducedMotion],
      revertOnUpdate: true,
    },
  );
  useGSAP(
    () => {
      if (
        window.matchMedia("(prefers-reduced-motion: reduce)").matches ||
        page !== "overview"
      )
        return;
      gsap.fromTo(
        ".chart-canvas > svg",
        { opacity: 0.5, y: 4 },
        {
          opacity: 1,
          y: 0,
          duration: 0.28,
          ease: "power2.out",
          clearProps: "transform,opacity",
        },
      );
    },
    {
      scope: motionScope,
      dependencies: [selectedId, range, page, mode, reducedMotion],
      revertOnUpdate: true,
    },
  );
  const observed = selected?.latest?.observed_at
    ? new Date(selected.latest.observed_at * 1000).toLocaleTimeString(
        lang === "ar" ? "ar-SA-u-nu-latn" : "en-US",
        { hour: "2-digit", minute: "2-digit" },
      )
    : "—";
  return (
    <div className="app-shell" ref={motionScope}>
      <div className="frame">
        {sidebar && (
          <div className="sidebar-shade" onClick={() => setSidebar(false)} />
        )}
        <header className="topbar">
          <a
            className="brand"
            href="#"
            onClick={(e) => {
              e.preventDefault();
              setPage("overview");
            }}
          >
            <Logo />
          </a>
          <aside className={"sidebar " + (sidebar ? "is-open" : "")}>
            <div className="drawer-brand">
              <Logo />
              <button
                className="icon-btn"
                aria-label="Close menu"
                onClick={() => setSidebar(false)}
              >
                <X size={18} />
              </button>
            </div>
            <nav aria-label="Primary">
              {(["overview", "watchlist", "alerts", "sources"] as Page[]).map(
                (p) => {
                  const count =
                    p === "watchlist"
                      ? assets.filter((a) => stars.includes(a.id)).length
                      : p === "alerts"
                        ? rules.length
                        : 0;
                  return (
                    <button
                      key={p}
                      className={"nav-item " + (page === p ? "active" : "")}
                      aria-current={page === p ? "page" : undefined}
                      onClick={() => {
                        setPage(p);
                        setSidebar(false);
                        setQuery("");
                        setFilter("all");
                      }}
                    >
                      <span>{navLabel(p)}</span>
                      {count > 0 && <b>{count}</b>}
                    </button>
                  );
                },
              )}
            </nav>
            <a
              className="nav-docs"
              href="/docs"
              target="_blank"
              rel="noreferrer"
            >
              <Code2 size={15} />
              {t("API reference", "مرجع API")}
              <ArrowUpRight size={13} />
            </a>
          </aside>
          <div className="header-actions">
            <button
              className="wallet-button"
              aria-label={wallet ? "Manage wallet" : "Connect wallet"}
              onClick={() => setWalletModal(true)}
            >
              <Wallet size={16} />
              <span>
                {wallet
                  ? wallet.slice(0, 6) + "…" + wallet.slice(-4)
                  : t("Connect wallet", "ربط المحفظة")}
              </span>
            </button>
            <button
              className="language-btn"
              onClick={() => setLang((l) => (l === "en" ? "ar" : "en"))}
              aria-label={lang === "en" ? "العربية" : "English"}
            >
              <span>{lang === "en" ? "عربي" : "EN"}</span>
            </button>
            <button
              className="icon-btn round notification-btn"
              onClick={() => setNotifications(true)}
              aria-label="Notifications"
            >
              <Bell size={17} />
            </button>
            <button
              className="icon-btn round mobile-menu"
              onClick={() => setSidebar(true)}
              aria-label="Open menu"
            >
              <Menu size={18} />
            </button>
          </div>
        </header>
        <main>
          <div className="page-heading">
            <div>
              <h1>{title}</h1>
              <p>
                {page === "overview"
                  ? t(
                      "Token price vs. independent USD reference. Invalid comparisons are suppressed.",
                      "سعر التوكن مقابل مرجع مستقل بالدولار. تُحجب المقارنات غير الصالحة.",
                    )
                  : page === "watchlist"
                    ? t(
                        "Saved assets and their latest comparison status.",
                        "الأصول المحفوظة وآخر حالة مقارنة لها.",
                      )
                    : page === "alerts"
                      ? t(
                          "Thresholds for eligible comparisons. Notifications stay in-app.",
                          "عتبات للمقارنات المؤهلة؛ الإشعارات داخل التطبيق فقط.",
                        )
                      : t(
                          "Provider configuration, endpoints and calculation policy.",
                          "إعداد المزوّدين ونقاط الوصول وسياسة الحساب.",
                        )}
              </p>
            </div>
            <div className={"mode-banner " + (mode === "live" ? "live" : "")}>
              <strong>
                {mode === "demo"
                  ? t("Demo workspace", "مساحة تجريبية")
                  : t("Live workspace", "مساحة البيانات الحية")}
              </strong>
              <span className="mode-copy">
                {mode === "demo"
                  ? t("Synthetic data", "بيانات اصطناعية")
                  : t("Backend observations", "مشاهدات الباك إند")}
              </span>
              <button
                onClick={() => changeMode(mode === "demo" ? "live" : "demo")}
              >
                {mode === "demo"
                  ? t("Switch to live", "الانتقال للحي")
                  : t("Try demo", "جرّب الوضع التجريبي")}
              </button>
            </div>
          </div>
          {mode === "live" && error && (
            <div className="error-banner">
              <TriangleAlert size={16} />
              <span>
                {t("Backend request failed: ", "فشل اتصال الباك إند: ")}
                {error}
              </span>
              <button onClick={() => void refresh()}>
                {t("Retry", "إعادة المحاولة")}
              </button>
            </div>
          )}
          {page === "overview" && (
            <section className="trade-grid">
              <div className="panel chart-panel">
                <div className="chart-head">
                  <div className="chart-info">
                    <label className="asset-selector-wrap">
                      {selected && <AssetIcon asset={selected} />}
                      <select
                        value={selected?.id || ""}
                        onChange={(e) => setSelectedId(e.target.value)}
                        aria-label="Chart asset"
                      >
                        {assets.length ? (
                          assets.map((a) => (
                            <option key={a.id} value={a.id}>
                              {a.symbol} / {a.reference_symbol}
                            </option>
                          ))
                        ) : (
                          <option value="">
                            {t("No assets", "لا توجد أصول")}
                          </option>
                        )}
                      </select>
                      <ChevronDown size={15} />
                    </label>
                    <div className="chart-number">
                      <strong>
                        {selected?.latest?.token_price_usd
                          ? Number(
                              selected.latest.token_price_usd,
                            ).toLocaleString("en-US", {
                              minimumFractionDigits: 2,
                              maximumFractionDigits: 2,
                            })
                          : "—"}
                      </strong>
                      <GapBadge asset={selected} />
                      <span>
                        {selected?.latest?.eligible
                          ? t(
                              `vs. ${selected.reference_symbol} reference`,
                              `مقابل مرجع ${selected.reference_symbol}`,
                            )
                          : t("Comparison suppressed", "المقارنة محجوبة")}
                      </span>
                    </div>
                  </div>
                  <div className="chart-controls">
                    <div
                      className="range-tabs"
                      role="group"
                      aria-label="Chart range"
                    >
                      {["1H", "24H", "7D", "30D"].map((r) => (
                        <button
                          key={r}
                          className={range === r ? "selected" : ""}
                          aria-pressed={range === r}
                          onClick={() => setRange(r)}
                        >
                          {r}
                        </button>
                      ))}
                    </div>
                    <div className="chart-tools">
                      <button
                        className="tool-btn"
                        aria-label="Add selected asset to watchlist"
                        title={t("Watchlist", "المتابعة")}
                        onClick={() => selected && toggleStar(selected.id)}
                      >
                        <Star
                          size={16}
                          fill={
                            selected && stars.includes(selected.id)
                              ? "currentColor"
                              : "none"
                          }
                        />
                      </button>
                      <button
                        className="tool-btn"
                        aria-label="Inspect selected asset"
                        title={t("Details & evidence", "التفاصيل والأدلة")}
                        onClick={() => selected && void inspect(selected)}
                      >
                        <ScanSearch size={16} />
                      </button>
                      <button
                        className="tool-btn"
                        aria-label="Refresh data"
                        title={t("Refresh", "تحديث")}
                        onClick={() => void refresh()}
                        disabled={busy}
                      >
                        <RefreshCw size={16} className={busy ? "spin" : ""} />
                      </button>
                    </div>
                  </div>
                </div>
                <CandleChart
                  candles={chartCandles}
                  mode={mode}
                  range={range}
                  lang={lang}
                  t={t}
                />
              </div>
              <AlertComposer
                asset={selected}
                assetIcon={selected ? <AssetIcon asset={selected} /> : null}
                mode={mode}
                authenticated={!!token}
                busy={busy}
                direction={builderDirection}
                threshold={builderThreshold}
                cooldown={builderCooldown}
                band={builderBand}
                error={builderError}
                observed={observed}
                quality={selected ? qualityLabel(selected) : "—"}
                t={t}
                onDirection={(v) => {
                  setBuilderDirection(v);
                  setBuilderError("");
                }}
                onThreshold={(v) => {
                  setBuilderThreshold(v);
                  setBuilderError("");
                }}
                onCooldown={(v) => {
                  setBuilderCooldown(v);
                  setBuilderError("");
                }}
                onBand={(v) => {
                  setBuilderBand(v);
                  setBuilderError("");
                }}
                onSave={() => void saveBuilder()}
                onInspect={() => {
                  if (selected) void inspect(selected);
                }}
              />
              <div className="ticker-row" aria-label="Asset cards">
                {assets.map((a) => (
                  <article
                    key={a.id}
                    className={
                      "ticker-card " + (selected?.id === a.id ? "active" : "")
                    }
                  >
                    <button
                      className="ticker-select"
                      onClick={() => setSelectedId(a.id)}
                      aria-label={`Show ${a.symbol} chart`}
                      aria-pressed={selected?.id === a.id}
                    >
                      <span className="ticker-top">
                        <AssetIcon asset={a} />
                        <span>
                          {a.symbol}
                          <em>/{a.reference_symbol}</em>
                        </span>
                        <GapBadge asset={a} />
                      </span>
                      <strong>{money(a.latest?.token_price_usd)}</strong>
                    </button>
                    {a.latest?.eligible ? (
                      <MiniPremiumChart
                        asset={a}
                        points={
                          mode === "demo"
                            ? fixtureHistory(a, range)
                            : historyKey === `${a.id}:${range}`
                              ? liveHistory
                              : []
                        }
                        range={range}
                        lang={lang}
                        demo={mode === "demo"}
                      />
                    ) : (
                      <div className="mini-unavailable">
                        <span>{qualityLabel(a)}</span>
                        <small>
                          {t("Comparison suppressed", "المقارنة محجوبة")}
                        </small>
                      </div>
                    )}
                  </article>
                ))}
              </div>
            </section>
          )}
          {(page === "overview" || page === "watchlist") && (
            <>
              <section className="panel market-panel">
                <div className="market-title">
                  <div>
                    <h2>
                      {page === "watchlist"
                        ? t("Saved assets", "الأصول المحفوظة")
                        : t("All markets", "كل الأسواق")}
                      <span className="count-badge">{filtered.length}</span>
                    </h2>
                    <p>
                      {t(
                        `${valid.length} eligible · ${assets.length - valid.length} suppressed · ${assets.length ? compact(liquidity) : "—"} tracked reserves`,
                        `${valid.length} مؤهلة · ${assets.length - valid.length} محجوبة · احتياطي ${assets.length ? compact(liquidity) : "—"}`,
                      )}
                    </p>
                  </div>
                  <div className="market-title-actions">
                    <button className="pill-btn" onClick={download}>
                      {t("Export", "تصدير")}
                    </button>
                    <button
                      className="pill-btn dark"
                      onClick={() => openRule()}
                    >
                      {t("Create alert", "إنشاء تنبيه")}
                    </button>
                  </div>
                </div>
                <div className="table-toolbar">
                  <div className="table-tabs">
                    {[
                      ["all", t("All assets", "كل الأصول")],
                      ["premium", t("Premium", "علاوة")],
                      ["discount", t("Discount", "خصم")],
                      ["review", t("Needs review", "تحتاج مراجعة")],
                    ].map(([key, label]) => (
                      <button
                        key={key}
                        className={filter === key ? "active" : ""}
                        onClick={() => setFilter(key)}
                      >
                        {label}
                        {key === "review" &&
                          assets.length - valid.length > 0 && (
                            <span>{assets.length - valid.length}</span>
                          )}
                      </button>
                    ))}
                  </div>
                  <div className="table-tools">
                    <label className="search-field">
                      <Search size={15} />
                      <input
                        ref={searchRef}
                        value={query}
                        onChange={(e) => setQuery(e.target.value)}
                        placeholder={t("Search assets…", "البحث عن أصل…")}
                        aria-label="Search assets"
                      />
                      <kbd>⌘K</kbd>
                    </label>
                    <label className="sort-select">
                      <SlidersHorizontal size={14} />
                      <select
                        value={sort}
                        onChange={(e) => setSort(e.target.value)}
                        aria-label="Sort assets"
                      >
                        <option value="premium">
                          {t("Largest gap", "أكبر فرق")}
                        </option>
                        <option value="name">{t("Name", "الاسم")}</option>
                        <option value="liquidity">
                          {t("Liquidity", "السيولة")}
                        </option>
                      </select>
                    </label>
                  </div>
                </div>
                <div className="table-scroll">
                  <table>
                    <thead>
                      <tr>
                        <th className="star-cell" />
                        <th>{t("Asset", "الأصل")}</th>
                        <th className="numeric">
                          {t("Token price", "سعر التوكن")}
                        </th>
                        <th className="numeric">{t("Reference", "المرجع")}</th>
                        <th className="numeric">
                          <span className="desktop-label">
                            {t("Premium / discount", "العلاوة / الخصم")}
                          </span>
                          <span className="mobile-label">
                            {t("Gap", "الفرق")}
                          </span>
                        </th>
                        <th className="numeric">{t("Liquidity", "السيولة")}</th>
                        <th>{t("Data quality", "جودة البيانات")}</th>
                        <th />
                      </tr>
                    </thead>
                    <tbody>
                      {filtered.map((a) => (
                        <tr
                          key={a.id}
                          className={
                            selected?.id === a.id && page === "overview"
                              ? "is-selected"
                              : ""
                          }
                        >
                          <td className="star-cell">
                            <ToggleStar
                              active={stars.includes(a.id)}
                              onClick={() => toggleStar(a.id)}
                            />
                          </td>
                          <td>
                            <button
                              className="asset-name"
                              onClick={() => void inspect(a)}
                            >
                              <AssetIcon asset={a} />
                              <span>
                                <strong>{a.name}</strong>
                                <small>
                                  {a.symbol}
                                  <span className="ticker-divider">/</span>
                                  {a.reference_symbol}
                                </small>
                                {!a.latest?.eligible && (
                                  <small className="mobile-quality">
                                    {qualityLabel(a)}
                                  </small>
                                )}
                              </span>
                            </button>
                          </td>
                          <td className="numeric strong">
                            {money(a.latest?.token_price_usd)}
                          </td>
                          <td className="numeric muted">
                            {money(a.latest?.reference_price_usd)}
                          </td>
                          <td className="numeric">
                            <GapBadge asset={a} />
                          </td>
                          <td className="numeric">
                            {a.latest?.liquidity_usd
                              ? compact(a.latest.liquidity_usd)
                              : "—"}
                          </td>
                          <td>
                            <span
                              className={
                                "quality-badge " +
                                (a.latest?.eligible ? "valid" : "warning")
                              }
                            >
                              {qualityLabel(a)}
                            </span>
                          </td>
                          <td>
                            <button
                              className="row-action"
                              onClick={() => void inspect(a)}
                              aria-label={`Inspect ${a.symbol}`}
                            >
                              <ArrowUpRight size={15} />
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {!filtered.length && (
                    <div className="empty-state">
                      <Search size={26} />
                      <h3>
                        {assets.length
                          ? t("No matching assets", "لا توجد أصول مطابقة")
                          : t(
                              "Your live workspace is ready for data",
                              "مساحتك الحية جاهزة للبيانات",
                            )}
                      </h3>
                      <p>
                        {assets.length
                          ? t(
                              "Try a different search or filter. Star an asset to add it to your watchlist.",
                              "جرّب بحثًا أو فلترًا آخر، وأضف الأصول للمتابعة بالنجمة.",
                            )
                          : t(
                              "Configure provider keys and register reviewed assets in the backend. We will never fill this table with fake live prices.",
                              "اضبط مفاتيح المزوّدين وأضف أصولًا مراجعة في الباك إند. لن نملأ هذا الجدول بأسعار حية وهمية.",
                            )}
                      </p>
                      <button
                        className="pill-btn dark"
                        onClick={() =>
                          assets.length
                            ? (setQuery(""), setFilter("all"))
                            : setPage("sources")
                        }
                      >
                        {assets.length
                          ? t("Clear filters", "مسح الفلاتر")
                          : t("View data sources", "عرض مصادر البيانات")}
                        <ArrowRight size={14} />
                      </button>
                    </div>
                  )}
                </div>
                <div className="table-footer">
                  <span>
                    {mode === "demo"
                      ? t(
                          "Illustrative fixtures · not market data",
                          "أمثلة توضيحية · ليست بيانات سوق",
                        )
                      : t(
                          "Source timestamps checked by backend",
                          "أوقات المصادر تُفحص في الباك إند",
                        )}
                  </span>
                  <span>
                    {filtered.length} {t("assets", "أصل")}
                    <span className="footer-separator">·</span>
                    {mode === "demo"
                      ? t("Demo only", "تجريبي فقط")
                      : updated
                        ? updated.toLocaleTimeString()
                        : t("Not refreshed", "لم يُحدَّث")}
                  </span>
                </div>
              </section>
              <div className="bottom-note">
                <span>
                  {t(
                    "A price gap is a signal to investigate, not a guaranteed arbitrage opportunity.",
                    "فرق السعر إشارة تستحق الفحص، وليس فرصة أربيتراج مضمونة.",
                  )}
                </span>
                <button
                  onClick={() => {
                    setPage("sources");
                    setExpanded("methodology");
                  }}
                >
                  {t("Understand the risks", "تعرّف على المخاطر")}
                </button>
              </div>
            </>
          )}
          {page === "alerts" && (
            <>
              <div className="alert-hero panel">
                <div className="large-icon">
                  <Bell size={25} />
                </div>
                <div>
                  <h2>{t("Price alerts", "تنبيهات الأسعار")}</h2>
                  <p>
                    {t(
                      "Quality-gated thresholds with hysteresis and cooldown. In-app notifications only.",
                      "عتبات مشروطة بجودة البيانات، مع نطاق إعادة تفعيل وفترة تهدئة. التنبيهات داخل التطبيق فقط.",
                    )}
                  </p>
                </div>
                <div className="alert-hero-actions">
                  {mode === "demo" && (
                    <button className="btn secondary" onClick={simulate}>
                      <FlaskConical size={15} />
                      {t("Run simulation", "تشغيل محاكاة")}
                    </button>
                  )}
                  <button className="btn primary" onClick={() => openRule()}>
                    <Plus size={15} />
                    {t("New alert", "تنبيه جديد")}
                  </button>
                </div>
              </div>
              <div className="alerts-layout">
                <section className="panel">
                  <div className="panel-heading">
                    <h2>
                      {t("Active alerts", "التنبيهات النشطة")}
                      <span className="count-badge">{rules.length}</span>
                    </h2>
                    <span className="subtle-pill">
                      {mode === "demo"
                        ? t("Local demo", "تجربة محلية")
                        : t("Wallet-scoped", "خاصة بالمحفظة")}
                    </span>
                  </div>
                  {rules.length ? (
                    <div className="rules-list">
                      {rules.map((r) => {
                        const a = assets.find((a) => a.id === r.asset_id);
                        return (
                          <div key={r.id} className="rule-row">
                            {a && <AssetIcon asset={a} />}
                            <div>
                              <strong>{a?.symbol || r.asset_id}</strong>
                              <p>
                                {t(
                                  r.direction === "absolute"
                                    ? "Either direction"
                                    : r.direction === "premium"
                                      ? "Premium"
                                      : "Discount",
                                  r.direction === "absolute"
                                    ? "في الاتجاهين"
                                    : r.direction === "premium"
                                      ? "علاوة"
                                      : "خصم",
                                )}{" "}
                                ≥ {r.threshold_pct}%
                              </p>
                              <small>
                                {t(
                                  `${r.cooldown_seconds / 60} min cooldown · ${Number(r.hysteresis_pct)}% rearm band`,
                                  `تهدئة ${r.cooldown_seconds / 60} د · نطاق ${Number(r.hysteresis_pct)}%`,
                                )}
                              </small>
                            </div>
                            <span className="quality-badge valid">
                              {t("Active", "نشط")}
                            </span>
                            <button
                              className="icon-btn danger"
                              onClick={() => void deleteRule(r.id)}
                              aria-label="Delete alert"
                            >
                              <Trash2 size={16} />
                            </button>
                          </div>
                        );
                      })}
                    </div>
                  ) : (
                    <div className="empty-state">
                      <Bell size={30} />
                      <h3>{t("No alerts yet", "لا توجد تنبيهات بعد")}</h3>
                      <p>
                        {mode === "demo"
                          ? t(
                              "Create a local test alert, then run a simulation. Nothing is sent to the backend.",
                              "أنشئ تنبيهًا محليًا، ثم شغّل المحاكاة. لن تُرسل بيانات التجربة للباك إند.",
                            )
                          : t(
                              "Connect your wallet to create and manage private alerts.",
                              "اربط محفظتك لإنشاء وإدارة تنبيهاتك الخاصة.",
                            )}
                      </p>
                      <button
                        className="btn primary"
                        onClick={() => openRule()}
                      >
                        {t("Create alert", "إنشاء تنبيه")}
                      </button>
                    </div>
                  )}
                </section>
                <section className="panel">
                  <div className="panel-heading">
                    <h2>{t("Recent activity", "النشاط الأخير")}</h2>
                    <Activity size={16} />
                  </div>
                  {events.length ? (
                    <div className="events-list">
                      {events.slice(0, 8).map((event) => (
                        <div className="event-row" key={event.id}>
                          <span className="event-icon">
                            <Zap size={14} />
                          </span>
                          <div>
                            <strong>
                              {t("Threshold crossed", "تم تجاوز العتبة")}{" "}
                              <span
                                className={
                                  Number(event.premium_pct) < 0
                                    ? "red"
                                    : "green"
                                }
                              >
                                {pct(event.premium_pct)}
                              </span>
                            </strong>
                            <p>
                              {mode === "demo"
                                ? t(
                                    "Synthetic test event",
                                    "حدث اختبار اصطناعي",
                                  )
                                : t(
                                    "Eligible backend observation",
                                    "مشاهدة مؤهلة من الباك إند",
                                  )}
                            </p>
                            <small>
                              {new Date(
                                event.created_at * 1000,
                              ).toLocaleString()}
                            </small>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="empty-state small-empty">
                      <Clock size={26} />
                      <h3>{t("All quiet for now", "لا أحداث حتى الآن")}</h3>
                      <p>
                        {t(
                          "Threshold events will appear here. Invalid observations never trigger live alerts.",
                          "ستظهر أحداث تجاوز العتبة هنا. المشاهدات غير الصالحة لا تطلق تنبيهات حية.",
                        )}
                      </p>
                    </div>
                  )}
                </section>
              </div>
            </>
          )}
          {page === "sources" && (
            <>
              <div className="sources-summary panel">
                <div className="source-summary-icon">
                  <Database size={27} />
                </div>
                <div>
                  <h2>{t("Market data sources", "مصادر بيانات السوق")}</h2>
                  <p>
                    {t(
                      "CoinGecko for identity and token data. Finnhub for the independent reference. Solana for mint verification.",
                      "CoinGecko لهوية الأصل وبيانات التوكن، وFinnhub للمرجع المستقل، وSolana للتحقق من الـMint.",
                    )}
                  </p>
                </div>
                <span
                  className={
                    "quality-badge " +
                    (backend === "online" ? "valid" : "warning")
                  }
                >
                  {backend === "online"
                    ? t("Backend online", "الباك إند متصل")
                    : t("Backend unavailable", "الباك إند غير متاح")}
                </span>
              </div>
              <div className="sources-grid">
                <section className="source-stack">
                  {[
                    {
                      id: "coingecko",
                      name: "CoinGecko",
                      sub: t(
                        "RWA identity & onchain pricing",
                        "هوية الأصل وتسعير التوكن",
                      ),
                      letter: "C",
                      color: "#8fb941",
                      configured: status?.providers.coingecko_configured,
                      paths: [
                        "/rwas/{id}?tokens=true",
                        "/onchain/networks/solana/tokens/{mint}",
                      ],
                      description: t(
                        "Maps the underlying asset to its exact Solana mint. Supplies token USD price, aggregate reserve liquidity and last-trade time.",
                        "يربط الأصل الأساسي بعنوان Mint المحدد، ويوفر سعر التوكن بالدولار والسيولة ووقت آخر تداول.",
                      ),
                    },
                    {
                      id: "finnhub",
                      name: "Finnhub",
                      sub: t(
                        "Independent USD reference & market session",
                        "مرجع مستقل بالدولار وحالة السوق",
                      ),
                      letter: "F",
                      color: "#559f9c",
                      configured: status?.providers.finnhub_configured,
                      paths: [
                        "/quote?symbol={symbol}",
                        "/stock/market-status?exchange=US",
                      ],
                      description: t(
                        "US stock and ETF reference prices. Real-time entitlement must be confirmed before valid comparisons are published.",
                        "أسعار مرجعية للأسهم والصناديق الأمريكية. يجب تأكيد صلاحية البيانات المباشرة قبل نشر المقارنة.",
                      ),
                    },
                    {
                      id: "solana",
                      name: "Solana",
                      sub: t(
                        "Finalized mint account verification",
                        "التحقق النهائي من حساب Mint",
                      ),
                      letter: "≋",
                      color: "#7f74bf",
                      configured: backend === "online",
                      paths: ["getAccountInfo · jsonParsed · finalized"],
                      description: t(
                        "Checks SPL Token / Token-2022 ownership and initialized mint status. Finalized RPC slots are evidence, not proof of backing.",
                        "يفحص ملكية SPL Token / Token-2022 وتهيئة Mint. رقم Slot ليس إثباتًا لاحتياطي الجهة المصدرة.",
                      ),
                    },
                  ].map((source) => (
                    <article className="panel source-card" key={source.id}>
                      <button
                        className="source-card-head"
                        onClick={() =>
                          setExpanded(expanded === source.id ? "" : source.id)
                        }
                      >
                        <span
                          className="source-logo"
                          style={{
                            background: source.color + "18",
                            color: source.color,
                          }}
                        >
                          {source.id === "coingecko" ? (
                            <img
                              src={providerLogos.coingecko}
                              alt="CoinGecko"
                            />
                          ) : source.id === "solana" ? (
                            <img src={providerLogos.solana} alt="Solana" />
                          ) : (
                            <Database size={22} />
                          )}
                        </span>
                        <span>
                          <strong>{source.name}</strong>
                          <small>{source.sub}</small>
                        </span>
                        <span
                          className={
                            "quality-badge " +
                            (source.configured ? "valid" : "warning")
                          }
                        >
                          {source.id === "solana"
                            ? t("Per observation", "لكل مشاهدة")
                            : source.configured
                              ? t("Configured", "مهيأ")
                              : t("Setup needed", "يحتاج إعدادًا")}
                        </span>
                        <ChevronDown
                          size={16}
                          className={expanded === source.id ? "rotate" : ""}
                        />
                      </button>
                      {expanded === source.id && (
                        <div className="source-card-body">
                          <p>{source.description}</p>
                          {source.paths.map((path) => (
                            <code key={path}>{path}</code>
                          ))}
                          {source.id === "coingecko" && (
                            <a
                              href="https://docs.coingecko.com/reference/rwa-overview"
                              target="_blank"
                              rel="noreferrer"
                            >
                              {t("Official documentation", "التوثيق الرسمي")}
                              <ExternalLink size={12} />
                            </a>
                          )}
                          {source.id === "solana" && (
                            <span className="fine-print">
                              {t(
                                "RPC reachability and asset mint validation are confirmed per observation, not by this configuration badge.",
                                "توافر RPC والتحقق من Mint يُفحصان في كل مشاهدة؛ هذه الشارة لا تثبت الاتصال بالشبكة.",
                              )}
                            </span>
                          )}
                        </div>
                      )}
                    </article>
                  ))}
                </section>
                <aside className="panel setup-panel">
                  <div className="panel-heading">
                    <h2>
                      {t("Live setup checklist", "قائمة تفعيل البيانات الحية")}
                    </h2>
                    <Code2 size={16} />
                  </div>
                  <div className="setup-step">
                    <b>1</b>
                    <div>
                      <strong>
                        {t("Add provider credentials", "أضف مفاتيح المزوّدين")}
                      </strong>
                      <p>
                        {t(
                          "Keep API keys server-side in .env. Never paste them into this interface.",
                          "احتفظ بالمفاتيح في .env على الخادم، ولا تلصقها في الواجهة.",
                        )}
                      </p>
                    </div>
                  </div>
                  <div className="setup-step">
                    <b>2</b>
                    <div>
                      <strong>
                        {t("Review and register assets", "راجع الأصول وسجّلها")}
                      </strong>
                      <p>
                        {t(
                          "Verify mint, reference ticker and issuer units-per-token.",
                          "تحقق من Mint والرمز المرجعي ونسبة تمثيل التوكن.",
                        )}
                      </p>
                    </div>
                  </div>
                  <div className="setup-step">
                    <b>3</b>
                    <div>
                      <strong>
                        {t("Start the collector", "شغّل عامل الجمع")}
                      </strong>
                      <p>
                        {t(
                          "History grows from collected data, never invented backfills.",
                          "ينشأ السجل من بيانات مجمعة؛ لا نختلق سجلًا سابقًا.",
                        )}
                      </p>
                    </div>
                  </div>
                  <button
                    className="btn secondary"
                    onClick={() => window.open("/docs", "_blank", "noopener")}
                  >
                    <Code2 size={14} />
                    {t("Open API playground", "فتح توثيق API")}
                    <ArrowUpRight size={13} />
                  </button>
                </aside>
              </div>
              <section className="panel methodology">
                <button
                  onClick={() =>
                    setExpanded(expanded === "methodology" ? "" : "methodology")
                  }
                >
                  <span>
                    <ShieldCheck size={19} />
                    <strong>
                      {t("The calculation & its limits", "الحساب وحدوده")}
                    </strong>
                  </span>
                  <ChevronDown size={17} />
                </button>
                {expanded === "methodology" && (
                  <div className="methodology-body">
                    <div className="formula">
                      premium % = (token price / (reference price × units per
                      token) − 1) × 100
                    </div>
                    <div className="method-grid">
                      <p>
                        <strong>
                          {t(
                            "Fail closed, not misleading",
                            "حجب المقارنة بدل التضليل",
                          )}
                        </strong>
                        {t(
                          "Closed markets, stale or missing timestamps, weak liquidity, unreviewed ratios and unconfirmed entitlements suppress the premium and live alerts.",
                          "إغلاق السوق وقِدم التوقيت وضعف السيولة وعدم مراجعة النسبة أو تأكيد الاشتراك تمنع نشر العلاوة وإطلاق التنبيهات الحية.",
                        )}
                      </p>
                      <p>
                        <strong>
                          {t(
                            "Know what this does not prove",
                            "اعرف ما لا يثبته النظام",
                          )}
                        </strong>
                        {t(
                          "Last-trade time is a freshness proxy. Reserve liquidity is not executable depth. Checksums are not onchain attestations, and mint verification is not proof of issuer reserves.",
                          "آخر تداول مؤشر حداثة، والاحتياطي ليس عمق تنفيذ. البصمة ليست توثيقًا على السلسلة، والتحقق من Mint ليس إثبات احتياطي للمُصدر.",
                        )}
                      </p>
                    </div>
                  </div>
                )}
              </section>
            </>
          )}
          <footer className="main-footer">
            <div>
              <span>
                Stracker <span className="footer-separator">/</span>
                {t("Independent hackathon project.", "مشروع هاكثون مستقل.")}
              </span>
            </div>
            <span>
              {t("Data providers:", "مزودو البيانات:")}{" "}
              <a
                href="https://www.coingecko.com/en/api"
                target="_blank"
                rel="noreferrer"
              >
                CoinGecko
              </a>
              <span className="footer-separator">·</span>Finnhub
              <span className="footer-separator">·</span>Solana
            </span>
          </footer>
        </main>
      </div>
      <AnimatePresence initial={false}>
        {toast && (
          <motion.div {...fade} className="toast" role="status">
            <CheckCircle2 size={17} />
            <span>{toast}</span>
            <button onClick={() => setToast("")} aria-label="Dismiss">
              <X size={15} />
            </button>
          </motion.div>
        )}
      </AnimatePresence>
      <AnimatePresence initial={false}>
        {walletModal && (
          <motion.div
            {...fade}
            className="modal-backdrop"
            onClick={() => setWalletModal(false)}
          >
            <motion.section
              {...modalMotion}
              className="modal wallet-modal"
              role="dialog"
              aria-modal="true"
              aria-label="Connect wallet"
              onClick={(e) => e.stopPropagation()}
            >
              <button
                className="modal-close icon-btn"
                aria-label="Close wallet dialog"
                onClick={() => setWalletModal(false)}
              >
                <X size={20} />
              </button>
              <div className="modal-hero-icon">
                <Wallet size={25} />
              </div>
              <h2>
                {wallet
                  ? t("Wallet connected", "المحفظة متصلة")
                  : t("Connect a Solana wallet", "ربط محفظة Solana")}
              </h2>
              <p>
                {t(
                  "A signed message verifies ownership. No transactions, token approvals, or spending permissions.",
                  "توقيع الرسالة يثبت الملكية. لا معاملات أو موافقات توكن أو صلاحيات صرف.",
                )}
              </p>
              {wallet ? (
                <>
                  <code className="wallet-address">{wallet}</code>
                  <button
                    className="btn secondary full"
                    onClick={() => {
                      setToken(null);
                      setWallet("");
                      setLiveRules([]);
                      setLiveEvents([]);
                      setWalletModal(false);
                    }}
                  >
                    <LogOut size={15} />
                    {t("Disconnect session", "فصل الجلسة")}
                  </button>
                </>
              ) : (
                <>
                  <button
                    className="provider-button"
                    aria-label="Phantom"
                    onClick={() => void connect("phantom")}
                    disabled={walletBusy}
                  >
                    <span className="phantom-icon">◕</span>
                    <strong>Phantom</strong>
                    {walletBusy ? (
                      <LoaderCircle size={17} className="spin" />
                    ) : (
                      <ArrowUpRight size={17} />
                    )}
                  </button>
                  <button
                    className="provider-button"
                    aria-label="Solflare"
                    onClick={() => void connect("solflare")}
                    disabled={walletBusy}
                  >
                    <span className="solflare-icon">✳</span>
                    <strong>Solflare</strong>
                    <ArrowUpRight size={17} />
                  </button>
                  <div className="modal-note">
                    <ShieldCheck size={15} />
                    {t(
                      "Never enter a seed phrase or private key. Demo alerts work without connecting a wallet.",
                      "لا تُدخل عبارة استرداد أو مفتاحًا خاصًا. التنبيهات التجريبية تعمل دون محفظة.",
                    )}
                  </div>
                </>
              )}
            </motion.section>
          </motion.div>
        )}
      </AnimatePresence>
      <AnimatePresence initial={false}>
        {ruleModal && (
          <motion.div
            {...fade}
            className="modal-backdrop"
            onClick={() => setRuleModal(false)}
          >
            <motion.section
              {...modalMotion}
              className="modal"
              role="dialog"
              aria-modal="true"
              aria-label="Create price alert"
              onClick={(e) => e.stopPropagation()}
            >
              <button
                className="modal-close icon-btn"
                aria-label="Close alert dialog"
                onClick={() => setRuleModal(false)}
              >
                <X size={20} />
              </button>
              <div className="modal-eyebrow">
                <Bell size={14} />
                {mode === "demo"
                  ? t("Demo alert", "تنبيه تجريبي")
                  : t("Private alert", "تنبيه خاص")}
              </div>
              <h2>{t("Create a price alert", "إنشاء تنبيه سعر")}</h2>
              <p>
                {t(
                  "Get an in-app event when an eligible price gap crosses your threshold.",
                  "استقبل حدثًا داخل التطبيق عندما يتجاوز فرق سعر مؤهل العتبة.",
                )}
              </p>
              <form
                onSubmit={(e) => void saveRule(e)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    void saveRule(e);
                  }
                }}
              >
                <label>
                  {t("Asset", "الأصل")}
                  <select
                    value={ruleAsset}
                    onChange={(e) => setRuleAsset(e.target.value)}
                  >
                    {assets.map((a) => (
                      <option key={a.id} value={a.id}>
                        {a.symbol} — {a.name}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  {t("Trigger direction", "اتجاه التنبيه")}
                  <div className="direction-options">
                    {(
                      ["absolute", "premium", "discount"] as Rule["direction"][]
                    ).map((d) => (
                      <button
                        type="button"
                        key={d}
                        className={direction === d ? "active" : ""}
                        onClick={() => setDirection(d)}
                      >
                        {d === "absolute" ? (
                          <Activity size={14} />
                        ) : d === "premium" ? (
                          <ArrowUpRight size={14} />
                        ) : (
                          <ArrowDownLeft size={14} />
                        )}{" "}
                        {d === "absolute"
                          ? t("Either", "الاتجاهان")
                          : d === "premium"
                            ? t("Premium", "علاوة")
                            : t("Discount", "خصم")}
                      </button>
                    ))}
                  </div>
                </label>
                <label>
                  {t("Threshold", "العتبة")}
                  <div className="threshold-input">
                    <input
                      aria-label="Threshold percentage"
                      type="number"
                      min="0.100001"
                      max="100"
                      step="any"
                      value={threshold}
                      onChange={(e) => setThreshold(e.target.value)}
                      required
                    />
                    <span>%</span>
                  </div>
                </label>
                <div className="rule-settings">
                  <span>
                    <Clock size={14} />
                    {t("5 min cooldown", "تهدئة 5 دقائق")}
                  </span>
                  <span>
                    <SlidersHorizontal size={14} />
                    {t("0.1% hysteresis", "نطاق إعادة تفعيل 0.1%")}
                  </span>
                </div>
                {mode === "demo" && (
                  <div className="modal-note">
                    <FlaskConical size={16} />
                    {t(
                      "Stored in this browser only. Synthetic fixtures never create backend alerts.",
                      "محفوظ في هذا المتصفح فقط؛ بيانات التجربة لا تُنشئ تنبيهات في الباك إند.",
                    )}
                  </div>
                )}
                {formError && (
                  <div className="form-error" role="alert">
                    {formError}
                  </div>
                )}
                <button
                  type="button"
                  onClick={(e) => void saveRule(e)}
                  className="btn primary full"
                  disabled={busy}
                >
                  {busy ? (
                    <LoaderCircle className="spin" size={16} />
                  ) : (
                    <Bell size={15} />
                  )}{" "}
                  {t("Create alert", "إنشاء التنبيه")}
                </button>
              </form>
            </motion.section>
          </motion.div>
        )}
      </AnimatePresence>
      <AnimatePresence initial={false}>
        {detail && (
          <motion.div
            {...fade}
            className="drawer-backdrop"
            onClick={() => setDetail(null)}
          >
            <motion.aside
              {...drawerMotion}
              className="detail-drawer"
              role="dialog"
              aria-modal="true"
              aria-label="Asset details"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="drawer-top">
                <span>{t("Asset details", "تفاصيل الأصل")}</span>
                <button
                  className="icon-btn"
                  onClick={() => setDetail(null)}
                  aria-label="Close asset details"
                >
                  <X size={20} />
                </button>
              </div>
              <div className="detail-title">
                <AssetIcon asset={detail} />
                <div>
                  <h2>{detail.symbol}</h2>
                  <p>{detail.name}</p>
                </div>
                <ToggleStar
                  active={stars.includes(detail.id)}
                  onClick={() => toggleStar(detail.id)}
                />
              </div>
              <div className="detail-mode">
                <span
                  className={
                    "quality-badge " + (mode === "demo" ? "warning" : "valid")
                  }
                >
                  {mode === "demo"
                    ? t(
                        "Synthetic fixture · not market data",
                        "مثال اصطناعي · ليس بيانات سوق",
                      )
                    : t("Backend observation", "مشاهدة الباك إند")}
                </span>
              </div>
              <div className="detail-tabs">
                <button
                  className={detailTab === "overview" ? "active" : ""}
                  onClick={() => setDetailTab("overview")}
                >
                  <Eye size={14} />
                  {t("Overview", "نظرة عامة")}
                </button>
                <button
                  className={detailTab === "evidence" ? "active" : ""}
                  onClick={() => setDetailTab("evidence")}
                >
                  {t("Evidence", "الأدلة")}
                </button>
              </div>
              {detailTab === "overview" ? (
                <>
                  <div className="detail-premium">
                    <span>{t("Premium / discount", "العلاوة / الخصم")}</span>
                    <strong
                      className={
                        Number(detail.latest?.premium_pct) < 0 ? "red" : "green"
                      }
                    >
                      {pct(detail.latest?.premium_pct)}
                    </strong>
                    <p>
                      {detail.latest?.eligible
                        ? t(
                            "Eligible under the displayed data policy",
                            "مؤهلة وفق سياسة البيانات المعروضة",
                          )
                        : t(
                            "Suppressed by quality policy",
                            "محجوبة وفق سياسة الجودة",
                          )}
                    </p>
                  </div>
                  <div className="detail-metrics">
                    <div>
                      <span>{t("Token price", "سعر التوكن")}</span>
                      <strong>{money(detail.latest?.token_price_usd)}</strong>
                    </div>
                    <div>
                      <span>{t("Reference price", "السعر المرجعي")}</span>
                      <strong>
                        {money(detail.latest?.reference_price_usd)}
                      </strong>
                    </div>
                    <div>
                      <span>{t("Reserve liquidity", "سيولة الاحتياطي")}</span>
                      <strong>
                        {detail.latest?.liquidity_usd
                          ? compact(detail.latest.liquidity_usd)
                          : "—"}
                      </strong>
                    </div>
                    <div>
                      <span>
                        {t("Units per token", "وحدات الأصل لكل توكن")}
                      </span>
                      <strong>{detail.units_per_token}</strong>
                    </div>
                  </div>
                  <h3 className="detail-section-title">
                    {t("Comparison quality", "جودة المقارنة")}
                  </h3>
                  {detail.latest?.eligible ? (
                    <div className="detail-good">
                      <CheckCircle2 size={17} />
                      <div>
                        <strong>
                          {t("Quality checks passed", "اجتازت فحوص الجودة")}
                        </strong>
                        <p>
                          {mode === "demo"
                            ? t(
                                "This is a preconfigured synthetic scenario, not a live verification.",
                                "هذا سيناريو اصطناعي معد مسبقًا، وليس تحققًا حيًا.",
                              )
                            : t(
                                "See the evidence tab for source timestamps and policy.",
                                "راجع الأدلة لتوقيت المصادر والسياسة المستخدمة.",
                              )}
                        </p>
                      </div>
                    </div>
                  ) : (
                    <div className="detail-warnings">
                      {(detail.latest?.reasons || ["no_observations"]).map(
                        (r) => (
                          <div key={r}>
                            <TriangleAlert size={15} />
                            <span>{reasonLabel[r] || r}</span>
                          </div>
                        ),
                      )}
                    </div>
                  )}
                  <h3 className="detail-section-title">
                    {t("Onchain identity", "هوية الأصل على السلسلة")}
                  </h3>
                  <div className="mint-block">
                    <span>Solana mint</span>
                    <code>
                      {detail.mint ||
                        t(
                          "Not assigned — synthetic fixture",
                          "غير محدد — مثال اصطناعي",
                        )}
                    </code>
                    {detail.mint && (
                      <button
                        className="text-btn"
                        onClick={() => void copy(detail.mint!)}
                      >
                        <Copy size={13} />
                        {t("Copy mint", "نسخ Mint")}
                      </button>
                    )}
                  </div>
                  <button
                    className="btn primary full"
                    onClick={() => {
                      openRule(detail.id);
                      setDetail(null);
                    }}
                  >
                    <Bell size={15} />
                    {t("Create price alert", "إنشاء تنبيه سعر")}
                  </button>
                </>
              ) : (
                <div className="evidence-view">
                  {evidenceBusy ? (
                    <div className="empty-state">
                      <LoaderCircle className="spin" />
                    </div>
                  ) : mode === "demo" ? (
                    <>
                      <div className="modal-note">
                        <FlaskConical size={17} />
                        {t(
                          "No fabricated blockchain proof. This fixture has no verified mint, finalized slot, or real source receipt.",
                          "لا نختلق إثباتات بلوكتشين. هذا المثال بلا Mint متحقق منه أو Slot نهائي أو إيصال مصدر حقيقي.",
                        )}
                      </div>
                      <pre>
                        {JSON.stringify(
                          {
                            mode: "SYNTHETIC_FIXTURE",
                            persisted: false,
                            asset: detail.symbol,
                            token_price: detail.latest?.token_price_usd,
                            reference_price: detail.latest?.reference_price_usd,
                            units_per_token: detail.units_per_token,
                            premium_pct: detail.latest?.premium_pct,
                            quality_reasons: detail.latest?.reasons,
                            onchain_attestation: false,
                          },
                          null,
                          2,
                        )}
                      </pre>
                    </>
                  ) : evidence ? (
                    <>
                      <div className="evidence-label">
                        <ShieldCheck size={16} />
                        {evidence.checksum_valid
                          ? t(
                              "Stored checksum valid",
                              "بصمة البيانات المخزنة صحيحة",
                            )
                          : t("Review evidence", "راجع الأدلة")}
                        <button
                          className="icon-btn"
                          onClick={() =>
                            void copy(JSON.stringify(evidence, null, 2))
                          }
                          aria-label="Copy evidence"
                        >
                          <Copy size={15} />
                        </button>
                      </div>
                      <pre>{JSON.stringify(evidence, null, 2)}</pre>
                      <p className="fine-print">
                        {t(
                          "A checksum supports reproducibility; it is not an immutable or onchain attestation.",
                          "البصمة تدعم إعادة إنتاج الحساب، وليست إثباتًا غير قابل للتغيير أو منشورًا على السلسلة.",
                        )}
                      </p>
                    </>
                  ) : (
                    <div className="empty-state">
                      <Database size={25} />
                      <h3>{t("No receipt yet", "لا يوجد إيصال بعد")}</h3>
                      <p>
                        {t(
                          "The collector has not stored an observation for this asset.",
                          "لم يخزن العامل مشاهدة لهذا الأصل بعد.",
                        )}
                      </p>
                    </div>
                  )}
                </div>
              )}
            </motion.aside>
          </motion.div>
        )}
      </AnimatePresence>
      <AnimatePresence initial={false}>
        {notifications && (
          <motion.div
            {...fade}
            className="drawer-backdrop"
            onClick={() => setNotifications(false)}
          >
            <motion.aside
              {...drawerMotion}
              className="detail-drawer notifications-drawer"
              role="dialog"
              aria-modal="true"
              aria-label="Notifications"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="drawer-top">
                <strong>{t("Notifications", "الإشعارات")}</strong>
                <button
                  className="icon-btn"
                  aria-label="Close notifications"
                  onClick={() => setNotifications(false)}
                >
                  <X size={19} />
                </button>
              </div>
              <div className="notification-summary">
                <Bell size={22} />
                <h2>{t("Alert activity", "نشاط التنبيهات")}</h2>
                <p>
                  {mode === "demo"
                    ? t(
                        "Synthetic events, stored in this browser.",
                        "أحداث اصطناعية محفوظة في هذا المتصفح.",
                      )
                    : t(
                        "Private events from eligible backend observations.",
                        "أحداث خاصة من مشاهدات مؤهلة في الباك إند.",
                      )}
                </p>
              </div>
              {events.length ? (
                <>
                  {unread > 0 && (
                    <button
                      className="text-btn mark-read"
                      onClick={async () => {
                        const at = Math.floor(Date.now() / 1000);
                        if (mode === "demo")
                          setDemoEvents((s) =>
                            s.map((e) => ({ ...e, read_at: at })),
                          );
                        else {
                          try {
                            await Promise.all(
                              events
                                .filter((e) => !e.read_at)
                                .map((e) =>
                                  api(`/v1/events/${e.id}/read`, {
                                    method: "PATCH",
                                  }),
                                ),
                            );
                            await refreshPrivate();
                          } catch (e) {
                            notify(String(e));
                          }
                        }
                      }}
                    >
                      <CheckCheck size={15} />
                      {t("Mark all read", "تحديد الكل كمقروء")}
                    </button>
                  )}
                  {events.map((e) => (
                    <div className="event-row" key={e.id}>
                      <span className="event-icon">
                        <Zap size={15} />
                      </span>
                      <div>
                        <strong>
                          {t("Threshold event", "حدث تجاوز عتبة")}{" "}
                          {pct(e.premium_pct)}
                        </strong>
                        <p>{new Date(e.created_at * 1000).toLocaleString()}</p>
                      </div>
                      {!e.read_at && (
                        <small className="unread-label">
                          {t("Unread", "غير مقروء")}
                        </small>
                      )}
                    </div>
                  ))}
                </>
              ) : (
                <div className="empty-state">
                  <Bell size={28} />
                  <h3>{t("Nothing to review yet", "لا إشعارات للمراجعة")}</h3>
                  <p>
                    {t(
                      "Create an alert to start monitoring meaningful gaps.",
                      "أنشئ تنبيهًا لبدء متابعة فروق الأسعار المهمة.",
                    )}
                  </p>
                  <button
                    className="btn primary"
                    onClick={() => {
                      setNotifications(false);
                      setPage("alerts");
                      openRule();
                    }}
                  >
                    <Plus size={14} />
                    {t("Create alert", "إنشاء تنبيه")}
                  </button>
                </div>
              )}
            </motion.aside>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
