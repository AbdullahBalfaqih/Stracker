"use client";
import { useId, useMemo, useRef, useState, useEffect } from "react";
import { motion, useReducedMotion } from "framer-motion";
import { pct, type Asset, type Point } from "./data";
import { premiumGeometry } from "./chart-geometry";

type Props = {
  asset: Asset;
  points: Point[];
  range: string;
  lang: "en" | "ar";
  demo: boolean;
};
export default function MiniPremiumChart({
  asset,
  points,
  range,
  lang,
  demo,
}: Props) {
  const id = useId().replaceAll(":", "");
  const plot = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(240);
  const [active, setActive] = useState<number | null>(null);
  const reduced = useReducedMotion();
  const hasData = points.length > 1;
  useEffect(() => {
    const element = plot.current;
    if (!element) return;
    const observer = new ResizeObserver(([entry]) =>
      setWidth(Math.max(120, entry.contentRect.width)),
    );
    observer.observe(element);
    return () => observer.disconnect();
  }, [hasData]);
  useEffect(() => setActive(null), [asset.id, range]);
  const g = useMemo(() => premiumGeometry(points, width), [points, width]);
  const t = (en: string, ar: string) => (lang === "ar" ? ar : en);
  if (!g)
    return (
      <div className="mini-unavailable">
        <span>{t("No history loaded", "لم يُحمّل السجل")}</span>
        <small>
          {t(
            "Select this asset to load observations",
            "اختر الأصل لتحميل المشاهدات",
          )}
        </small>
      </div>
    );
  const index =
    active === null
      ? g.points.length - 1
      : Math.min(active, g.points.length - 1);
  const point = g.points[index];
  const color =
    g.points[g.points.length - 1].value < 0
      ? "var(--red-ink)"
      : "var(--mint-ink)";
  const time = (p: Point) =>
    new Date(p.time * 1000).toLocaleString(
      lang === "ar" ? "ar-SA-u-ca-gregory-nu-latn" : "en-US",
      range === "1H" || range === "24H"
        ? { hour: "2-digit", minute: "2-digit", hour12: false }
        : {
            month: "short",
            day: "numeric",
            hour: "2-digit",
            minute: "2-digit",
            hour12: false,
          },
    );
  const pick = (clientX: number) => {
    const box = plot.current!.getBoundingClientRect();
    const x = ((clientX - box.left) / box.width) * width;
    const target =
      g.points[0].time +
      Math.max(0, Math.min(1, (x - g.left) / (g.right - g.left))) *
        (g.points[g.points.length - 1].time - g.points[0].time);
    let lo = 0,
      hi = g.points.length - 1;
    while (lo < hi) {
      const mid = (lo + hi) >> 1;
      if (g.points[mid].time < target) lo = mid + 1;
      else hi = mid;
    }
    if (lo > 0 && target - g.points[lo - 1].time < g.points[lo].time - target)
      lo--;
    setActive(lo);
  };
  return (
    <div
      className="mini-chart"
      data-points={g.points.length}
      data-range={range}
    >
      <div className="mini-caption">
        <span className={active !== null ? "mini-caption-value" : ""}>
          {active === null
            ? t("Premium / discount", "العلاوة / الخصم")
            : pct(point.value)}
        </span>
        <span>
          {active === null
            ? (demo ? t("Demo · ", "تجريبي · ") : "") + range.toLowerCase()
            : time(point)}
        </span>
      </div>
      <div
        ref={plot}
        className="mini-plot"
        role="slider"
        tabIndex={0}
        aria-label={`${asset.symbol} premium history`}
        aria-orientation="horizontal"
        aria-valuemin={0}
        aria-valuemax={g.points.length - 1}
        aria-valuenow={index}
        aria-valuetext={`${pct(point.value)} · ${time(point)}${demo ? " · synthetic demo" : ""}`}
        onPointerMove={(e) => pick(e.clientX)}
        onPointerDown={(e) => {
          pick(e.clientX);
          if (e.pointerType !== "mouse")
            e.currentTarget.setPointerCapture(e.pointerId);
        }}
        onPointerCancel={() => setActive(null)}
        onPointerLeave={(e) => {
          if (
            e.pointerType === "mouse" &&
            document.activeElement !== plot.current
          )
            setActive(null);
        }}
        onFocus={() => setActive((current) => current ?? g.points.length - 1)}
        onBlur={() => setActive(null)}
        onKeyDown={(e) => {
          if (
            !["ArrowLeft", "ArrowRight", "Home", "End", "Escape"].includes(
              e.key,
            )
          )
            return;
          e.preventDefault();
          if (e.key === "Escape") {
            setActive(null);
            e.currentTarget.blur();
            return;
          }
          setActive(
            e.key === "Home"
              ? 0
              : e.key === "End"
                ? g.points.length - 1
                : Math.max(
                    0,
                    Math.min(
                      g.points.length - 1,
                      index + (e.key === "ArrowRight" ? 1 : -1),
                    ),
                  ),
          );
        }}
      >
        <svg
          viewBox={`0 0 ${width} 86`}
          width="100%"
          height="86"
          aria-hidden="true"
        >
          <defs>
            <linearGradient id={`mini-fill-${id}`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={color} stopOpacity=".12" />
              <stop offset="100%" stopColor={color} stopOpacity="0" />
            </linearGradient>
            <clipPath id={`mini-clip-${id}`}>
              <rect x="0" y="0" width={g.right + 5} height="86" />
            </clipPath>
          </defs>
          {[g.high, g.low].map((v, i) => (
            <g key={i}>
              <line
                x1={g.left}
                x2={g.right}
                y1={g.y(v)}
                y2={g.y(v)}
                className="mini-grid"
              />
              <text
                x={width - 1}
                y={g.y(v) + 3}
                textAnchor="end"
                className="mini-axis"
              >
                {v.toFixed(2)}%
              </text>
            </g>
          ))}
          <g clipPath={`url(#mini-clip-${id})`}>
            <motion.path
              key={`area-${range}`}
              d={g.area}
              fill={`url(#mini-fill-${id})`}
              initial={{ opacity: reduced ? 1 : 0 }}
              animate={{ opacity: 1 }}
              transition={{ duration: reduced ? 0 : 0.4 }}
            />
            <line
              x1={g.left}
              x2={g.right}
              y1={g.y(g.points[0].value)}
              y2={g.y(g.points[0].value)}
              className="mini-baseline"
            />
            <motion.path
              key={`line-${range}`}
              className="mini-trace"
              d={g.line}
              fill="none"
              stroke={color}
              strokeWidth="1.6"
              strokeLinejoin="round"
              strokeLinecap="round"
              initial={{ pathLength: reduced ? 1 : 0 }}
              animate={{ pathLength: 1 }}
              transition={{ duration: reduced ? 0 : 0.55, ease: "easeOut" }}
            />
            {active !== null ? (
              <g className="mini-crosshair">
                <line
                  x1={g.x(point.time)}
                  x2={g.x(point.time)}
                  y1={g.top}
                  y2={g.bottom}
                />
                <line
                  x1={g.left}
                  x2={g.right}
                  y1={g.y(point.value)}
                  y2={g.y(point.value)}
                />
                <circle
                  cx={g.x(point.time)}
                  cy={g.y(point.value)}
                  r="3.2"
                  fill="white"
                  stroke={color}
                  strokeWidth="1.7"
                />
              </g>
            ) : (
              <circle
                cx={g.right}
                cy={g.y(g.points[g.points.length - 1].value)}
                r="2.5"
                fill={color}
                stroke="white"
                strokeWidth="1.4"
              />
            )}
          </g>
        </svg>
      </div>
      <div className="mini-foot">
        <span>{time(g.points[0])}</span>
        <span>
          {active === null
            ? t("Latest ", "الأحدث ") + pct(g.points[g.points.length - 1].value)
            : t("Historical premium", "العلاوة التاريخية")}
        </span>
      </div>
    </div>
  );
}
