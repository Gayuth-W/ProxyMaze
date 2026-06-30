"use client";

import {
  ShieldCheck,
  Activity,
  ShieldX,
  RefreshCw,
  Globe,
  HardDrive,
  Timer,
  RotateCw,
  Repeat,
  Lock,
  Network,
} from "lucide-react";
import { useProxyHealth } from "@/lib/api";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card, CardHeader } from "@/components/ui/Card";
import { StatCard } from "@/components/ui/StatCard";
import { Badge } from "@/components/ui/Badge";
import { ErrorState, Skeleton, EmptyState } from "@/components/ui/Feedback";
import { TrendArea, TrendLine } from "@/components/charts";
import { CHART_COLORS } from "@/lib/constants";
import { fmt, formatDuration, formatTime } from "@/lib/utils";

export default function ProxyHealthPage() {
  const { data, error, isLoading } = useProxyHealth();

  const rows =
    data?.series.map((p) => ({
      time: formatTime(p.timestamp),
      success: p.success_rate,
      requests: p.requests_total,
      blocked: p.requests_blocked,
      latency: p.avg_latency_ms,
    })) ?? [];

  const loading = isLoading || !data;

  return (
    <>
      <PageHeader
        title="Proxy Health"
        description="Torch Labs Standard Residential pool — rotation, blocks and bandwidth."
      />

      {error && <ErrorState message="Could not reach the proxy-health service." />}

      {/* Stat cards */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {loading ? (
          Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-[148px] w-full rounded-xl" />
          ))
        ) : (
          <>
            <StatCard
              label="Success rate"
              value={`${data.success_rate}%`}
              icon={ShieldCheck}
              accent
              hint={data.pool}
            />
            <StatCard
              label="Total requests"
              value={fmt(data.requests_total)}
              icon={Activity}
              hint={`${formatDuration(data.avg_latency_ms)} avg latency`}
            />
            <StatCard
              label="Blocked 403/429"
              value={fmt(data.requests_blocked)}
              icon={ShieldX}
              hint="Hard rejections from upstream"
            />
            <StatCard
              label="Retries"
              value={fmt(data.requests_retried)}
              icon={RefreshCw}
              hint="Adaptive backoff re-issues"
            />
            <StatCard
              label="Active IPs"
              value={fmt(data.active_ips)}
              icon={Globe}
              hint="Residential exit nodes in rotation"
            />
            <StatCard
              label="Bandwidth"
              value={`${fmt(data.bandwidth_mb)} MB`}
              icon={HardDrive}
              hint="Egress over the last 24h"
            />
          </>
        )}
      </div>

      {/* Success rate + latency */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader
            title="Success rate (24h)"
            subtitle="Hourly proxied request success"
            action={
              <div className="flex items-center gap-1.5 text-xs text-ink-muted">
                <span className="h-2 w-2 rounded-full" style={{ background: CHART_COLORS.accent }} />
                Success %
              </div>
            }
          />
          <div className="px-2 pb-4 pt-2">
            {loading ? (
              <Skeleton className="m-3 h-[240px] w-[calc(100%-1.5rem)]" />
            ) : rows.length === 0 ? (
              <EmptyState
                icon={Network}
                title="No telemetry yet"
                description="Proxy health samples will appear once the pool starts handling traffic."
              />
            ) : (
              <TrendArea
                data={rows}
                xKey="time"
                series={[{ key: "success", color: CHART_COLORS.accent, label: "Success %" }]}
                unit="%"
              />
            )}
          </div>
        </Card>

        <Card>
          <CardHeader title="Avg latency" subtitle="Round-trip per proxied request" />
          <div className="px-2 pb-4 pt-4">
            {loading ? (
              <Skeleton className="m-3 h-[200px] w-[calc(100%-1.5rem)]" />
            ) : rows.length === 0 ? (
              <EmptyState
                icon={Timer}
                title="No latency data"
                description="Latency samples will populate as requests flow."
              />
            ) : (
              <TrendLine data={rows} xKey="time" dataKey="latency" unit="ms" />
            )}
          </div>
        </Card>
      </div>

      {/* Requests vs blocked + rotation strategy */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader
            title="Requests vs blocked"
            subtitle="Volume against hard 403/429 rejections"
            action={
              <div className="flex items-center gap-4 text-xs text-ink-muted">
                <span className="flex items-center gap-1.5">
                  <span
                    className="h-2 w-2 rounded-full"
                    style={{ background: CHART_COLORS.series[1] }}
                  />
                  Requests
                </span>
                <span className="flex items-center gap-1.5">
                  <span
                    className="h-2 w-2 rounded-full"
                    style={{ background: CHART_COLORS.critical }}
                  />
                  Blocked
                </span>
              </div>
            }
          />
          <div className="px-2 pb-4 pt-2">
            {loading ? (
              <Skeleton className="m-3 h-[240px] w-[calc(100%-1.5rem)]" />
            ) : rows.length === 0 ? (
              <EmptyState
                icon={ShieldX}
                title="No request data"
                description="Request and block counts will appear here per hour."
              />
            ) : (
              <TrendArea
                data={rows}
                xKey="time"
                series={[
                  { key: "requests", color: CHART_COLORS.series[1], label: "Requests" },
                  { key: "blocked", color: CHART_COLORS.critical, label: "Blocked" },
                ]}
              />
            )}
          </div>
        </Card>

        <Card>
          <CardHeader title="Rotation strategy" subtitle="How exits are assigned per source" />
          <div className="space-y-4 p-5 pt-3">
            <div className="flex gap-3">
              <div className="icon-tile shrink-0">
                <RotateCw className="h-5 w-5" strokeWidth={1.8} />
              </div>
              <div className="min-w-0">
                <p className="text-sm font-medium text-ink">Per-request rotation</p>
                <p className="mt-0.5 text-xs text-ink-muted">
                  A fresh residential exit on every call for session-less sources.
                </p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  <Badge>Exploit-DB</Badge>
                  <Badge>AttackerKB</Badge>
                </div>
              </div>
            </div>

            <div className="flex gap-3 border-t border-line pt-4">
              <div className="icon-tile shrink-0">
                <Lock className="h-5 w-5" strokeWidth={1.8} />
              </div>
              <div className="min-w-0">
                <p className="text-sm font-medium text-ink">Sticky residential sessions</p>
                <p className="mt-0.5 text-xs text-ink-muted">
                  A pinned exit IP held across the crawl to satisfy the T&amp;C session gate.
                </p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  <Badge>PacketStorm</Badge>
                </div>
              </div>
            </div>

            <div className="flex gap-3 border-t border-line pt-4">
              <div className="icon-tile shrink-0">
                <Repeat className="h-5 w-5" strokeWidth={1.8} />
              </div>
              <div className="min-w-0">
                <p className="text-sm font-medium text-ink">Automatic retry &amp; backoff</p>
                <p className="mt-0.5 text-xs text-ink-muted">
                  On HTTP 429/403 the request is re-issued on a new exit with adaptive backoff.
                </p>
              </div>
            </div>
          </div>
        </Card>
      </div>
    </>
  );
}
