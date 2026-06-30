"use client";

import { useMemo, useState } from "react";
import {
  Plus,
  Webhook as WebhookIcon,
  MessageSquare,
  Siren,
  Send,
  Trash2,
  CheckCircle2,
  XCircle,
  Activity,
  AlertTriangle,
  PauseCircle,
  type LucideIcon,
} from "lucide-react";
import {
  useWebhooks,
  createWebhook,
  deleteWebhook,
  testWebhook,
} from "@/lib/api";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge, StatusBadge } from "@/components/ui/Badge";
import { Input, Field } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { Drawer } from "@/components/ui/Drawer";
import { Skeleton, EmptyState, ErrorState, Spinner } from "@/components/ui/Feedback";
import { relativeTime, fmt, cn } from "@/lib/utils";
import { SEVERITY_ORDER } from "@/lib/constants";
import type { Webhook, WebhookCreate, Severity } from "@/lib/types";

const TYPE_ICON: Record<Webhook["type"], LucideIcon> = {
  slack: MessageSquare,
  pagerduty: Siren,
  custom: WebhookIcon,
};

const TYPE_LABEL: Record<Webhook["type"], string> = {
  slack: "Slack",
  pagerduty: "PagerDuty",
  custom: "Custom",
};

const TYPE_OPTIONS = [
  { label: "Slack", value: "slack" },
  { label: "PagerDuty", value: "pagerduty" },
  { label: "Custom", value: "custom" },
];

const STATUS_OPTIONS = [
  { label: "Active", value: "active" },
  { label: "Paused", value: "paused" },
];

type TestResult = { ok: boolean; message: string };

export default function WebhooksPage() {
  const { data, error, isLoading, mutate } = useWebhooks();
  const [formOpen, setFormOpen] = useState(false);
  const [testResults, setTestResults] = useState<Record<number, TestResult>>({});
  const [testingId, setTestingId] = useState<number | null>(null);
  const [deletingId, setDeletingId] = useState<number | null>(null);

  const openForm = () => setFormOpen(true);

  const counts = useMemo(() => {
    const c = { active: 0, failing: 0, paused: 0 };
    (data ?? []).forEach((w) => {
      if (w.status === "active") c.active += 1;
      else if (w.status === "failing") c.failing += 1;
      else if (w.status === "paused") c.paused += 1;
    });
    return c;
  }, [data]);

  async function handleTest(id: number) {
    setTestingId(id);
    try {
      const res = await testWebhook(id);
      setTestResults((prev) => ({ ...prev, [id]: { ok: res.ok, message: res.message } }));
      await mutate();
    } catch (e) {
      setTestResults((prev) => ({
        ...prev,
        [id]: { ok: false, message: e instanceof Error ? e.message : "Test failed" },
      }));
    } finally {
      setTestingId(null);
    }
  }

  async function handleDelete(wh: Webhook) {
    if (!window.confirm(`Delete the "${wh.name}" webhook? This cannot be undone.`)) return;
    setDeletingId(wh.id);
    try {
      await deleteWebhook(wh.id);
      await mutate();
    } finally {
      setDeletingId(null);
    }
  }

  const hasData = !!data && data.length > 0;

  return (
    <>
      <PageHeader
        title="Webhooks"
        description="Where Watch Tower delivers real-time exploit alerts — Slack, PagerDuty or custom endpoints."
        actions={
          <Button onClick={openForm}>
            <Plus className="h-4 w-4" strokeWidth={1.8} />
            Add webhook
          </Button>
        }
      />

      {error && <ErrorState message="Could not load webhook destinations." />}

      {/* Summary strip */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {isLoading && !data ? (
          Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-[72px] w-full rounded-xl" />
          ))
        ) : (
          <>
            <StatChip
              icon={Activity}
              label="Active"
              value={counts.active}
              tone="ok"
            />
            <StatChip
              icon={AlertTriangle}
              label="Failing"
              value={counts.failing}
              tone="danger"
            />
            <StatChip
              icon={PauseCircle}
              label="Paused"
              value={counts.paused}
              tone="muted"
            />
          </>
        )}
      </div>

      {/* List */}
      {isLoading && !data ? (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-[208px] w-full rounded-xl" />
          ))}
        </div>
      ) : !hasData && !error ? (
        <Card>
          <EmptyState
            icon={WebhookIcon}
            title="No webhooks configured"
            description="Add a Slack, PagerDuty or custom endpoint to start receiving alerts."
            action={<Button onClick={openForm}>Add webhook</Button>}
          />
        </Card>
      ) : (
        hasData && (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            {data.map((wh) => (
              <WebhookCard
                key={wh.id}
                webhook={wh}
                testResult={testResults[wh.id]}
                testing={testingId === wh.id}
                deleting={deletingId === wh.id}
                onTest={() => handleTest(wh.id)}
                onDelete={() => handleDelete(wh)}
              />
            ))}
          </div>
        )
      )}

      <AddWebhookDrawer
        open={formOpen}
        onClose={() => setFormOpen(false)}
        onCreated={() => mutate()}
      />
    </>
  );
}

