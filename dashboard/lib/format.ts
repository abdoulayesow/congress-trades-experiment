// Display formatters per docs/DASHBOARD_DESIGN.md §Visual system
// (ET for absolute trading times, "X ago" for relative event recency).

const ET_TIME_FORMATTER = new Intl.DateTimeFormat("en-US", {
  timeZone: "America/New_York",
  hour: "2-digit",
  minute: "2-digit",
  hour12: false,
});

const ET_DATE_TIME_FORMATTER = new Intl.DateTimeFormat("en-US", {
  timeZone: "America/New_York",
  month: "short",
  day: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  hour12: false,
});

export function formatEtTime(iso: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  return `${ET_TIME_FORMATTER.format(d)} ET`;
}

export function formatEtDateTime(iso: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  return `${ET_DATE_TIME_FORMATTER.format(d)} ET`;
}

const RELATIVE_UNITS: [number, string][] = [
  [60, "s"],
  [60, "m"],
  [24, "h"],
  [7, "d"],
  [Number.POSITIVE_INFINITY, "w"],
];

export function formatRelative(iso: string | null, now = Date.now()): string {
  if (!iso) return "—";
  const t = Date.parse(iso);
  if (Number.isNaN(t)) return "—";
  let diff = Math.max(0, Math.floor((now - t) / 1000));
  for (const [step, unit] of RELATIVE_UNITS) {
    if (diff < step) return `${diff}${unit} ago`;
    diff = Math.floor(diff / step);
  }
  // RELATIVE_UNITS ends with Infinity, so the loop always returns. Unreachable.
  return "—";
}

const SPARKLINE_BLOCKS = "▁▂▃▄▅▆▇█".split("");

export function pickSparklineChar(value: number, min: number, max: number): string {
  if (!Number.isFinite(value)) return " ";
  if (max === min) return SPARKLINE_BLOCKS[3];
  const norm = (value - min) / (max - min);
  const clamped = Math.min(0.999, Math.max(0, norm));
  const idx = Math.floor(clamped * SPARKLINE_BLOCKS.length);
  return SPARKLINE_BLOCKS[idx];
}

export function renderSparkline(values: number[]): string {
  if (values.length === 0) return "";
  let min = values[0];
  let max = values[0];
  for (const v of values) {
    if (v < min) min = v;
    if (v > max) max = v;
  }
  return values.map((v) => pickSparklineChar(v, min, max)).join("");
}

const CURRENCY_FORMATTER = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

export function formatCurrency(value: number): string {
  return CURRENCY_FORMATTER.format(value);
}

const PERCENT_FORMATTER = new Intl.NumberFormat("en-US", {
  style: "percent",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
  signDisplay: "always",
});

export function formatPercent(value: number): string {
  return PERCENT_FORMATTER.format(value);
}

export function formatSignedCurrency(value: number): string {
  const sign = value >= 0 ? "+" : "-";
  return `${sign}${CURRENCY_FORMATTER.format(Math.abs(value))}`;
}

// Mode-flip aware — `text-positive` / `text-negative` resolve to the
// `--positive` / `--negative` CSS vars in globals.css, which swap under
// [data-mode="live"]. Editing the palette? Edit globals.css, not this file.
export function signColor(value: number | null | undefined): string {
  if (value === null || value === undefined) return "text-gray-500 dark:text-gray-400";
  return value >= 0 ? "text-positive" : "text-negative";
}
