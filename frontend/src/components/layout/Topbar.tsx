"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Menu, Search } from "lucide-react";
import { cn } from "@/lib/utils";

export function Topbar({ onOpenNav }: { onOpenNav: () => void }) {
  const router = useRouter();
  const [q, setQ] = useState("");

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center gap-3 border-b border-line bg-base/80 px-4 backdrop-blur-md sm:px-6">
      <button
        onClick={onOpenNav}
        className="grid h-9 w-9 place-items-center rounded-lg text-ink-muted hover:bg-surface-raised hover:text-ink focus-ring lg:hidden"
        aria-label="Open navigation"
      >
        <Menu className="h-5 w-5" />
      </button>

      <form
        className="relative hidden max-w-md flex-1 sm:block"
        onSubmit={(e) => {
          e.preventDefault();
          router.push(q.trim() ? `/findings?q=${encodeURIComponent(q.trim())}` : "/findings");
        }}
      >
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-faint" />
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search vendor, product, CVE…"
          className="h-10 w-full rounded-lg border border-line bg-surface pl-9 pr-3 text-sm text-ink placeholder:text-ink-faint focus:border-accent/50 focus-ring"
        />
      </form>

      <div className="ml-auto flex items-center gap-3">
        <LiveIndicator />
        <div className="hidden h-8 w-px bg-line sm:block" />
        <div className="flex items-center gap-2.5">
          <div className="hidden text-right sm:block">
            <div className="text-xs font-medium text-ink">SOC Analyst</div>
            <div className="text-[10px] text-ink-faint">analyst@mssp.io</div>
          </div>
          <div className="grid h-9 w-9 place-items-center rounded-full border border-line bg-surface-raised text-xs font-bold text-accent">
            SA
          </div>
        </div>
      </div>
    </header>
  );
}

function LiveIndicator({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-2 rounded-full border border-line bg-surface-card px-3 py-1.5 text-xs font-medium text-ink-muted",
        className,
      )}
    >
      <span className="relative flex h-2 w-2">
        <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-accent opacity-75" />
        <span className="relative inline-flex h-2 w-2 rounded-full bg-accent" />
      </span>
      Live
    </span>
  );
}