function StatChip({
  icon: Icon,
  label,
  value,
  tone,
}: {
  icon: LucideIcon;
  label: string;
  value: number;
  tone: "ok" | "danger" | "muted";
}) {
  const toneText =
    tone === "ok" ? "text-ok" : tone === "danger" ? "text-danger" : "text-ink-muted";
  return (
    <div className="card flex items-center gap-3 p-4">
      <div className={cn("icon-tile", toneText)}>
        <Icon className="h-5 w-5" strokeWidth={1.8} />
      </div>
      <div>
        <div className="font-display text-2xl font-bold tracking-tight text-ink">
          {fmt(value)}
        </div>
        <div className="text-xs text-ink-muted">{label}</div>
      </div>
    </div>
  );
}

function WebhookCard({
  webhook: wh,
  testResult,
  testing,
  deleting,
  onTest,
  onDelete,
}: {
  webhook: Webhook;
  testResult?: TestResult;
  testing: boolean;
  deleting: boolean;
  onTest: () => void;
  onDelete: () => void;
}) {
  const Icon = TYPE_ICON[wh.type] ?? WebhookIcon;
  const events = wh.events
    .split(",")
    .map((e) => e.trim())
    .filter(Boolean);
  const deliveryOk = wh.last_delivery_status === "success";

  return (
    <Card className="flex flex-col p-5">
      <div className="flex items-start gap-3">
        <div className="icon-tile shrink-0">
          <Icon className="h-5 w-5" strokeWidth={1.8} />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <h3 className="truncate font-semibold text-ink">{wh.name}</h3>
            <Badge className="shrink-0">{TYPE_LABEL[wh.type] ?? wh.type}</Badge>
          </div>
          <p className="mt-0.5 truncate font-mono text-xs text-ink-muted">{wh.url}</p>
        </div>
        <StatusBadge status={wh.status} className="shrink-0" />
      </div>

      {events.length > 0 && (
        <div className="mt-4 flex flex-wrap gap-1.5">
          {events.map((ev) => (
            <Badge key={ev} className="capitalize">
              {ev}
            </Badge>
          ))}
        </div>
      )}

      <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-ink-muted">
        <span>
          Last delivery {relativeTime(wh.last_delivery_at)}
          {wh.last_delivery_status && (
            <span
              className={cn(
                "ml-1.5 font-medium",
                deliveryOk ? "text-accent" : "text-danger",
              )}
            >
              {wh.last_delivery_status}
            </span>
          )}
        </span>
        <span className="text-ink-faint">·</span>
        <span>
          <span className="font-semibold text-ink">{fmt(wh.deliveries_total)}</span> delivered
        </span>
      </div>

      {testResult && (
        <div
          className={cn(
            "mt-3 flex items-center gap-2 rounded-lg border px-3 py-2 text-xs",
            testResult.ok
              ? "border-accent/30 bg-accent-soft text-accent"
              : "border-danger/30 bg-danger/10 text-danger",
          )}
        >
          {testResult.ok ? (
            <CheckCircle2 className="h-4 w-4 shrink-0" strokeWidth={1.8} />
          ) : (
            <XCircle className="h-4 w-4 shrink-0" strokeWidth={1.8} />
          )}
          <span>{testResult.message}</span>
        </div>
      )}

      <div className="mt-auto flex items-center gap-2 pt-4">
        <Button variant="secondary" size="sm" onClick={onTest} disabled={testing}>
          {testing ? (
            <Spinner className="h-3.5 w-3.5" />
          ) : (
            <Send className="h-3.5 w-3.5" strokeWidth={1.8} />
          )}
          Send test
        </Button>
        <Button
          variant="danger"
          size="sm"
          onClick={onDelete}
          disabled={deleting}
          className="ml-auto"
        >
          {deleting ? (
            <Spinner className="h-3.5 w-3.5" />
          ) : (
            <Trash2 className="h-3.5 w-3.5" strokeWidth={1.8} />
          )}
          Delete
        </Button>
      </div>
    </Card>
  );
}

