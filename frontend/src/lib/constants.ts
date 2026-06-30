import type { Severity } from "./types";

/** Severity → label + colour tokens (used by badges, charts, dots). */
export const SEVERITY_META: Record<
  Severity,
  { label: string; text: string; bg: string; border: string; hex: string }
> = {
  critical: {
    label: "Critical",
    text: "text-critical",
    bg: "bg-critical/12",
    border: "border-critical/30",
    hex: "#ff4d4f",
  },
  high: {
    label: "High",
    text: "text-high",
    bg: "bg-high/12",
    border: "border-high/30",
    hex: "#ff8a3d",
  },
  medium: {
    label: "Medium",
    text: "text-medium",
    bg: "bg-medium/12",
    border: "border-medium/30",
    hex: "#fbbf24",
  },
  low: {
    label: "Low",
    text: "text-low",
    bg: "bg-low/12",
    border: "border-low/30",
    hex: "#60a5fa",
  },
};

export const SEVERITY_ORDER: Severity[] = ["critical", "high", "medium", "low"];

/** Generic status pill colours: online/active/success = lime, etc. */
export const STATUS_META: Record<
  string,
  { dot: string; text: string; label?: string }
> = {
  online: { dot: "bg-ok", text: "text-ok" },
  active: { dot: "bg-ok", text: "text-ok" },
  success: { dot: "bg-ok", text: "text-ok" },
  degraded: { dot: "bg-warn", text: "text-warn" },
  partial: { dot: "bg-warn", text: "text-warn" },
  paused: { dot: "bg-ink-faint", text: "text-ink-muted" },
  failing: { dot: "bg-danger", text: "text-danger" },
  failed: { dot: "bg-danger", text: "text-danger" },
  offline: { dot: "bg-danger", text: "text-danger" },
};

export const SOURCE_NAMES = ["Exploit-DB", "AttackerKB", "PacketStorm"] as const;

export const RISK_TYPES = [
  "RCE",
  "Privilege Escalation",
  "Auth Bypass",
  "SQL Injection",
  "Info Disclosure",
  "Deserialization",
  "Path Traversal",
  "DoS",
] as const;

/** Recharts colour ramp on the dark theme. */
export const CHART_COLORS = {
  accent: "#9dfe00",
  accentDim: "#5f9e10",
  grid: "rgba(255,255,255,0.06)",
  axis: "#5f5f5f",
  critical: "#ff4d4f",
  series: ["#9dfe00", "#60a5fa", "#fbbf24", "#ff8a3d", "#ff4d4f", "#a78bfa"],
};
