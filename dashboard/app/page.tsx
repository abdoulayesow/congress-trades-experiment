import { ActivityFeed } from "@/components/ActivityFeed";
import { Card } from "@/components/Card";
import { ChList } from "@/components/ChList";
import { EmptyState } from "@/components/EmptyState";
import { EquityRow } from "@/components/EquityRow";
import { Icon } from "@/components/Icon";
import { PositionsRow } from "@/components/PositionsRow";
import { RangeToggle } from "@/components/RangeToggle";
import { SparklineRow } from "@/components/SparklineRow";
import { StaleBanner } from "@/components/StaleBanner";
import { StatusDetail } from "@/components/StatusDetail";
import { StatusLastRow } from "@/components/StatusLastRow";
import { parseRange } from "@/lib/range";
import { isStale, readState } from "@/lib/state";

// Larger than the in-Card icons (28px) since it anchors a page-level empty state.
function SignalIcon() {
  return (
    <Icon size={32}>
      <path d="M5 12a7 7 0 0 1 14 0" />
      <path d="M2 12a10 10 0 0 1 20 0" />
      <circle cx="12" cy="12" r="2" />
    </Icon>
  );
}

// Force-dynamic — the page reads live KV state on every render. Build-time
// prerender would require a Redis connection at build, which we don't have.
export const dynamic = "force-dynamic";

export default async function Home({
  searchParams,
}: {
  searchParams: Promise<{ range?: string }>;
}) {
  const { range: rangeParam } = await searchParams;
  const range = parseRange(rangeParam);
  const state = await readState().catch(() => null);
  const now = Date.now();

  if (!state) {
    return (
      <div className="flex flex-col gap-4">
        <StaleBanner state={null} now={now} />
        <Card>
          <EmptyState icon={<SignalIcon />}>Waiting for first bot push…</EmptyState>
        </Card>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4 lg:gap-6">
      {isStale(state) && <StaleBanner state={state} now={now} />}
      <EquityRow state={state} />

      <div className="flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
        <span className="label-muted">Time range</span>
        <RangeToggle current={range} />
      </div>

      <SparklineRow state={state} range={range} />
      <StatusLastRow state={state} now={now} />

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2 lg:gap-6">
        <PositionsRow state={state} />
        <ActivityFeed state={state} range={range} />
      </div>

      <ChList state={state} />
      <StatusDetail state={state} />
    </div>
  );
}
