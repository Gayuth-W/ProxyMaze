/** Types mirroring the FastAPI Pydantic schemas. */

export type Severity = "critical" | "high" | "medium" | "low";
export type SourceName = "Exploit-DB" | "AttackerKB" | "PacketStorm";

export interface Finding {
  id: number;
  title: string;
  vendor: string;
  product: string;
  version_pattern: string;
  risk_type: string;
  severity: Severity;
  source: string;
  source_url: string;
  cve: string | null;
  summary: string;
  match_count: number;
  published_at: string;
  created_at: string;
}

export interface FindingPage {
  items: Finding[];
  total: number;
  limit: number;
  offset: number;
}

export interface Watchlist {
  id: number;
  name: string;
  vendor: string;
  product: string | null;
  version_pattern: string | null;
  risk_keywords: string | null;
  status: "active" | "paused";
  match_count: number;
  last_matched_at: string | null;
  created_at: string;
}

export interface WatchlistCreate {
  name: string;
  vendor: string;
  product?: string | null;
  version_pattern?: string | null;
  risk_keywords?: string | null;
  status?: string;
}

export interface Source {
  id: number;
  name: string;
  url: string;
  status: "online" | "degraded" | "offline";
  proxy_mode: string;
  last_crawled_at: string | null;
  records_found: number;
  total_records: number;
  avg_latency_ms: number;
  error_message: string | null;
}

export interface CrawlLog {
  id: number;
  source: string;
  status: "success" | "partial" | "failed";
  records_found: number;
  new_records: number;
  duration_ms: number;
  proxy_ip: string | null;
  error_message: string | null;
  timestamp: string;
}

export interface Webhook {
  id: number;
  name: string;
  url: string;
  type: "slack" | "pagerduty" | "custom";
  events: string;
  status: "active" | "failing" | "paused";
  last_delivery_at: string | null;
  last_delivery_status: string | null;
  deliveries_total: number;
  created_at: string;
}

export interface WebhookCreate {
  name: string;
  url: string;
  type?: string;
  events?: string;
  status?: string;
}

export interface ProxyHealthPoint {
  id: number;
  timestamp: string;
  pool: string;
  success_rate: number;
  requests_total: number;
  requests_blocked: number;
  requests_retried: number;
  active_ips: number;
  avg_latency_ms: number;
  bandwidth_mb: number;
}

export interface ProxyHealthSummary {
  pool: string;
  success_rate: number;
  requests_total: number;
  requests_blocked: number;
  requests_retried: number;
  active_ips: number;
  bandwidth_mb: number;
  avg_latency_ms: number;
  series: ProxyHealthPoint[];
}

export interface NameValue {
  name: string;
  value: number;
}

export interface TimePoint {
  date: string;
  count: number;
  critical: number;
}

export interface OverviewStats {
  total_findings: number;
  findings_today: number;
  findings_change_pct: number;
  critical_open: number;
  high_open: number;
  sources_online: number;
  sources_total: number;
  proxy_success_rate: number;
  webhooks_active: number;
  last_crawl_at: string | null;
  by_severity: NameValue[];
  by_source: NameValue[];
  by_risk_type: NameValue[];
  over_time: TimePoint[];
  recent_findings: Finding[];
}
