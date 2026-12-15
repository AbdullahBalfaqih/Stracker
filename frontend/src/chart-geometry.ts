import type { Point } from "./data";
/** Monotone cubic interpolation: preserves actual extrema, unlike unconstrained splines. */
export function monotonePath(
  points: readonly (readonly [number, number])[],
): string {
  if (!points.length) return "";
  const f = (n: number) => n.toFixed(2);
  if (points.length === 1) return `M${f(points[0][0])},${f(points[0][1])}`;
  const delta = points
    .slice(1)
    .map((p, i) => (p[1] - points[i][1]) / (p[0] - points[i][0] || 1));
  const slopes = points.map((_, i) =>
    i === 0
      ? delta[0]
      : i === points.length - 1
        ? delta[i - 1]
        : delta[i - 1] * delta[i] <= 0
          ? 0
          : (2 * delta[i - 1] * delta[i]) / (delta[i - 1] + delta[i]),
  );
  let d = `M${f(points[0][0])},${f(points[0][1])}`;
  for (let i = 1; i < points.length; i++) {
    const a = points[i - 1],
      b = points[i],
      dx = (b[0] - a[0]) / 3;
    d += `C${f(a[0] + dx)},${f(a[1] + dx * slopes[i - 1])} ${f(b[0] - dx)},${f(b[1] - dx * slopes[i])} ${f(b[0])},${f(b[1])}`;
  }
  return d;
}
export function premiumGeometry(source: Point[], width: number, height = 86) {
  const points = source
    .filter((p) => Number.isFinite(p.time) && Number.isFinite(p.value))
    .slice()
    .sort((a, b) => a.time - b.time)
    .filter((p, i, arr) => i === 0 || p.time > arr[i - 1].time);
  if (points.length < 2) return null;
  const low = Math.min(...points.map((p) => p.value)),
    high = Math.max(...points.map((p) => p.value));
  const pad = Math.max((high - low) * 0.12, 0.015),
    min = low - pad,
    max = high + pad;
  const left = 2,
    right = width - 43,
    top = 8,
    bottom = height - 8;
  const first = points[0].time,
    last = points[points.length - 1].time;
  const x = (time: number) =>
    left + ((time - first) / (last - first)) * (right - left);
  const y = (value: number) =>
    top + ((max - value) / (max - min)) * (bottom - top);
  const xy = points.map((p) => [x(p.time), y(p.value)] as [number, number]);
  const line = monotonePath(xy);
  const area = `${line}L${right},${bottom}L${left},${bottom}Z`;
  return {
    points,
    low,
    high,
    min,
    max,
    left,
    right,
    top,
    bottom,
    x,
    y,
    xy,
    line,
    area,
  };
}
