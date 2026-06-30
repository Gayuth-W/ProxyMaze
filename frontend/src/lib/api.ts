"use client";

import useSWR, { type SWRConfiguration } from "swr";
import type {
  CrawlLog,
  Finding,
  FindingPage,
  OverviewStats,
  ProxyHealthSummary,
  Source,
  Watchlist,
  WatchlistCreate,
  Webhook,
  WebhookCreate,
} from "./types";

/** All dashboard data goes through the same-origin Next.js proxy at /api. */
const BASE = "/api";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "content-type": "application/json", ...(init?.headers ?? {}) },
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {
      /* ignore */
    }
    throw new ApiError(res.status, detail);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

const fetcher = <T,>(path: string) => request<T>(path);

const liveOptions: SWRConfiguration = {
  refreshInterval: 30_000, // live-refreshing feel, matches the 30-min crawl cadence
  revalidateOnFocus: true,
  keepPreviousData: true,
};

/* ----------------------------- queries ----------------------------- */

export function useOverview() {
  return useSWR<OverviewStats>("/overview", fetcher, liveOptions);
}

export interface FindingFilters {
  software?: string;
  risk?: string;
  severity?: string;
  source?: string;
  q?: string;
  since?: string;
  limit?: number;
  offset?: number;
}

export function buildFindingsQuery(f: FindingFilters): string {
  const p = new URLSearchParams();
  Object.entries(f).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "") p.set(k, String(v));
  });
  const s = p.toString();
  return `/findings${s ? `?${s}` : ""}`;
}

export function useFindings(filters: FindingFilters) {
  return useSWR<FindingPage>(buildFindingsQuery(filters), fetcher, liveOptions);
}

export function useFinding(id: number | null) {
  return useSWR<Finding>(id ? `/findings/${id}` : null, fetcher);
}

export function useSources() {
  return useSWR<Source[]>("/sources", fetcher, liveOptions);
}

export function useCrawlLogs(limit = 40) {
  return useSWR<CrawlLog[]>(`/sources/crawl-logs?limit=${limit}`, fetcher, liveOptions);
}

export function useProxyHealth() {
  return useSWR<ProxyHealthSummary>("/proxy-health", fetcher, liveOptions);
}

export function useWatchlists() {
  return useSWR<Watchlist[]>("/watchlists", fetcher, liveOptions);
}

export function useWebhooks() {
  return useSWR<Webhook[]>("/webhooks", fetcher, liveOptions);
}

/* ----------------------------- mutations --------------------------- */

export const createWatchlist = (body: WatchlistCreate) =>
  request<Watchlist>("/watchlists", { method: "POST", body: JSON.stringify(body) });

export const updateWatchlist = (id: number, body: Partial<WatchlistCreate>) =>
  request<Watchlist>(`/watchlists/${id}`, { method: "PATCH", body: JSON.stringify(body) });

export const deleteWatchlist = (id: number) =>
  request<void>(`/watchlists/${id}`, { method: "DELETE" });

export const createWebhook = (body: WebhookCreate) =>
  request<Webhook>("/webhooks", { method: "POST", body: JSON.stringify(body) });

export const deleteWebhook = (id: number) =>
  request<void>(`/webhooks/${id}`, { method: "DELETE" });

export const testWebhook = (id: number) =>
  request<{ ok: boolean; message: string; delivered_at: string }>(
    `/webhooks/${id}/test`,
    { method: "POST" },
  );
