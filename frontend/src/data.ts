export type Snapshot = {
  id: string;
  observed_at: number;
  token_price_usd: string | null;
  reference_price_usd: string | null;
  fair_value_usd?: string | null;
  premium_pct: string | null;
  liquidity_usd: string | null;
  token_at?: number | null;
  reference_at?: number | null;
  market_open: boolean | null;
  eligible: boolean;
  reasons: string[];
  evidence_sha256?: string;
};
export type Asset = {
  id: string;
  symbol: string;
  name: string;
  reference_symbol: string;
  mint: string | null;
  network?: string;
  rwa_id?: string;
  units_per_token: string;
  ratio_review_url?: string;
  enabled?: boolean;
  latest: Snapshot | null;
  color?: string;
  letter?: string;
};
export type Rule = {
  id: string;
  asset_id: string;
  direction: "premium" | "discount" | "absolute";
  threshold_pct: string;
  cooldown_seconds: number;
  hysteresis_pct: string;
  enabled: boolean;
  armed?: boolean;
  last_fired_at?: number;
};
export type Notice = {
  id: string;
  alert_id: string;
  premium_pct: string;
  created_at: number;
  snapshot_id?: string;
  read_at?: number | null;
};
export type Point = { time: number; value: number; reference?: number };
const now = Math.floor(Date.now() / 1000);
const make = (
  id: string,
  symbol: string,
  name: string,
  ref: string,
  price: string,
  reference: string,
  premium: string | null,
  liquidity: string,
  color: string,
  letter: string,
  reasons: string[] = [],
): Asset => ({
  id: "demo-" + id,
  symbol,
  name,
  reference_symbol: ref,
  mint: null,
  units_per_token: "1",
  network: "solana",
  color,
  letter,
  latest: {
    id: "fixture-" + id,
    observed_at: now,
    token_price_usd: price,
    reference_price_usd: reference,
    premium_pct: premium,
    liquidity_usd: liquidity,
    market_open: !reasons.includes("market_closed"),
    eligible: !reasons.length,
    reasons,
  },
});
// Deliberately synthetic fixtures. Not market data, not persisted by the backend.
export const demoAssets: Asset[] = [
  make(
    "nvda",
    "NVDAx",
    "NVIDIA",
    "NVDA",
    "183.24",
    "181.50",
    "0.958678",
    "2840000",
    "#7aaf36",
    "N",
  ),
  make(
    "aapl",
    "AAPLx",
    "Apple",
    "AAPL",
    "258.61",
    "257.90",
    "0.275301",
    "1920000",
    "#89919d",
    "A",
  ),
  make(
    "tsla",
    "TSLAx",
    "Tesla",
    "TSLA",
    "409.82",
    "414.20",
    "-1.057460",
    "1540000",
    "#d45b5b",
    "T",
  ),
  make(
    "spy",
    "SPYx",
    "S&P 500 ETF",
    "SPY",
    "686.23",
    "685.40",
    "0.121097",
    "3260000",
    "#5470b7",
    "S",
  ),
  make(
    "msft",
    "MSFTx",
    "Microsoft",
    "MSFT",
    "492.60",
    "490.10",
    null,
    "980000",
    "#36a5ad",
    "M",
    ["reference_stale", "quote_time_skew"],
  ),
  make(
    "gold",
    "GLDx",
    "Gold ETF",
    "GLD",
    "391.42",
    "389.80",
    null,
    "17400",
    "#c29c45",
    "G",
    ["insufficient_liquidity"],
  ),
];
/** Seeded synthetic observations, shared by the mini charts and OHLC aggregation.
 * These are demo premium values, never token-price or volume observations.
 */
export function fixtureHistory(
  asset: Asset,
  range: string,
  count = 240,
): Point[] {
  if (!asset.latest?.eligible || asset.latest.premium_pct == null) return [];
  const days =
    range === "1H" ? 1 / 24 : range === "24H" ? 1 : range === "7D" ? 7 : 30;
  let seed = 2166136261;
  for (const c of asset.id + range)
    seed = Math.imul(seed ^ c.charCodeAt(0), 16777619) >>> 0;
  const random = () => {
    seed ^= seed << 13;
    seed ^= seed >>> 17;
    seed ^= seed << 5;
    return (seed >>> 0) / 4294967296;
  };
  const n = Math.max(2, count);
  const p = Number(asset.latest.premium_pct);
  const volatility =
    asset.reference_symbol === "SPY"
      ? 0.022
      : asset.reference_symbol === "TSLA"
        ? 0.057
        : 0.038;
  const trend = (random() - 0.5) * 0.65;
  const values: number[] = [];
  let walk = 0;
  for (let i = 0; i < n; i++) {
    const shock = (random() + random() + random() - 1.5) * volatility;
    walk = walk * 0.985 + shock;
    values.push(walk);
  }
  const last = values[n - 1];
  return values.map((value, i) => ({
    time: now - Math.round((1 - i / (n - 1)) * days * 86400),
    value: Number((p + value - last + trend * (1 - i / (n - 1))).toFixed(6)),
  }));
}
export const money = (v: string | number | null | undefined) =>
  v == null
    ? "—"
    : Number(v).toLocaleString("en-US", {
        style: "currency",
        currency: "USD",
        maximumFractionDigits: 2,
      });
export const compact = (v: string | number) => {
  const n = Number(v);
  return n >= 1e6
    ? "$" + (n / 1e6).toFixed(2) + "M"
    : n >= 1e3
      ? "$" + (n / 1e3).toFixed(1) + "K"
      : money(n);
};
export const pct = (v: string | number | null | undefined) =>
  v == null ? "—" : (Number(v) > 0 ? "+" : "") + Number(v).toFixed(2) + "%";
export const reasonLabel: Record<string, string> = {
  reference_stale: "Reference is stale",
  token_stale: "Token quote is stale",
  quote_time_skew: "Quote timestamps differ",
  market_closed: "Reference market closed",
  insufficient_liquidity: "Low liquidity",
  collector_stale: "Collector needs refresh",
  reference_entitlement_unconfirmed: "Real-time access unconfirmed",
  unverified_solana_mint: "Mint not verified",
  ratio_review_required: "Ratio review required",
};
export type Candle = {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
};
/**
 * Deterministic synthetic premium path for the demo. Every candle is
 * aggregated from the same dense series, so OHLC values stay internally
 * consistent and the final close equals the fixture's displayed premium.
 */
export function fixtureCandles(
  asset: Asset,
  range: string,
  count = 40,
): Candle[] {
  const per = 6;
  const series = fixtureHistory(asset, range, count * per);
  if (!series.length) return [];
  const values = series.map((point) => point.value);
  const candles: Candle[] = [];
  for (let c = 0; c < count; c++) {
    const slice = values.slice(c * per, c * per + per);
    const open = c ? candles[c - 1].close : slice[0];
    const close = slice[per - 1];
    candles.push({
      time: series[c * per + per - 1].time,
      open,
      close,
      high: Math.max(open, ...slice),
      low: Math.min(open, ...slice),
    });
  }
  return candles;
}
/** Bucket real observations into candles without inventing missing buckets. */
export function pointsToCandles(points: Point[], count = 40): Candle[] {
  if (!points.length) return [];
  const per = Math.max(1, Math.ceil(points.length / count));
  const result: Candle[] = [];
  for (let i = 0; i < points.length; i += per) {
    const slice = points.slice(i, i + per);
    const values = slice.map((x) => x.value);
    result.push({
      time: slice[slice.length - 1].time,
      open: values[0],
      close: values[values.length - 1],
      high: Math.max(...values),
      low: Math.min(...values),
    });
  }
  return result;
}
