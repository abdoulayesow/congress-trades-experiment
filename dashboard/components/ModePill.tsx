// Chunky brand-style chip — distinct from the generic micro-Pill used for
// row badges. Visual anchor in the sticky TopPanel.
const TONE_FOR_MODE = {
  paper: "bg-brand-gold-500/15 text-brand-gold-700 ring-brand-gold-500/30 dark:text-brand-gold-400",
  live: "bg-red-500/15 text-red-700 ring-red-500/30 dark:text-red-400",
} as const;

export function ModePill({ mode }: { mode: "paper" | "live" }) {
  return (
    <span
      role="status"
      aria-label={`Bot mode: ${mode}`}
      title={`Bot is in ${mode} mode`}
      className={`inline-flex items-center rounded-lg px-3 py-1.5 text-xs font-semibold uppercase tracking-wide ring-1 ring-inset sm:px-4 sm:py-2 sm:text-sm ${TONE_FOR_MODE[mode]}`}
    >
      {mode}
    </span>
  );
}
