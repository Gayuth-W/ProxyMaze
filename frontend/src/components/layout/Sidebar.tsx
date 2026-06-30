"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ShieldCheck } from "lucide-react";
import { Logo } from "@/components/Logo";
import { NAV_ITEMS } from "./nav";
import { cn } from "@/lib/utils";

function isActive(pathname: string, href: string) {
  return href === "/" ? pathname === "/" : pathname.startsWith(href);
}

export function SidebarNav({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  return (
    <nav className="flex flex-1 flex-col gap-1 px-3 py-4">
      <p className="px-3 pb-2 text-[10px] font-semibold uppercase tracking-[0.16em] text-ink-faint">
        Monitoring
      </p>
      {NAV_ITEMS.map((item) => {
        const active = isActive(pathname, item.href);
        const Icon = item.icon;
        return (
          <Link
            key={item.href}
            href={item.href}
            onClick={onNavigate}
            className={cn(
              "group relative flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition-colors",
              active
                ? "bg-surface-raised text-ink"
                : "text-ink-muted hover:bg-surface-card hover:text-ink",
            )}
          >
            {active && (
              <span className="absolute left-0 top-1/2 h-5 w-1 -translate-y-1/2 rounded-r-full bg-accent shadow-[0_0_10px_rgba(157,254,0,0.6)]" />
            )}
            <Icon
              className={cn(
                "h-[18px] w-[18px] shrink-0 transition-colors",
                active ? "text-accent" : "text-ink-muted group-hover:text-ink",
              )}
              strokeWidth={1.9}
            />
            <span className="flex-1 font-medium">{item.label}</span>
          </Link>
        );
      })}

      <div className="mt-auto px-1 pt-4">
        <div className="rounded-xl border border-line bg-surface-card p-3.5">
          <div className="flex items-center gap-2 text-xs font-semibold text-ink">
            <ShieldCheck className="h-4 w-4 text-accent" />
            Pipeline active
          </div>
          <p className="mt-1.5 text-[11px] leading-relaxed text-ink-muted">
            Monitoring 3 sources via Torch Labs residential proxies. Next crawl in
            ~24m.
          </p>
        </div>
      </div>
    </nav>
  );
}

export function Sidebar() {
  return (
    <aside className="hidden w-64 shrink-0 flex-col border-r border-line bg-surface/40 lg:flex">
      <div className="flex h-16 items-center border-b border-line px-5">
        <Logo />
      </div>
      <SidebarNav />
    </aside>
  );
}
