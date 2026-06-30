"use client";

import { useState } from "react";
import Link from "next/link";
import {
  ShieldAlert,
  Flame,
  Radar,
  Network,
  ArrowUpRight,
  ChevronRight,
} from "lucide-react";
import { useOverview } from "@/lib/api";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card, CardHeader } from "@/components/ui/Card";
import { StatCard } from "@/components/ui/StatCard";
import { SeverityBadge, Badge, StatusBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Drawer } from "@/components/ui/Drawer";
import { LoadingPanel, ErrorState, Skeleton } from "@/components/ui/Feedback";
import { FindingDetail } from "@/components/findings/FindingDetail";
import { TrendArea, Donut } from "@/components/charts";
import { SEVERITY_META, CHART_COLORS } from "@/lib/constants";
import { relativeTime, fmt } from "@/lib/utils";
import type { Finding, Severity } from "@/lib/types";

export default function OverviewPage() {
  const { data, error, isLoading } = useOverview();
  const [selected, setSelected] = useState<Finding | null>(null);

  return (
    <>
      <PageHeader
        title="Overview"
        description="Live threat-intelligence summary across Exploit-DB, AttackerKB and PacketStorm."
        actions={
          <Link href="/findings">
            <Button variant="secondary">
              View all findings
              <ArrowUpRight className="h-4 w-4" />
            </Button>
          </Link>
        }
      />

      {error && <ErrorState message="Could not reach the Watch Tower API." />}

      {/* Stat cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {isLoading || !data ? (
          Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-[148px] w-full rounded-xl" />)
        ) : (
          <>
            <StatCard
              label="Findings (24h)"
              value={fmt(data.findings_today)}
              icon={ShieldAlert}
              accent
              trend={{ value: data.findings_change_pct, positiveIsGood: false }}
              hint={`${fmt(data.total_findings)} tracked in total`}
            />
            <StatCard
              label="Critical open"
              value={fmt(data.critical_open)}
              icon={Flame}
              hint={`${fmt(data.high_open)} high severity`}
            />
            <StatCard
              label="Sources online"
              value={`${data.sources_online}/${data.sources_total}`}
              icon={Radar}
              hint={data.last_crawl_at ? `Last crawl ${relativeTime(data.last_crawl_at)}` : "—"}
            />
            <StatCard
              label="Proxy success rate"
              value={`${data.proxy_success_rate}%`}
              icon={Network}
              hint="Torch Labs residential pool"
            />
          </>
        )}
      </div>

      {/* Trend + severity */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader
            title="Findings over time"
            subtitle="Last 14 days · new detections per day"
            action={
              <div className="flex items-center gap-4 text-xs text-ink-muted">
                <Legend color={CHART_COLORS.accent} label="All" />
                <Legend color={CHART_COLORS.critical} label="Critical" />
              </div>
            }
          />
          <div className="px-2 pb-4 pt-2">
            {isLoading || !data ? (
              <Skeleton className="m-3 h-[240px] w-[calc(100%-1.5rem)]" />
            ) : (
              <TrendArea
                data={data.over_time.map((p) => ({
                  date: new Date(p.date).toLocaleDateString(undefined, { month: "short", day: "numeric" }),
                  All: p.count,
                  Critical: p.critical,
                }))}
                xKey="date"
                series={[
                  { key: "All", color: CHART_COLORS.accent },
                  { key: "Critical", color: CHART_COLORS.critical },
                ]}
              />
            )}
          </div>
        </Card>

        <Card>
          <CardHeader title="Severity breakdown" subtitle="All tracked findings" />
          <div className="p-5 pt-0">
            {isLoading || !data ? (
              <Skeleton className="h-[200px] w-full" />
            ) : (
              <>
                <Donut
                  data={data.by_severity.map((s) => ({
                    name: SEVERITY_META[s.name as Severity].label,
                    value: s.value,
                    color: SEVERITY_META[s.name as Severity].hex,
                  }))}
                  centerLabel="findings"
                  centerValue={fmt(data.total_findings)}
                />
                <div className="mt-4 grid grid-cols-2 gap-2">
                  {data.by_severity.map((s) => (
                    <div key={s.name} className="flex items-center gap-2 text-xs">
                      <span
                        className="h-2.5 w-2.5 rounded-full"
                        style={{ background: SEVERITY_META[s.name as Severity].hex }}
                      />
                      <span className="capitalize text-ink-muted">{s.name}</span>
                      <span className="ml-auto font-semibold text-ink">{s.value}</span>
                    </div>
                  ))}
                </div>
              </>
            )}
          </div>
        </Card>
      </div>

      {/* Recent findings + by source */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader
            title="Recent findings"
            subtitle="Newest exploit & vulnerability detections"
            action={
              <Link href="/findings" className="text-xs font-medium text-accent hover:underline">
                View all
              </Link>
            }
          />
          <div className="px-2 pb-2">
            {isLoading || !data ? (
              <div className="p-3">
                <LoadingPanel rows={6} />
              </div>
            ) : (
              <ul>
                {data.recent_findings.map((f) => (
                  <li key={f.id}>
                    <button
                      onClick={() => setSelected(f)}
                      className="group flex w-full items-center gap-3 rounded-lg px-3 py-3 text-left transition-colors hover:bg-surface-raised"
                    >
                      <span
                        className="h-8 w-1 shrink-0 rounded-full"
                        style={{ background: SEVERITY_META[f.severity].hex }}
                      />
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-medium text-ink">{f.title}</p>
                        <p className="mt-0.5 truncate text-xs text-ink-muted">
                          {f.vendor} · {f.product}{" "}
                          <span className="font-mono text-ink-faint">{f.version_pattern}</span>
                        </p>
                      </div>
                      <div className="hidden shrink-0 items-center gap-2 sm:flex">
                        {f.cve && <Badge className="font-mono text-[10px]">{f.cve}</Badge>}
                        <Badge>{f.source}</Badge>
                      </div>
                      <span className="hidden w-16 shrink-0 text-right text-xs text-ink-faint md:block">
                        {relativeTime(f.created_at)}
                      </span>
                      <ChevronRight className="h-4 w-4 shrink-0 text-ink-faint transition-transform group-hover:translate-x-0.5 group-hover:text-ink" />
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </Card>

        <Card>
          <CardHeader title="Detections by source" subtitle="Where findings originate" />
          <div className="space-y-4 p-5 pt-3">
            {isLoading || !data ? (
              <LoadingPanel rows={3} />
            ) : (
              <>
                {data.by_source.map((s, i) => {
                  const max = Math.max(...data.by_source.map((x) => x.value), 1);
                  return (
                    <div key={s.name}>
                      <div className="mb-1.5 flex items-center justify-between text-xs">
                        <span className="font-medium text-ink">{s.name}</span>
                        <span className="text-ink-muted">{s.value}</span>
                      </div>
                      <div className="h-2 overflow-hidden rounded-full bg-surface-raised">
                        <div
                          className="h-full rounded-full"
                          style={{
                            width: `${(s.value / max) * 100}%`,
                            background: CHART_COLORS.series[i % CHART_COLORS.series.length],
                          }}
                        />
                      </div>
                    </div>
                  );
                })}

                <div className="border-t border-line pt-4">
                  <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-ink-faint">
                    Top risk types
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {data.by_risk_type.slice(0, 6).map((r) => (
                      <Badge key={r.name}>
                        {r.name}
                        <span className="text-ink-faint">{r.value}</span>
                      </Badge>
                    ))}
                  </div>
                </div>
              </>
            )}
          </div>
        </Card>
      </div>

      <Drawer open={!!selected} onClose={() => setSelected(null)} title="Finding detail">
        {selected && <FindingDetail finding={selected} />}
      </Drawer>
    </>
  );
}

function Legend({ color, label }: { color: string; label: string }) {
  return (
    <span className="flex items-center gap-1.5">
      <span className="h-2 w-2 rounded-full" style={{ background: color }} />
      {label}
    </span>
  );
}
