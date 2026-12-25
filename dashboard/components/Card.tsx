import type { HTMLAttributes, ReactNode } from "react";

type CardProps = HTMLAttributes<HTMLDivElement> & {
  children: ReactNode;
  /** No internal padding — for cards that own their internal grid. */
  flush?: boolean;
};

export function Card({ children, className = "", flush = false, ...rest }: CardProps) {
  const padding = flush ? "" : "p-4 lg:p-6";
  return (
    <div
      {...rest}
      className={[
        "rounded-xl border border-gray-100 bg-white shadow-sm",
        "dark:border-white/10 dark:bg-white/[0.04] dark:backdrop-blur-sm",
        padding,
        className,
      ].join(" ")}
    >
      {children}
    </div>
  );
}
