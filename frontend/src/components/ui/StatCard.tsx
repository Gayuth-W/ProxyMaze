import { type LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";

export function StatCard({
  label,
  value,
  icon: Icon,
  hint,
  trend,
  accent,
}: {
  label: string;
  value: React.ReactNode;
  icon: LucideIcon;
  hint?: string;
  trend?: { value: number; positiveIsGood?: boolean };
  accent?: boolean;
}) {
  const trendUp = trend ? trend.value >= 0 : false;
  // For findings, more = worse, so colour is contextual via positiveIsGood.
  const good = trend
    ? trend.positiveIsGood
      ? trendUp
      : !trendUp
    : true;

  return (
    <div className="card group relative overflow-hidden p-5">
      <div className="pointer-events-none absolute inset-0 bg-accent-fade opacity-0 transition-opacity group-hover:opacity-100" />
      <div className="relative flex items-start justify-between">
        <div
          className={cn(
            "icon-tile",
            accent && "border-accent/30 text-accent shadow-glow",
          )}
        >
          <Icon className="h-5 w-5" strokeWidth={1.8} />
        </div>
        {trend && (
          <span
            className={cn(
              "rounded-full px-2 py-0.5 text-xs font-semibold",
              good ? "bg-accent-soft text-accent" : "bg-danger/12 text-danger",
            )}
          >
            {trendUp ? "+" : ""}
            {trend.value}%
          </span>
        )}
      </div>
      <div className="relative mt-4">
        <div className="font-display text-3xl font-bold tracking-tight text-ink">
          {value}
        </div>
        <div className="mt-1 text-sm text-ink-muted">{label}</div>
        {hint && <div className="mt-2 text-xs text-ink-faint">{hint}</div>}
      </div>
    </div>
  );
}
