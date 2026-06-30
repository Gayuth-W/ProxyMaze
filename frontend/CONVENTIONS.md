# Watch Tower dashboard — build conventions

Dark, security-ops dashboard. Near-black surfaces, **lime `#9dfe00`** accent, white text,
muted grey secondary text, rounded cards, big bold display numbers. All pages are
**client components** (`"use client"`) that read data through the SWR hooks below.

## Design tokens (Tailwind classes)
- Surfaces: `bg-base` (page), `bg-surface`, `bg-surface-card`, `bg-surface-raised`, `bg-surface-hover`
- Borders: `border-line` (also `border-line-soft`)
- Accent: `text-accent` / `bg-accent` (black text on it) / `bg-accent-soft` / `border-accent/30` / `shadow-glow`
- Text: `text-ink` (white), `text-ink-muted` (grey), `text-ink-faint` (dim)
- Severity/status colors: `text-critical bg-critical/12`, `high`, `medium`, `low`, `ok`, `warn`, `danger`
- Fonts: body default; `font-display` for headings/numbers; `font-mono` for CVEs/IDs/versions
- Helper classes: `.card` (= rounded-xl border bg-surface-card shadow-card), `.icon-tile` (lime glyph tile), `.dot-grid-bg`, `.focus-ring`
- Radius: cards `rounded-xl`; spacing rhythm: page sections use `space-y-6`, card padding `p-5`

## Shared components (import from `@/components/...`)
- `ui/PageHeader` → `<PageHeader title description? actions? />`
- `ui/Card` → `<Card>`, `<CardHeader title subtitle? action? />`, `<CardBody>`
- `ui/Button` → `<Button variant="primary|secondary|ghost|outline|danger" size="sm|md|lg|icon">` (renders a `<button>`)
- `ui/Badge` → `<Badge>`, `<SeverityBadge severity={Severity} />`, `<StatusBadge status="online|active|degraded|failing|paused|..." label? />`
- `ui/StatCard` → `<StatCard label value icon={LucideIcon} hint? accent? trend={{value, positiveIsGood?}} />`
- `ui/Input` → `<Input />`, `<Field label hint?>{children}</Field>`
- `ui/Select` → `<Select options={[{label,value}]} placeholder? value onChange />`
- `ui/Drawer` → `<Drawer open onClose title? width?>{children}</Drawer>` (right slide-over)
- `ui/Feedback` → `<Spinner />`, `<Skeleton className />`, `<LoadingPanel rows? />`, `<EmptyState icon title description? action? />`, `<ErrorState message? />`
- `charts` → `<TrendArea data xKey series={[{key,color,label?}]} height? unit? />`, `<TrendLine data xKey dataKey color? />`, `<MiniBars data xKey dataKey color? />`, `<Donut data={[{name,value,color}]} centerLabel? centerValue? />`
- `findings/FindingDetail` → `<FindingDetail finding={Finding} />` (use inside a Drawer)
- `Logo` → `<Logo />`

## Data hooks (import from `@/lib/api`)
All return SWR `{ data, error, isLoading, mutate }`. Call `mutate()` after a write to refresh.
- `useOverview()` → `OverviewStats`
- `useFindings(filters: FindingFilters)` → `FindingPage` ({items,total,limit,offset}). Filters: `{software?, risk?, severity?, source?, q?, since?, limit?, offset?}`
- `useFinding(id)` → `Finding`
- `useSources()` → `Source[]`
- `useCrawlLogs(limit?)` → `CrawlLog[]`
- `useProxyHealth()` → `ProxyHealthSummary` ({pool,success_rate,requests_total,requests_blocked,requests_retried,active_ips,bandwidth_mb,avg_latency_ms, series: ProxyHealthPoint[]})
- `useWatchlists()` → `Watchlist[]`
- `useWebhooks()` → `Webhook[]`
- Mutations (async fns): `createWatchlist(body)`, `updateWatchlist(id, partial)`, `deleteWatchlist(id)`, `createWebhook(body)`, `deleteWebhook(id)`, `testWebhook(id)`

## Types (import from `@/lib/types`)
`Finding, FindingPage, Watchlist, WatchlistCreate, Source, CrawlLog, Webhook, WebhookCreate, ProxyHealthSummary, ProxyHealthPoint, OverviewStats, Severity`.
See the file for exact fields. Dates are ISO strings — format with `relativeTime`, `formatDateTime`, `formatTime`, `fmt`, `formatDuration` from `@/lib/utils`.

## Constants (import from `@/lib/constants`)
`SEVERITY_META[severity] = {label,text,bg,border,hex}`, `SEVERITY_ORDER`, `STATUS_META`, `SOURCE_NAMES`, `RISK_TYPES`, `CHART_COLORS`.

## Rules
- Start the file with `"use client";`.
- Handle three states everywhere: `isLoading` (Skeleton/LoadingPanel), `error` (ErrorState), empty (EmptyState).
- Icons from `lucide-react` (strokeWidth ~1.8–1.9), thin and consistent.
- Match the reference page `src/app/(dashboard)/page.tsx` for spacing, card usage and tone.
- Be responsive: stack on mobile (`grid-cols-1`), expand on `sm:`/`lg:`.
- Do NOT modify any shared/foundation file — only create the page file(s) you are assigned.
