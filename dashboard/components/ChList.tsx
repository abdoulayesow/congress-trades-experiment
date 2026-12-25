import { Card } from "./Card";
import { CardHeader } from "./CardHeader";
import { EmptyState } from "./EmptyState";
import { Icon } from "./Icon";
import { Pill, type PillTone } from "./Pill";
import type { CapTraderState, ChEntry } from "@/lib/state";

function ClipboardIcon() {
  return (
    <Icon>
      <rect x="8" y="3" width="8" height="4" rx="1" />
      <path d="M16 5h2a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h2" />
      <path d="M9 13l2 2 4-4" />
    </Icon>
  );
}

type Bucket = "OPEN" | "CONFIRMED" | "REJECTED" | "OTHER";

const BUCKET_ORDER: Bucket[] = ["OPEN", "CONFIRMED", "REJECTED", "OTHER"];

const BUCKET_TONE: Record<Bucket, PillTone> = {
  OPEN: "accent",
  CONFIRMED: "positive",
  REJECTED: "negative",
  OTHER: "neutral",
};

export function bucketOf(status: string): Bucket {
  const lower = status.toLowerCase();
  if (lower.includes("confirmed") || lower.includes("shipped")) return "CONFIRMED";
  if (lower.includes("rejected")) return "REJECTED";
  if (lower.includes("open") || lower.includes("active") || lower.includes("observation")) return "OPEN";
  return "OTHER";
}

export function groupByBucket(entries: ChEntry[]): Map<Bucket, ChEntry[]> {
  const buckets = new Map<Bucket, ChEntry[]>();
  for (const entry of entries) {
    const b = bucketOf(entry.status);
    const list = buckets.get(b) ?? [];
    list.push(entry);
    buckets.set(b, list);
  }
  return buckets;
}

function ChGroup({ bucket, entries }: { bucket: Bucket; entries: ChEntry[] }) {
  const open = bucket === "OPEN";
  const sorted = [...entries].reverse();
  return (
    <details open={open} className="row-divide">
      <summary className="flex cursor-pointer items-center gap-2 py-2 text-sm">
        <Pill tone={BUCKET_TONE[bucket]}>{bucket}</Pill>
        <span className="text-muted">{entries.length}</span>
      </summary>
      <div className="mb-2 mt-1 flex flex-col gap-1 pl-2 text-sm">
        {sorted.map((c) => (
          <div key={c.id} className="grid grid-cols-[10ch_1fr] items-baseline gap-2">
            <span className="text-strong font-mono text-xs font-semibold">{c.id}</span>
            <span className="text-body truncate">{c.title}</span>
          </div>
        ))}
      </div>
    </details>
  );
}

export function ChList({ state }: { state: CapTraderState }) {
  const buckets = groupByBucket(state.ch);
  const counts = BUCKET_ORDER
    .map((b) => `${b} ${buckets.get(b)?.length ?? 0}`)
    .join(" · ");
  return (
    <Card>
      <CardHeader title="Change Hypotheses" meta={counts} />
      {state.ch.length === 0 ? (
        <EmptyState icon={<ClipboardIcon />}>No CHs filed.</EmptyState>
      ) : (
        <div className="flex flex-col">
          {BUCKET_ORDER.map((b) => {
            const entries = buckets.get(b);
            if (!entries || entries.length === 0) return null;
            return <ChGroup key={b} bucket={b} entries={entries} />;
          })}
        </div>
      )}
    </Card>
  );
}
