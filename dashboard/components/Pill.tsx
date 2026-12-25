import type { ReactNode } from "react";

export type PillTone = "positive" | "negative" | "warning" | "accent" | "neutral";

const TONE_CLASSES: Record<PillTone, string> = {
  positive: "bg-emerald-500/15 text-emerald-700 ring-emerald-500/30 dark:text-emerald-400",
  negative: "bg-red-500/15 text-red-700 ring-red-500/30 dark:text-red-400",
  warning: "bg-amber-500/15 text-amber-700 ring-amber-500/30 dark:text-amber-400",
  accent: "bg-accent/15 text-brand-gold-700 ring-accent/30 dark:text-brand-gold-400",
  neutral:
    "bg-gray-200/60 text-gray-700 ring-gray-300/50 dark:bg-white/[0.05] dark:text-gray-300 dark:ring-white/10",
};

export function Pill({
  tone,
  children,
  title,
  role,
}: {
  tone: PillTone;
  children: ReactNode;
  title?: string;
  role?: "status" | "alert";
}) {
  return (
    <span className={`pill ${TONE_CLASSES[tone]}`} title={title} role={role}>
      {children}
    </span>
  );
}
