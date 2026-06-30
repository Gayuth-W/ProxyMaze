import Image from "next/image";
import { cn } from "@/lib/utils";

export function Logo({
  size = 32,
  withWordmark = true,
  className,
}: {
  size?: number;
  withWordmark?: boolean;
  className?: string;
}) {
  return (
    <div className={cn("flex items-center gap-2.5", className)}>
      <div
        className="relative grid shrink-0 place-items-center rounded-lg"
        style={{ width: size, height: size }}
      >
        <Image
          src="/logo-mark.png"
          alt="Watch Tower"
          width={size}
          height={size}
          priority
          className="drop-shadow-[0_0_10px_rgba(157,254,0,0.35)]"
        />
      </div>
      {withWordmark && (
        <div className="leading-none">
          <div className="font-display text-sm font-bold tracking-wide text-ink">
            WATCH<span className="text-accent">TOWER</span>
          </div>
          <div className="mt-0.5 text-[10px] font-medium uppercase tracking-[0.18em] text-ink-faint">
            Threat Intel
          </div>
        </div>
      )}
    </div>
  );
}