function AddWebhookDrawer({
  open,
  onClose,
  onCreated,
}: {
  open: boolean;
  onClose: () => void;
  onCreated: () => void;
}) {
  const [name, setName] = useState("");
  const [url, setUrl] = useState("");
  const [type, setType] = useState("slack");
  const [status, setStatus] = useState("active");
  const [events, setEvents] = useState<Severity[]>(["critical", "high"]);
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const valid = name.trim().length > 0 && url.trim().length > 0;

  function reset() {
    setName("");
    setUrl("");
    setType("slack");
    setStatus("active");
    setEvents(["critical", "high"]);
    setFormError(null);
  }

  function toggleEvent(sev: Severity) {
    setEvents((prev) =>
      prev.includes(sev) ? prev.filter((s) => s !== sev) : [...prev, sev],
    );
  }

  function handleClose() {
    if (submitting) return;
    reset();
    onClose();
  }

  async function handleSubmit() {
    if (!valid || submitting) return;
    setSubmitting(true);
    setFormError(null);
    const body: WebhookCreate = {
      name: name.trim(),
      url: url.trim(),
      type,
      status,
      events: SEVERITY_ORDER.filter((s) => events.includes(s)).join(","),
    };
    try {
      await createWebhook(body);
      onCreated();
      reset();
      onClose();
    } catch (e) {
      setFormError(e instanceof Error ? e.message : "Could not create webhook.");
      setSubmitting(false);
    }
  }

  return (
    <Drawer open={open} onClose={handleClose} title="Add webhook">
      <div className="space-y-5">
        <Field label="Name" hint="A label to recognise this destination.">
          <Input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Security on-call Slack"
          />
        </Field>

        <Field label="Endpoint URL" hint="The Slack / PagerDuty / HTTP endpoint to POST alerts to.">
          <Input
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://hooks.slack.com/services/…"
          />
        </Field>

        <Field label="Type">
          <Select
            options={TYPE_OPTIONS}
            value={type}
            onChange={(e) => setType(e.target.value)}
          />
        </Field>

        <Field label="Events" hint="Which severities trigger a delivery.">
          <div className="flex flex-wrap gap-1.5">
            {SEVERITY_ORDER.map((sev) => {
              const on = events.includes(sev);
              return (
                <button
                  key={sev}
                  type="button"
                  onClick={() => toggleEvent(sev)}
                  className={cn(
                    "rounded-full border px-3 py-1 text-xs font-medium capitalize transition-colors focus-ring",
                    on
                      ? "border-accent/40 bg-accent-soft text-accent"
                      : "border-line bg-surface-raised text-ink-muted hover:text-ink",
                  )}
                  aria-pressed={on}
                >
                  {sev}
                </button>
              );
            })}
          </div>
        </Field>

        <Field label="Status">
          <Select
            options={STATUS_OPTIONS}
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          />
        </Field>

        {formError && <ErrorState message={formError} />}

        <div className="flex items-center justify-end gap-2 border-t border-line pt-4">
          <Button variant="ghost" onClick={handleClose} disabled={submitting}>
            Cancel
          </Button>
          <Button onClick={handleSubmit} disabled={!valid || submitting}>
            {submitting && <Spinner className="h-4 w-4" />}
            Add webhook
          </Button>
        </div>
      </div>
    </Drawer>
  );
}
