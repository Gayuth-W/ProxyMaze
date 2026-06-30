"use client";

import { Radar, Globe, AlertTriangle, ServerCrash, Activity } from "lucide-react";
import { useSources, useCrawlLogs } from "@/lib/api";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card, CardHeader } from "@/components/ui/Card";
import { Badge, StatusBadge } from "@/components/ui/Badge";
import { LoadingPanel, EmptyState, ErrorState, Skeleton } from "@/components/ui/Feedback";
import { relativeTime, fmt, formatDuration, cn } from "@/lib/utils";
import type { Source, CrawlLog } from "@/lib/types";

export default function SourceHealthPage() {
  const {
    data: sources,
    error: sourcesError,
    isLoading: sourcesLoading,
  } = useSources();
  const {
    data: logs,
    error: logsError,
    isLoading: logsLoading,
  } = useCrawlLogs(40);

  return (
    <>
      <PageHeader
        title="Source Health"
        description="Crawl status and reliability of each monitored intelligence source."
      />

      {sourcesError && <ErrorState message="Could not load source health." />}

      {/* Source cards */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {sourcesLoading || !sources ? (
          Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-[320px] w-full rounded-xl" />
          ))
        ) : (
          sources.map((source) => <SourceCard key={source.id} source={source} />)
        )}
      </div>

      {/* Recent crawl activity */}
      <Card>
        <CardHeader
          title="Recent crawl activity"
          subtitle="Latest crawl runs across all sources"
        />
        <div className="p-2">
          {logsError ? (
            <div className="p-3">
              <ErrorState message="Could not load crawl logs." />
            </div>
          ) : logsLoading || !logs ? (
            <div className="p-3">
              <LoadingPanel rows={8} />
            </div>
          ) : logs.length === 0 ? (
            <EmptyState
              icon={ServerCrash}
              title="No crawl activity yet"
              description="Crawl runs will appear here as sources are polled on the 30-minute cadence."
            />
          ) : (
            <CrawlTable logs={logs} />
          )}
        </div>
      </Card>
    </>
  );
}

function SourceCard({ source }: { source: Source }) {
  const Icon = source.status === "offline" ? Radar : Globe;
  return (
    <div className="card flex flex-col p-5">
      <div className="flex items-start gap-3">
        <div className="icon-tile h-10 w-10 shrink-0">
          <Icon className="h-5 w-5" strokeWidth={1.8} />
        </div>
        <div className="min-w-0 flex-1">
          <p className="truncate font-semibold text-ink">{source.name}</p>
          <p className="truncate text-xs text-ink-muted">{source.url}</p>
        </div>
        <StatusBadge status={source.status} className="shrink-0" />
      </div>

      <dl className="mt-5 space-y-2.5 text-sm">
        <StatRow label="Last crawl" value={relativeTime(source.last_crawled_at)} />
        <StatRow label="Records found (last crawl)" value={fmt(source.records_found)} />
        <StatRow label="Total records" value={fmt(source.total_records)} />
        <StatRow label="Avg latency" value={formatDuration(source.avg_latency_ms)} />
        <div className="flex items-center justify-between gap-2">
          <dt className="text-ink-muted">Proxy mode</dt>
          <dd>
            <Badge>{source.proxy_mode}</Badge>
          </dd>
        </div>
      </dl>

      {source.error_message && (
        <div className="mt-4 flex items-start gap-2 rounded-lg border border-warn/30 bg-warn/10 p-2.5 text-xs text-warn">
          <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" strokeWidth={1.8} />
          <span className="min-w-0">{source.error_message}</span>
        </div>
      )}
    </div>
  );
}

function StatRow({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-2">
      <dt className="text-ink-muted">{label}</dt>
      <dd className="font-medium text-ink">{value}</dd>
    </div>
  );
}

function CrawlTable({ logs }: { logs: CrawlLog[] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[840px] border-collapse text-sm">
        <thead>
          <tr className="border-b border-line text-left text-xs uppercase tracking-wider text-ink-faint">
            <th className="px-3 py-2.5 font-medium">Time</th>
            <th className="px-3 py-2.5 font-medium">Source</th>
            <th className="px-3 py-2.5 font-medium">Status</th>
            <th className="px-3 py-2.5 text-right font-medium">Found</th>
            <th className="px-3 py-2.5 text-right font-medium">New</th>
            <th className="px-3 py-2.5 text-right font-medium">Duration</th>
            <th className="px-3 py-2.5 font-medium">Proxy IP</th>
            <th className="px-3 py-2.5 font-medium">Note</th>
          </tr>
        </thead>
        <tbody>
          {logs.map((log) => (
            <tr
              key={log.id}
              className={cn(
                "border-b border-line-soft transition-colors hover:bg-surface-raised",
                log.status === "failed" && "bg-danger/[0.06]",
              )}
            >
              <td className="whitespace-nowrap px-3 py-2.5 text-ink-muted">
                {relativeTime(log.timestamp)}
              </td>
              <td className="px-3 py-2.5">
                <Badge>{log.source}</Badge>
              </td>
              <td className="px-3 py-2.5">
                <StatusBadge status={log.status} />
              </td>
              <td className="whitespace-nowrap px-3 py-2.5 text-right text-ink">
                {fmt(log.records_found)}
              </td>
              <td
                className={cn(
                  "whitespace-nowrap px-3 py-2.5 text-right",
                  log.new_records > 0 ? "font-semibold text-accent" : "text-ink-muted",
                )}
              >
                {log.new_records > 0 ? `+${fmt(log.new_records)}` : fmt(log.new_records)}
              </td>
              <td className="whitespace-nowrap px-3 py-2.5 text-right text-ink-muted">
                {formatDuration(log.duration_ms)}
              </td>
              <td className="whitespace-nowrap px-3 py-2.5 font-mono text-xs text-ink-muted">
                {log.proxy_ip ?? "—"}
              </td>
              <td className="max-w-[220px] truncate px-3 py-2.5 text-xs text-ink-muted">
                {log.error_message ? (
                  <span className="flex items-center gap-1.5 text-danger/90">
                    <Activity className="h-3 w-3 shrink-0" strokeWidth={1.8} />
                    <span className="truncate">{log.error_message}</span>
                  </span>
                ) : (
                  "—"
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
