"use client";

import { useState } from "react";
import {
  Plus,
  Eye,
  Building2,
  Package,
  GitBranch,
  Clock,
  Pause,
  Play,
  Trash2,
} from "lucide-react";
import {
  useWatchlists,
  createWatchlist,
  updateWatchlist,
  deleteWatchlist,
} from "@/lib/api";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card } from "@/components/ui/Card";
import { Badge, StatusBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Input, Field } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { Drawer } from "@/components/ui/Drawer";
import { EmptyState, ErrorState, Skeleton, Spinner } from "@/components/ui/Feedback";
import { relativeTime, fmt } from "@/lib/utils";
import type { Watchlist, WatchlistCreate } from "@/lib/types";

const EMPTY_FORM: WatchlistCreate = {
  name: "",
  vendor: "",
  product: "",
  version_pattern: "",
  risk_keywords: "",
  status: "active",
};

const STATUS_OPTIONS = [
  { label: "Active", value: "active" },
  { label: "Paused", value: "paused" },
];

export default function WatchlistsPage() {
  const { data, error, isLoading, mutate } = useWatchlists();

  const [formOpen, setFormOpen] = useState(false);
  const [form, setForm] = useState<WatchlistCreate>(EMPTY_FORM);
  const [submitting, setSubmitting] = useState(false);
  const [touched, setTouched] = useState(false);
  const [togglingId, setTogglingId] = useState<number | null>(null);
  const [deletingId, setDeletingId] = useState<number | null>(null);

  function openForm() {
    setForm(EMPTY_FORM);
    setTouched(false);
    setFormOpen(true);
  }

  function closeForm() {
    setFormOpen(false);
    setForm(EMPTY_FORM);
    setTouched(false);
  }

  const nameInvalid = touched && !form.name.trim();
  const vendorInvalid = touched && !form.vendor.trim();

  async function handleSubmit() {
    setTouched(true);
    if (!form.name.trim() || !form.vendor.trim()) return;
    setSubmitting(true);
    try {
      await createWatchlist({
        name: form.name.trim(),
        vendor: form.vendor.trim(),
        product: form.product?.trim() || null,
        version_pattern: form.version_pattern?.trim() || null,
        risk_keywords: form.risk_keywords?.trim() || null,
        status: form.status,
      });
      await mutate();
      closeForm();
    } finally {
      setSubmitting(false);
    }
  }

  async function handleToggle(w: Watchlist) {
    const next = w.status === "active" ? "paused" : "active";
    setTogglingId(w.id);
    try {
      await updateWatchlist(w.id, { status: next });
      await mutate();
    } finally {
      setTogglingId(null);
    }
  }

  async function handleDelete(w: Watchlist) {
    if (!window.confirm(`Delete watchlist “${w.name}”? This cannot be undone.`)) return;
    setDeletingId(w.id);
    try {
      await deleteWatchlist(w.id);
      await mutate();
    } finally {
      setDeletingId(null);
    }
  }

  return (
    <>
      <PageHeader
        title="Watchlists"
        description="Vendors, products and version ranges you are actively monitoring."
        actions={
          <Button onClick={openForm}>
            <Plus className="h-4 w-4" strokeWidth={1.8} />
            New watchlist
          </Button>
        }
      />

      {error && <ErrorState message="Could not load your watchlists." />}

      {isLoading && !data ? (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-[236px] w-full rounded-xl" />
          ))}
        </div>
      ) : data && data.length === 0 ? (
        <Card>
          <EmptyState
            icon={Eye}
            title="No watchlists yet"
            description="Create one to get alerted when a matching exploit appears."
            action={<Button onClick={openForm}>New watchlist</Button>}
          />
        </Card>
      ) : data ? (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 xl:grid-cols-3">
          {data.map((w) => (
            <Card key={w.id} className="flex flex-col p-5">
              <div className="flex items-start justify-between gap-3">
                <h3 className="min-w-0 truncate font-semibold text-ink">{w.name}</h3>
                <StatusBadge status={w.status} className="shrink-0" />
              </div>

              <div className="mt-4 flex items-end gap-2">
                <span className="font-display text-3xl font-bold tracking-tight text-ink">
                  {fmt(w.match_count)}
                </span>
                <span className="pb-1 text-xs text-ink-muted">matches</span>
              </div>

              <dl className="mt-4 space-y-2 text-xs">
                <div className="flex items-center gap-2 text-ink-muted">
                  <Building2 className="h-3.5 w-3.5 shrink-0 text-ink-faint" strokeWidth={1.8} />
                  <span className="truncate font-mono text-ink">{w.vendor}</span>
                </div>
                {w.product && (
                  <div className="flex items-center gap-2 text-ink-muted">
                    <Package className="h-3.5 w-3.5 shrink-0 text-ink-faint" strokeWidth={1.8} />
                    <span className="truncate font-mono text-ink">{w.product}</span>
                  </div>
                )}
                {w.version_pattern && (
                  <div className="flex items-center gap-2 text-ink-muted">
                    <GitBranch className="h-3.5 w-3.5 shrink-0 text-ink-faint" strokeWidth={1.8} />
                    <span className="truncate font-mono text-ink">{w.version_pattern}</span>
                  </div>
                )}
              </dl>

              {w.risk_keywords && (
                <div className="mt-4 flex flex-wrap gap-1.5">
                  {w.risk_keywords
                    .split(",")
                    .map((k) => k.trim())
                    .filter(Boolean)
                    .map((k, i) => (
                      <Badge key={`${k}-${i}`}>{k}</Badge>
                    ))}
                </div>
              )}

              <div className="mt-4 flex items-center gap-1.5 text-xs text-ink-faint">
                <Clock className="h-3.5 w-3.5 shrink-0" strokeWidth={1.8} />
                <span>
                  Last match{" "}
                  {w.last_matched_at ? relativeTime(w.last_matched_at) : "never"}
                </span>
              </div>

              <div className="mt-5 flex items-center gap-2 border-t border-line pt-4">
                <Button
                  variant="secondary"
                  size="sm"
                  className="flex-1"
                  disabled={togglingId === w.id}
                  onClick={() => handleToggle(w)}
                >
                  {togglingId === w.id ? (
                    <Spinner />
                  ) : w.status === "active" ? (
                    <>
                      <Pause className="h-3.5 w-3.5" strokeWidth={1.8} />
                      Pause
                    </>
                  ) : (
                    <>
                      <Play className="h-3.5 w-3.5" strokeWidth={1.8} />
                      Activate
                    </>
                  )}
                </Button>
                <Button
                  variant="danger"
                  size="sm"
                  disabled={deletingId === w.id}
                  onClick={() => handleDelete(w)}
                  aria-label={`Delete ${w.name}`}
                >
                  {deletingId === w.id ? (
                    <Spinner />
                  ) : (
                    <Trash2 className="h-3.5 w-3.5" strokeWidth={1.8} />
                  )}
                </Button>
              </div>
            </Card>
          ))}
        </div>
      ) : null}

      <Drawer open={formOpen} onClose={closeForm} title="New watchlist">
        <div className="space-y-5">
          <Field label="Name">
            <Input
              value={form.name}
              onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
              placeholder="e.g. Cisco edge appliances"
              aria-invalid={nameInvalid}
            />
            {nameInvalid && (
              <span className="block text-xs text-danger">Name is required.</span>
            )}
          </Field>

          <Field label="Vendor">
            <Input
              value={form.vendor}
              onChange={(e) => setForm((f) => ({ ...f, vendor: e.target.value }))}
              placeholder="e.g. Cisco"
              aria-invalid={vendorInvalid}
            />
            {vendorInvalid && (
              <span className="block text-xs text-danger">Vendor is required.</span>
            )}
          </Field>

          <Field label="Product">
            <Input
              value={form.product ?? ""}
              onChange={(e) => setForm((f) => ({ ...f, product: e.target.value }))}
              placeholder="e.g. ASA / FTD"
            />
          </Field>

          <Field label="Version pattern">
            <Input
              value={form.version_pattern ?? ""}
              onChange={(e) => setForm((f) => ({ ...f, version_pattern: e.target.value }))}
              placeholder="e.g. < 9.18"
            />
          </Field>

          <Field
            label="Risk keywords"
            hint="comma-separated, e.g. RCE, privilege escalation"
          >
            <Input
              value={form.risk_keywords ?? ""}
              onChange={(e) => setForm((f) => ({ ...f, risk_keywords: e.target.value }))}
              placeholder="RCE, privilege escalation"
            />
          </Field>

          <Field label="Status">
            <Select
              options={STATUS_OPTIONS}
              value={form.status ?? "active"}
              onChange={(e) => setForm((f) => ({ ...f, status: e.target.value }))}
            />
          </Field>

          <div className="flex items-center justify-end gap-2 border-t border-line pt-5">
            <Button variant="ghost" onClick={closeForm} disabled={submitting}>
              Cancel
            </Button>
            <Button onClick={handleSubmit} disabled={submitting}>
              {submitting && <Spinner />}
              Create watchlist
            </Button>
          </div>
        </div>
      </Drawer>
    </>
  );
}
