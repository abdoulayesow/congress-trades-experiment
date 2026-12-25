import type { ReactNode } from "react";

// Empty-state for Cards (PositionsRow / ActivityFeed / ChList / SparklineRow)
// and for the page-level "no state in KV" branch. Bot is flat ~95% of the time
// so this is on screen most sessions — give cards visual presence even when
// empty rather than collapsing to a single muted line.
export function EmptyState({
  icon,
  children,
}: {
  icon?: ReactNode;
  children: ReactNode;
}) {
  return (
    <div className="flex min-h-[6rem] flex-col items-center justify-center gap-2 py-4 text-center">
      {icon && (
        <span className="text-gray-300 dark:text-gray-600" aria-hidden="true">
          {icon}
        </span>
      )}
      <p className="text-sm text-muted">{children}</p>
    </div>
  );
}
