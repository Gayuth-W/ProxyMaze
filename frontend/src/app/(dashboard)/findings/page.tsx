"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Search, X, ShieldAlert, ChevronLeft, ChevronRight } from "lucide-react";
import { useFindings } from "@/lib/api";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { Button } from "@/components/ui/Button";
import { SeverityBadge, Badge } from "@/components/ui/Badge";
import { Drawer } from "@/components/ui/Drawer";
import { LoadingPanel, EmptyState, ErrorState } from "@/components/ui/Feedback";
import { FindingDetail } from "@/components/findings/FindingDetail";
import { SEVERITY_ORDER, SEVERITY_META, SOURCE_NAMES, RISK_TYPES } from "@/lib/constants";
import { relativeTime } from "@/lib/utils";
import type { Finding } from "@/lib/types";

const LIMIT = 25;

const SEVERITY_OPTIONS = SEVERITY_ORDER.map((s) => ({
  label: SEVERITY_META[s].label,
  value: s,
}));
const SOURCE_OPTIONS = SOURCE_NAMES.map((s) => ({ label: s, value: s }));
const RISK_OPTIONS = RISK_TYPES.map((r) => ({ label: r, value: r }));

function FindingsInner() {
  const searchParams = useSearchParams();
  const initialQ = searchParams.get("q") ?? "";

  // Raw search input (typed) vs the debounced value actually sent to the API.
  const [search, setSearch] = useState(initialQ);
  const [q, setQ] = useState(initialQ);
  const [severity, setSeverity] = useState("");
  const [source, setSource] = useState("");
  const [risk, setRisk] = useState("");
  const [offset, setOffset] = useState(0);
  const [selected, setSelected] = useState<Finding | null>(null);

  // Debounce the search box (~300ms) into the query that drives the request.
  useEffect(() => {
    const t = setTimeout(() => setQ(search), 300);
    return () => clearTimeout(t);
  }, [search]);

  // Any filter change resets pagination back to the first page.
  useEffect(() => {
    setOffset(0);
  }, [q, severity, source, risk]);

  const { data, error, isLoading } = useFindings({
    q: q || undefined,
    severity: severity || undefined,
    source: source || undefined,
    risk: risk || undefined,
    limit: LIMIT,
    offset,
  });

  const activeFilterCount = useMemo(
    () => [q, severity, source, risk].filter(Boolean).length,
    [q, severity, source, risk],
  );
  const hasFilters = activeFilterCount > 0 || search !== "";

  function clearFilters() {
    setSearch("");
    setQ("");
    setSeverity("");
    setSource("");
    setRisk("");
    setOffset(0);
  }

  const total = data?.total ?? 0;
  const items = data?.items ?? [];
  const showingFrom = total === 0 ? 0 : offset + 1;
  const showingTo = Math.min(offset + LIMIT, total);
  const canPrev = offset > 0;
  const canNext = offset + LIMIT < total;

  return (
    <>
      <PageHeader
        title="Findings"
        description="Normalised exploit & vulnerability feed across all monitored sources."
      />

      {/* Filter bar */}
      <Card className="p-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center">
          <div className="relative flex-1">
            <Search
              className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-faint"
              strokeWidth={1.8}
            />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search title, vendor, product, CVE…"
              className="pl-9"
              aria-label="Search findings"
            />
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3 lg:flex lg:w-auto">
            <Select
              options={SEVERITY_OPTIONS}
              placeholder="All severities"
              value={severity}
              onChange={(e) => setSeverity(e.target.value)}
              className="lg:w-40"
              aria-label="Filter by severity"
            />
            <Select
              options={SOURCE_OPTIONS}
              placeholder="All sources"
              value={source}
              onChange={(e) => setSource(e.target.value)}
              className="lg:w-44"
              aria-label="Filter by source"
            />
            <Select
              options={RISK_OPTIONS}
              placeholder="All risk types"
              value={risk}
              onChange={(e) => setRisk(e.target.value)}
              className="lg:w-44"
              aria-label="Filter by risk type"
            />
          </div>
          {hasFilters && (
            <Button variant="ghost" size="md" onClick={clearFilters} className="lg:shrink-0">
              <X className="h-4 w-4" strokeWidth={1.8} />
              Clear
              {activeFilterCount > 0 && (
                <span className="ml-1 rounded-full bg-accent-soft px-1.5 text-xs font-semibold text-accent">
                  {activeFilterCount}
                </span>
              )}
            </Button>
          )}
        </div>
      </Card>

      {error && <ErrorState message="Could not load findings from the Watch Tower API." />}

      {/* Results table */}
      {!error && (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            {isLoading && !data ? (
              <div className="p-5">
                <LoadingPanel rows={8} />
              </div>
            ) : total === 0 ? (
              <EmptyState
                icon={ShieldAlert}
                title="No findings match your filters"
                description="Try broadening your search or clearing the active filters to see more results."
                action={
                  hasFilters ? (
                    <Button variant="secondary" onClick={clearFilters}>
                      Clear filters
                    </Button>
                  ) : undefined
                }
              />
            ) : (
              <table className="w-full min-w-[760px] border-collapse text-left">
                <thead>
                  <tr className="border-b border-line text-xs uppercase tracking-wider text-ink-faint">
                    <th className="px-5 py-3 font-medium">Severity</th>
                    <th className="px-5 py-3 font-medium">Title</th>
                    <th className="px-5 py-3 font-medium">CVE</th>
                    <th className="px-5 py-3 font-medium">Source</th>
                    <th className="px-5 py-3 text-right font-medium">Discovered</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((f) => (
                    <tr
                      key={f.id}
                      onClick={() => setSelected(f)}
                      className="cursor-pointer border-b border-line transition-colors last:border-0 hover:bg-surface-raised"
                    >
                      <td className="px-5 py-3 align-top">
                        <SeverityBadge severity={f.severity} />
                      </td>
                      <td className="px-5 py-3 align-top">
                        <p className="font-semibold text-ink">{f.title}</p>
                        <p className="mt-0.5 text-xs text-ink-muted">
                          {f.vendor} · {f.product}{" "}
                          <span className="font-mono text-ink-faint">{f.version_pattern}</span>
                        </p>
                      </td>
                      <td className="px-5 py-3 align-top">
                        {f.cve ? (
                          <span className="font-mono text-sm text-ink">{f.cve}</span>
                        ) : (
                          <Badge className="text-[10px] uppercase tracking-wide">pre-CVE</Badge>
                        )}
                      </td>
                      <td className="px-5 py-3 align-top">
                        <Badge>{f.source}</Badge>
                      </td>
                      <td className="whitespace-nowrap px-5 py-3 text-right align-top text-xs text-ink-faint">
                        {relativeTime(f.created_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>

          {/* Pagination footer */}
          {total > 0 && (
            <div className="flex flex-col gap-3 border-t border-line px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
              <p className="text-xs text-ink-muted">
                Showing{" "}
                <span className="font-medium text-ink">
                  {showingFrom}–{showingTo}
                </span>{" "}
                of <span className="font-medium text-ink">{total}</span>
              </p>
              <div className="flex items-center gap-2">
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => setOffset((o) => Math.max(0, o - LIMIT))}
                  disabled={!canPrev}
                >
                  <ChevronLeft className="h-4 w-4" strokeWidth={1.8} />
                  Prev
                </Button>
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => setOffset((o) => o + LIMIT)}
                  disabled={!canNext}
                >
                  Next
                  <ChevronRight className="h-4 w-4" strokeWidth={1.8} />
                </Button>
              </div>
            </div>
          )}
        </Card>
      )}

      <Drawer open={!!selected} onClose={() => setSelected(null)} title="Finding detail">
        {selected && <FindingDetail finding={selected} />}
      </Drawer>
    </>
  );
}

export default function FindingsPage() {
  return (
    <Suspense fallback={<LoadingPanel rows={8} />}>
      <FindingsInner />
    </Suspense>
  );
}
