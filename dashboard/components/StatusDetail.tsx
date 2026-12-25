import { Card } from "./Card";
import { formatEtTime } from "@/lib/format";
import type { CapTraderState } from "@/lib/state";

function formatUptime(seconds: number | null): string {
  if (seconds === null || seconds < 0) return "—";
  const days = Math.floor(seconds / 86_400);
  const hours = Math.floor((seconds % 86_400) / 3_600);
  const minutes = Math.floor((seconds % 3_600) / 60);
  if (days > 0) return `${days}d ${hours}h ${minutes}m`;
  if (hours > 0) return `${hours}h ${minutes}m`;
  return `${minutes}m`;
}

function DetailCell({ label, value, mono = false }: { label: string; value: string; mono?: boolean }) {
  return (
    <div className="px-4 py-3">
      <div className="label-muted">{label}</div>
      <div className={`text-strong mt-1 text-sm ${mono ? "font-mono tabular-nums" : ""}`}>
        {value}
      </div>
    </div>
  );
}

export function StatusDetail({ state }: { state: CapTraderState }) {
  const { service, tests, config_hash, scans, phase } = state;
  return (
    <Card flush>
      <div className="border-b border-gray-100 px-4 py-3 dark:border-white/[0.08]">
        <h2 className="card-heading">System detail</h2>
      </div>
      <div className="divide-card grid grid-cols-2 divide-x divide-y sm:grid-cols-3 lg:grid-cols-6 lg:divide-y-0">
        <DetailCell label="Phase" value={phase} />
        <DetailCell label="Config" value={config_hash} mono />
        {/* 0/0 means no run has been recorded, not a suite with no tests.
            `make test` writes these; before it has ever run there is
            nothing to show, so show nothing rather than a number. */}
        <DetailCell
          label="Tests"
          value={tests.total === 0 ? "—" : `${tests.passed}/${tests.total}`}
          mono
        />
        <DetailCell label="Uptime" value={formatUptime(service.uptime_seconds)} mono />
        <DetailCell label="PID" value={service.pid?.toString() ?? "—"} mono />
        <DetailCell label="Next scan" value={formatEtTime(scans.next_run)} />
      </div>
    </Card>
  );
}
