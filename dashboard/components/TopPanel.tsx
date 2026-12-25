import Link from "next/link";
import { LogoutButton } from "./LogoutButton";
import { ModePill } from "./ModePill";
import { ThemeToggle } from "./ThemeToggle";

export function TopPanel({
  mode,
  isAuthenticated,
}: {
  mode: "paper" | "live";
  isAuthenticated: boolean;
}) {
  return (
    <header className="sticky top-0 z-40 border-b border-gray-200 bg-white/85 backdrop-blur-sm dark:border-gray-800 dark:bg-gray-900/85">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
        <Link
          href="/"
          className="flex items-center gap-2 transition-opacity hover:opacity-80 sm:gap-3"
          aria-label="CapTrader home"
        >
          <span className="font-display text-lg font-semibold tracking-tight text-gray-900 dark:text-gray-50 sm:text-xl">
            CapTrader
          </span>
        </Link>

        <div className="flex items-center gap-2 sm:gap-3">
          <ModePill mode={mode} />
          <ThemeToggle />
          {isAuthenticated && <LogoutButton />}
        </div>
      </div>
    </header>
  );
}
