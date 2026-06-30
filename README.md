<div align="center">
  <img src="frontend/public/logo-mark.png" width="92" alt="Watch Tower" />
  <h1>Watch Tower</h1>
  <p><strong>Automated threat-intelligence pipeline for MSSPs.</strong><br/>
  Continuously monitors public exploit sources and surfaces newly disclosed vulnerabilities
  <em>before</em> they are weaponised.</p>
</div>

---

## What it does

Critical exploits are now weaponised within **24–72 hours** of public disclosure, but the
sources where they first appear — Exploit-DB, AttackerKB, PacketStorm — are fragmented, have
no APIs, and actively block automated access. Analysts burn hours on manual triage.

Watch Tower automates that pipeline:

1. **Scrape** Exploit-DB, AttackerKB and PacketStorm through Torch Labs **residential proxies**
   (per-request rotation for the session-less sources, sticky sessions for PacketStorm's T&C gate).
2. **Extract** vendor, product, version range and risk type with regex, applying a **two-match
   rule** to suppress false positives, then **deduplicate** on source URL.
3. **Store** normalised findings in PostgreSQL (`findings`, `watchlists`, `sources`, `crawl_logs`).
4. **Serve** them over a FastAPI REST API (API-key auth) to the dashboard, SIEM consumers and webhooks.
5. **Alert** via Slack / PagerDuty / custom webhooks when a finding matches an analyst watchlist.
6. **Schedule** the whole pipeline every 30 minutes (APScheduler).

This repo currently implements the **analyst dashboard + API** (the live scrapers plug into the
same data contract). Everything is seeded with realistic data so it is demo-able out of the box.

## Stack

| Layer      | Tech |
|------------|------|
| Dashboard  | Next.js 15 (App Router) · TypeScript · Tailwind CSS · Recharts · SWR |
| API        | FastAPI · SQLAlchemy 2 · Pydantic v2 |
| Database   | SQLite in dev · PostgreSQL-ready via `DATABASE_URL` |

The UI follows a dark, security-ops design system: near-black surfaces, a lime `#9dfe00`
accent, bold display numbers and rounded cards.

## Project layout

```
watch tower/
├─ backend/                 FastAPI service
│  ├─ app/
│  │  ├─ main.py            app + CORS + startup seeding
│  │  ├─ models.py          SQLAlchemy tables (the data contract)
│  │  ├─ schemas.py         Pydantic request/response models
│  │  ├─ seed.py            realistic demo data
│  │  ├─ auth.py            X-API-Key dependency
│  │  └─ routers/           findings, sources, proxy-health, watchlists, webhooks, overview, health
│  └─ requirements.txt
├─ frontend/                Next.js dashboard
│  ├─ src/app/(dashboard)/  overview, findings, sources, proxy-health, watchlists, webhooks
│  ├─ src/app/api/          same-origin proxy to FastAPI (injects the API key)
│  ├─ src/components/       UI primitives, charts, layout
│  └─ src/lib/              api client, types, utils, constants
└─ README.md
```

## Running it

### 1. Backend  →  http://localhost:8077

```bash
cd backend
python -m venv .venv
.venv/Scripts/activate          # Windows  (source .venv/bin/activate on macOS/Linux)
pip install -r requirements.txt
cp .env.example .env             # optional — sensible defaults are built in
uvicorn app.main:app --reload --port 8077
```

The database is created and seeded automatically on first start.
Interactive API docs: **http://localhost:8077/docs**.

### 2. Frontend  →  http://localhost:3000

```bash
cd frontend
npm install
cp .env.local.example .env.local   # API_BASE_URL + API_KEY (server-side only)
npm run dev
```

Open **http://localhost:3000**. The dashboard calls the backend through a same-origin Next.js
proxy (`/api/*`), so the API key never reaches the browser and there are no CORS issues.

## API surface

| Method | Endpoint | Notes |
|--------|----------|-------|
| `GET`  | `/health` | liveness (no auth) |
| `GET`  | `/overview` | aggregated dashboard stats |
| `GET`  | `/findings` | filters: `software, risk, severity, source, q, since, limit, offset` |
| `GET`  | `/findings/{id}` | single finding |
| `GET`  | `/sources` · `/sources/crawl-logs` | source health + crawl activity |
| `GET`  | `/proxy-health` | residential pool summary + 24h series |
| `GET·POST·PATCH·DELETE` | `/watchlists` | full CRUD |
| `GET·POST·DELETE` | `/webhooks` · `POST /webhooks/{id}/test` | alert destinations |

All endpoints except `/health` require the `X-API-Key` header (default `wt_dev_local_key`).

## Moving to production

- Point `DATABASE_URL` at PostgreSQL and uncomment `psycopg` in `requirements.txt`.
- Set a real `API_KEY` and lock `CORS_ORIGINS` to the dashboard origin.
- Plug the live scraper/orchestrator into `process_and_store` writing to the same models;
  the dashboard and API need no changes.

---

<sub>Built for the {PROXY}Maze'26 challenge — “AK Falcons”.</sub>
