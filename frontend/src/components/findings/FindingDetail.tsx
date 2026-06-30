"use client";

import { ExternalLink, ShieldAlert, Boxes, GitBranch, Crosshair, Clock, Hash } from "lucide-react";
import { SeverityBadge, Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { formatDateTime, relativeTime } from "@/lib/utils";
import type { Finding } from "@/lib/types";

function Row({
  icon: Icon,
  label,
  value,
  mono,
}: {
  icon: typeof Hash;
  label: string;
  value: React.ReactNode;
  mono?: boolean;
}) {
  return (
    <div className="flex items-start gap-3 border-b border-line py-3 last:border-0">
      <Icon className="mt-0.5 h-4 w-4 shrink-0 text-ink-faint" />
      <span className="w-28 shrink-0 text-xs text-ink-muted">{label}</span>
      <span className={`flex-1 text-sm text-ink ${mono ? "font-mono" : ""}`}>{value}</span>
    </div>
  );
}

export function FindingDetail({ finding }: { finding: Finding }) {
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-2">
        <SeverityBadge severity={finding.severity} />
        <Badge>{finding.source}</Badge>
        {finding.cve && (
          <Badge className="font-mono text-accent">{finding.cve}</Badge>
        )}
        <Badge className="border-accent/30 text-accent">
          {finding.match_count}× pattern match
        </Badge>
      </div>

      <h2 className="text-lg font-semibold leading-snug text-ink">{finding.title}</h2>

      <p className="text-sm leading-relaxed text-ink-muted">{finding.summary}</p>

      <div className="rounded-xl border border-line bg-surface px-4">
        <Row icon={ShieldAlert} label="Risk type" value={finding.risk_type} />
        <Row icon={Boxes} label="Vendor" value={finding.vendor} />
        <Row icon={Boxes} label="Product" value={finding.product} />
        <Row icon={GitBranch} label="Affected" value={finding.version_pattern} mono />
        <Row icon={Crosshair} label="Source" value={finding.source} />
        <Row
          icon={Clock}
          label="Discovered"
          value={`${formatDateTime(finding.created_at)} · ${relativeTime(finding.created_at)}`}
        />
        <Row icon={Clock} label="Published" value={formatDateTime(finding.published_at)} />
      </div>

      <div className="flex gap-2">
        <a href={finding.source_url} target="_blank" rel="noreferrer" className="flex-1">
          <Button variant="primary" className="w-full">
            <ExternalLink className="h-4 w-4" />
            View on {finding.source}
          </Button>
        </a>
        <Button
          variant="secondary"
          onClick={() => navigator.clipboard?.writeText(JSON.stringify(finding, null, 2))}
        >
          Copy JSON
        </Button>
      </div>
    </div>
  );
}
