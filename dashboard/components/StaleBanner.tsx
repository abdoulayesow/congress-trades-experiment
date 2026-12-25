import { formatRelative } from "@/lib/format";
import type { CapTraderState } from "@/lib/state";

export function StaleBanner({ state, now }: { state: CapTraderState | null; now: number }) {
  const message = state
    ? `State is stale — last sync ${formatRelative(state.pushed_at, now)}`
    : "No state in KV yet — has the bot pushed?";
  return (
    <div
      role="alert"
      className="flex items-start gap-3 rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-200"
    >
      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 24 24"
        fill="currentColor"
        className="mt-0.5 h-4 w-4 shrink-0"
        aria-hidden="true"
      >
        <path d="M12 2l11 19H1L12 2zm0 6v6m0 2v2" stroke="currentColor" strokeWidth="2" fill="none" />
      </svg>
      <span>{message}</span>
    </div>
  );
}
