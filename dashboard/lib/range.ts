// Duration filter — 7/30/90 day toggle applied to activity feed and equity sparkline.
// Per docs/DASHBOARD_DESIGN.md (operator-confirmed 2026-06-05).
// State persisted in URL as ?range=Nd.

export const ALLOWED_RANGES = [7, 30, 90] as const;
export type Range = (typeof ALLOWED_RANGES)[number];
export const DEFAULT_RANGE: Range = 30;

const ALLOWED_SET = new Set<number>(ALLOWED_RANGES);

/** Parse a `?range=Nd` value. Falls back to DEFAULT_RANGE on missing / invalid input. */
export function parseRange(raw: string | string[] | undefined): Range {
  if (Array.isArray(raw)) return parseRange(raw[0]);
  if (typeof raw !== "string") return DEFAULT_RANGE;
  const match = raw.match(/^(\d+)d?$/i);
  if (!match) return DEFAULT_RANGE;
  const n = Number.parseInt(match[1], 10);
  return ALLOWED_SET.has(n) ? (n as Range) : DEFAULT_RANGE;
}

/** Keep items whose `getDate(item)` ISO timestamp falls within the last `days` days. */
export function filterByRange<T>(
  items: T[],
  getDate: (item: T) => string | null | undefined,
  days: Range,
  now = Date.now(),
): T[] {
  const cutoff = now - days * 24 * 60 * 60 * 1000;
  return items.filter((item) => {
    const iso = getDate(item);
    if (!iso) return false;
    const t = Date.parse(iso);
    return !Number.isNaN(t) && t >= cutoff;
  });
}
