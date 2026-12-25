import { formatRelative } from "@/lib/format";
import { readState } from "@/lib/state";

export async function SystemFingerprint({ className = "" }: { className?: string }) {
  const state = await readState();
  const dot = <span className="text-gray-300 dark:text-gray-600">·</span>;
  if (!state) {
    return <p className={`text-xs text-muted ${className}`}>System {dot} awaiting first push</p>;
  }
  return (
    <p className={`text-xs text-muted ${className}`}>
      System {dot} {state.mode} {dot} config <span className="font-mono">{state.config_hash}</span>{" "}
      {dot} sync {formatRelative(state.pushed_at)}
    </p>
  );
}
