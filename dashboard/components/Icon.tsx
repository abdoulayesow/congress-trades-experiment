import type { ReactNode } from "react";

// Thin wrapper that DRYs up the xmlns/viewBox/fill/stroke boilerplate shared
// by the EmptyState glyphs. Pre-existing inline SVGs in ThemeToggle /
// LogoutButton / StaleBanner are deliberately not migrated in the same diff.
export function Icon({
  size = 28,
  strokeWidth = 1.75,
  children,
}: {
  size?: number;
  strokeWidth?: number;
  children: ReactNode;
}) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {children}
    </svg>
  );
}
