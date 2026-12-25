import type { ReactNode } from "react";

export function CardHeader({ title, meta }: { title: ReactNode; meta?: ReactNode }) {
  return (
    <div className="mb-4 flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
      <h2 className="card-heading">{title}</h2>
      {meta && <span className="text-xs text-muted tabular-nums">{meta}</span>}
    </div>
  );
}
