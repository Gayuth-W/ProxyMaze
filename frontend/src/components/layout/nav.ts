import {
  LayoutDashboard,
  ShieldAlert,
  Radar,
  Network,
  Eye,
  Webhook,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  href: string;
  label: string;
  icon: LucideIcon;
  description: string;
}

export const NAV_ITEMS: NavItem[] = [
  { href: "/", label: "Overview", icon: LayoutDashboard, description: "Live threat summary" },
  { href: "/findings", label: "Findings", icon: ShieldAlert, description: "Exploit & vuln feed" },
  { href: "/sources", label: "Source Health", icon: Radar, description: "Crawl status" },
  { href: "/proxy-health", label: "Proxy Health", icon: Network, description: "Residential pool" },
  { href: "/watchlists", label: "Watchlists", icon: Eye, description: "Monitored assets" },
  { href: "/webhooks", label: "Webhooks", icon: Webhook, description: "Alert delivery" },
];
