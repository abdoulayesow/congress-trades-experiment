"use client";

import { useRef } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { ALLOWED_RANGES, type Range } from "@/lib/range";

const INDICATOR_PADDING_PX = 4;

export function RangeToggle({ current }: { current: Range }) {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const tabsRef = useRef<Array<HTMLButtonElement | null>>([]);
  const activeIndex = ALLOWED_RANGES.indexOf(current);
  const segmentWidth = 100 / ALLOWED_RANGES.length;

  function set(range: Range) {
    if (range === current) return;
    const params = new URLSearchParams(searchParams);
    params.set("range", `${range}d`);
    router.replace(`${pathname}?${params.toString()}`, { scroll: false });
  }

  // ARIA tablist convention: Left/Right cycles; Home/End jumps to extremes.
  function onKeyDown(e: React.KeyboardEvent<HTMLDivElement>) {
    let next = activeIndex;
    if (e.key === "ArrowRight") next = (activeIndex + 1) % ALLOWED_RANGES.length;
    else if (e.key === "ArrowLeft") next = (activeIndex - 1 + ALLOWED_RANGES.length) % ALLOWED_RANGES.length;
    else if (e.key === "Home") next = 0;
    else if (e.key === "End") next = ALLOWED_RANGES.length - 1;
    else return;
    e.preventDefault();
    set(ALLOWED_RANGES[next]);
    tabsRef.current[next]?.focus();
  }

  return (
    <div
      role="tablist"
      aria-label="Time range"
      onKeyDown={onKeyDown}
      className="relative inline-flex w-full items-center rounded-full border border-gray-200 bg-gray-100 p-1 dark:border-gray-700 dark:bg-gray-800/80 sm:w-auto"
    >
      <span
        aria-hidden="true"
        className="absolute bottom-1 top-1 rounded-full bg-gradient-to-r from-brand-gold-500 to-brand-gold-400 shadow-gold transition-transform duration-300 ease-out"
        style={{
          width: `calc(${segmentWidth}% - ${INDICATOR_PADDING_PX * 2}px)`,
          transform: `translateX(calc(${activeIndex * 100}% + ${INDICATOR_PADDING_PX}px))`,
          left: 0,
        }}
      />
      {ALLOWED_RANGES.map((r, i) => {
        const active = r === current;
        return (
          <button
            key={r}
            ref={(el) => {
              tabsRef.current[i] = el;
            }}
            type="button"
            role="tab"
            aria-selected={active}
            tabIndex={active ? 0 : -1}
            onClick={() => set(r)}
            className={`relative z-10 flex flex-1 items-center justify-center px-4 py-1.5 text-sm font-semibold transition-colors duration-200 focus-visible:outline-none ${
              active
                ? "text-brand-black"
                : "text-gray-600 hover:text-gray-900 dark:text-gray-400 dark:hover:text-gray-200"
            }`}
          >
            {r}d
          </button>
        );
      })}
    </div>
  );
}
