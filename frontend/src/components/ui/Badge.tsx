import { cn } from "@/lib/utils";
import { SEVERITY_META, STATUS_META } from "@/lib/constants";
import type { Severity } from "@/lib/types";

/** Neutral pill. */
export function Badge({
  className,
  children,
}: {
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border border-line bg-surface-raised px-2.5 py-0.5 text-xs font-medium text-ink-muted",
        className,
      )}
    >
      {children}
    </span>
  );
}

export function SeverityBadge({
  severity,
  className,
}: {
  severity: Severity;
  className?: string;
}) {
  const m = SEVERITY_META[severity];
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold",
        m.bg,
        m.border,
        m.text,
        className,
      )}
    >
      <span className={cn("h-1.5 w-1.5 rounded-full", m.text.replace("text-", "bg-"))} />
      {m.label}
    </span>
  );
}

/** Status dot + label (online / active / failing / paused …). */
export function StatusBadge({
  status,
  className,
  label,
}: {
  status: string;
  className?: string;
  label?: string;
}) {
  const m = STATUS_META[status] ?? STATUS_META.paused;
  const pulse = status === "online" || status === "active";
  return (
    <span className={cn("inline-flex items-center gap-2 text-xs font-medium", m.text, className)}>
      <span className={cn("h-2 w-2 rounded-full", m.dot, pulse && "animate-pulse-ring")} />
      <span className="capitalize">{label ?? status}</span>
    </span>
  );
}
